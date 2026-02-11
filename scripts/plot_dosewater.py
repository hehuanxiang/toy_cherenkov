#!/usr/bin/env python3
"""Plot DoseWater CSV produced by TOPAS.

Usage:
    python plot_dosewater.py DoseWater.csv [out_dir]

Produces (all output files are saved in a directory named
"<out_dir>/<csv.stem>/" by default):
  - <csv.stem>_depth_mean.png
      * Mean voxel dose per Z plane (depth-dose curve).
      * X-axis: Z (depth) in cm (plane center); Y-axis: mean dose across the XY plane (Gy).
      * Interpretation: peaks indicate planes where dose is concentrated (beam maximum, Bragg peak for charged particles, etc.).
      * The script identifies the center plane (z_center) and the plane with maximum mean dose (z_max) for reference.

  - <csv.stem>_xy_zcenter.png
      * XY heatmap showing dose (Gy) at the central Z slice (center of phantom in Z), with X → right and Y → up.
      * Interpretation: shows spatial dose distribution at the center plane (symmetry, beam offset, hotspots).

  - <csv.stem>_xy_zmax.png
      * XY heatmap for the Z slice whose mean XY dose is maximal.
      * Interpretation: highlights where the dose is largest along Z (useful to locate the beam peak/hotspot in XY).

  - <csv.stem>_hist.png
      * Histogram of non-zero voxel doses (Gy).
      * Interpretation: shows distribution of voxel doses; long tails indicate sparse high-dose voxels (hotspots). The plot excludes voxels with zero dose (outside irradiation region).
      * Recommend using log scale or percentiles to better visualize the tail when non-zero voxels span many orders of magnitude.

  - <csv.stem>_stats.txt
      * Text summary with: total voxels, number of non-zero voxels, sum dose (Gy), mean per voxel, max per voxel and the Z index/position of that maximum.

Notes:
  - Units: dose values are in Gray (Gy) as emitted by TOPAS.
  - Coordinates: indices (ix,iy,iz) map to physical coordinates using the bin sizes parsed from the file header (dx,dy,dz, in cm).

Requires: numpy, pandas, matplotlib
"""
import re
import sys
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def parse_header(fpath):
    """Parse header lines beginning with '#' to extract binning info."""
    nx = ny = nz = None
    dx = dy = dz = None
    with open(fpath, 'r') as fh:
        for _ in range(50):  # header is short
            line = fh.readline()
            if not line:
                break
            if line.startswith('#'):
                m = re.search(r"X in (\d+) bins of ([0-9\.eE+-]+)\s*cm", line)
                if m:
                    nx = int(m.group(1)); dx = float(m.group(2))
                m = re.search(r"Y in (\d+) bins of ([0-9\.eE+-]+)\s*cm", line)
                if m:
                    ny = int(m.group(1)); dy = float(m.group(2))
                m = re.search(r"Z in (\d+) bins of ([0-9\.eE+-]+)\s*cm", line)
                if m:
                    nz = int(m.group(1)); dz = float(m.group(2))
            else:
                break
    return nx, ny, nz, dx, dy, dz


def load_csv(fpath):
    # Read all non-comment lines -> columns ix, iy, iz, dose
    df = pd.read_csv(fpath, comment='#', header=None, names=['ix','iy','iz','dose'])
    return df


def build_volume(df, nx, ny, nz):
    vol = np.zeros((nx, ny, nz), dtype=float)
    # if there are multiple entries per voxel, sum them
    grouped = df.groupby(['ix','iy','iz'], as_index=False)['dose'].sum()
    for row in grouped.itertuples(index=False):
        ix, iy, iz, dose = int(row.ix), int(row.iy), int(row.iz), float(row.dose)
        vol[ix, iy, iz] = dose
    return vol


def process_csv(csv: Path, out_dir_arg: Path | None = None):
    """Process a single DoseWater CSV and generate plots.

    csv: Path to the CSV file
    out_dir_arg: optional parent or output dir; if provided and is a directory,
                 results will be stored under out_dir_arg/<csv.stem>/, otherwise
                 defaults to <csv.parent>/plots/<csv.stem>/
    """
    if out_dir_arg is not None:
        # If user provided an existing directory as out_dir_arg, use it as parent
        if out_dir_arg.exists() and out_dir_arg.is_dir():
            out_dir = out_dir_arg / csv.stem
        else:
            # If provided path does not exist or is a file, treat it as exact out dir
            out_dir = Path(out_dir_arg)
    else:
        out_dir = csv.parent / 'plots' / csv.stem
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f'Parsing header from {csv.name}...')
    nx, ny, nz, dx, dy, dz = parse_header(csv)
    if None in (nx, ny, nz, dx, dy, dz):
        print('Failed to detect binning from header; falling back to extents from data')
        # fallback: detect max indices
        df_tmp = load_csv(csv)
        nx = int(df_tmp['ix'].max()) + 1
        ny = int(df_tmp['iy'].max()) + 1
        nz = int(df_tmp['iz'].max()) + 1
        # assume 0.1 cm if unknown
        dx = dy = dz = 0.1
    print(f'Bins: X={nx} ({dx} cm), Y={ny} ({dy} cm), Z={nz} ({dz} cm)')

    print('Loading CSV (this may take a few seconds)...')
    df = load_csv(csv)

    print('Building 3D volume...')
    vol = build_volume(df, nx, ny, nz)

    total_voxels = nx * ny * nz
    nonzero = np.count_nonzero(vol)
    total_dose = vol.sum()
    max_dose = vol.max()
    mean_voxel = vol.mean()
    print(f'Total voxels: {total_voxels}, non-zero: {nonzero}')
    print(f'Sum dose (Gy): {total_dose:.6e}, max per voxel (Gy): {max_dose:.6e}, mean per voxel (Gy): {mean_voxel:.6e}')

    # depth dose (mean dose per plane)
    depth_mean = vol.mean(axis=(0,1))  # shape (nz,)
    zs = (np.arange(nz) + 0.5) * dz  # z coordinate in cm (center of voxel)

    # XY slice at center z and z of max
    z_center = nz // 2
    z_max = int(np.argmax(depth_mean))
    slice_center = vol[:, :, z_center]
    slice_zmax = vol[:, :, z_max]

    # Plot depth dose
    # `depth_mean` is the mean dose (Gy) across the XY plane for each Z index.
    # Interpretation:
    #  - This plot shows where, along the Z axis, dose is deposited on average.
    #  - Peaks correspond to planes with concentrated dose (e.g., beam peak); the x-axis is in cm.
    #  - We use this plot to identify z_max (index of maximum mean dose) and locate the center plane z_center.
    plt.figure(figsize=(6,4))
    plt.plot(zs, depth_mean)
    plt.xlabel('Z (cm)')
    plt.ylabel('Mean voxel dose (Gy)')
    plt.title('Depth dose (mean per XY plane)')
    plt.grid(True)
    plt.tight_layout()
    p1 = out_dir / f'{csv.stem}_depth_mean.png'
    plt.savefig(p1, dpi=200)
    plt.close()

    # Plot XY heatmap at center Z
    # `slice_center` has shape (nx, ny) and contains dose per voxel (Gy) at the center Z slice.
    # Notes on axes and orientation:
    #  - We display X increasing to the right and Y increasing upward (origin='lower').
    #  - `extent` maps indices to physical coordinates in cm: [0, nx*dx] x [0, ny*dy].
    # Interpretation:
    #  - Heatmap color shows per-voxel dose (Gy); used to inspect beam symmetry and hotspots at center plane.
    plt.figure(figsize=(6,5))
    extent = [0, nx*dx, 0, ny*dy]
    plt.imshow(slice_center.T, origin='lower', extent=extent, aspect='equal', cmap='inferno')
    plt.colorbar(label='Dose (Gy)')
    plt.xlabel('X (cm)')
    plt.ylabel('Y (cm)')
    plt.title(f'XY slice at Z={zs[z_center]:.2f} cm (center)')
    plt.tight_layout()
    p2 = out_dir / f'{csv.stem}_xy_zcenter.png'
    plt.savefig(p2, dpi=200)
    plt.close()

    # Plot XY heatmap at z of max
    # `slice_zmax` shows the plane whose mean dose is maximum (z_max). This highlights where along Z the dose peaks
    # and what the spatial distribution looks like at that peak.
    plt.figure(figsize=(6,5))
    plt.imshow(slice_zmax.T, origin='lower', extent=extent, aspect='equal', cmap='inferno')
    plt.colorbar(label='Dose (Gy)')
    plt.xlabel('X (cm)')
    plt.ylabel('Y (cm)')
    plt.title(f'XY slice at Z={zs[z_max]:.2f} cm (max mean)')
    plt.tight_layout()
    p3 = out_dir / f'{csv.stem}_xy_zmax.png'
    plt.savefig(p3, dpi=200)
    plt.close()

    # Histogram of non-zero doses
    # This histogram shows how doses are distributed across voxels that received any energy (Gy).
    # Interpretation:
    #  - A peak at low dose with a long tail often indicates a mostly low-dose volume with sparse hotspots.
    #  - Consider using a log scale or percentile table if the dynamic range is large.
    data_nonzero = vol[vol > 0]
    plt.figure(figsize=(5,4))
    if data_nonzero.size > 0:
        plt.hist(data_nonzero, bins=100)
    else:
        plt.text(0.5, 0.5, 'No non-zero voxels found', ha='center')
    plt.xlabel('Dose (Gy)')
    plt.ylabel('Voxel counts')
    plt.title('Histogram of non-zero voxel doses')
    plt.tight_layout()
    p4 = out_dir / f'{csv.stem}_hist.png'
    plt.savefig(p4, dpi=200)
    plt.close()

    # Save a small text summary
    summary = (
        f'Total voxels: {total_voxels}\n'
        f'Non-zero voxels: {nonzero}\n'
        f'Sum dose (Gy): {total_dose:.6e}\n'
        f'Mean per voxel (Gy): {mean_voxel:.6e}\n'
        f'Max per voxel (Gy): {max_dose:.6e} at Z index {z_max} (z={zs[z_max]:.2f} cm)\n'
        f'Center Z index: {z_center} (z={zs[z_center]:.2f} cm)\n'
    )
    stats_file = out_dir / f'{csv.stem}_stats.txt'
    stats_file.write_text(summary)

    print('Plots saved:')
    for p in (p1,p2,p3,p4, stats_file):
        print(' -', p.name)

    print('\nSummary:\n' + summary)


def main():
    parser = argparse.ArgumentParser(description='Plot DoseWater CSV(s). Accepts a single CSV file or a directory to scan for DoseWater CSVs.')
    parser.add_argument('input', help='Path to DoseWater.csv or a directory to search for matching CSV files')
    parser.add_argument('-o', '--out', help='Optional parent output directory (defaults to <csv.parent>/plots/<csv.stem>)')
    parser.add_argument('-r', '--recursive', action='store_true', help='If input is a directory, search recursively')
    parser.add_argument('--pattern', default='DoseWater*.csv', help='Glob pattern to search for dose CSV files')
    args = parser.parse_args()

    inp = Path(args.input)
    if inp.is_file():
        process_csv(inp, Path(args.out) if args.out else None)
    elif inp.is_dir():
        if args.recursive:
            csvs = list(inp.rglob(args.pattern))
        else:
            csvs = list(inp.glob(args.pattern))
        if not csvs:
            print(f'No CSV files matching pattern "{args.pattern}" found in {inp}')
            sys.exit(1)
        for csvf in sorted(csvs):
            print(f'\nProcessing: {csvf}')
            process_csv(csvf, Path(args.out) if args.out else None)
    else:
        print('Input path not found: ', inp)
        sys.exit(1)


if __name__ == '__main__':
    main()
