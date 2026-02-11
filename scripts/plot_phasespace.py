#!/usr/bin/env python3
"""Plot TOPAS ASCII PhaseSpace (.phsp) files (CameraPS, Cherenkov_PS).

Usage:
    python scripts/plot_phasespace.py path/to/CameraPS.phsp [-o out_dir] [--filter-pdg 22] [-n SAMPLE]
    python scripts/plot_phasespace.py results_dir -r    # recursive search for *.phsp

Produces (saved under <out_dir>/<stem>/):
  - <stem>_xy_scatter.png         : XY scatter (colored by energy)
  - <stem>_xy_heatmap.png         : 2D histogram of XY positions
  - <stem>_radial_profile.png     : radial counts / mean energy vs radius
  - <stem>_angle_theta_hist.png   : histogram of polar angle theta (deg)
  - <stem>_angle_phi_hist.png     : histogram of azimuth phi (deg)
  - <stem>_ang2d_theta_phi.png    : 2D histogram of (theta,phi)
  - <stem>_energy_hist.png        : energy histogram (MeV)
  - <stem>_tof_hist.png           : time-of-flight histogram (ns)
  - <stem>_stats.txt              : summary statistics

Notes:
  - Script expects a matching header file (same stem + ".header") in same directory. The header is read for column metadata when available.
  - Default PDG filter is 22 (photons); use `--filter-pdg` to change (e.g., 11 for electrons) or omit to include all.
  - theta is computed from the direction cosines (ux, uy, uz) and phi from atan2(uy, ux).
Requires: numpy, pandas, matplotlib
"""

import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import math


COL_NAMES = [
    'x_cm', 'y_cm', 'z_cm', 'ux', 'uy', 'energy_MeV', 'weight', 'pdg', 'zneg', 'firstflag', 'tof_ns'
]


def read_header(header_path: Path) -> dict:
    meta = {}
    if not header_path.exists():
        return meta
    with open(header_path, 'r', encoding='utf-8') as fh:
        for ln in fh:
            ln = ln.strip()
            if ln.startswith('Number of Original Histories:'):
                meta['n_histories'] = int(ln.split(':',1)[1].strip())
            if ln.startswith('Number of Scored Particles:'):
                meta['n_scored'] = int(ln.split(':',1)[1].strip())
            # capture particle counts lines e.g. 'Number of gamma: 3157'
            if ln.startswith('Number of '):
                try:
                    k, v = ln.split(':',1)
                    meta[k.strip()] = int(v.strip())
                except Exception:
                    pass
    return meta


def load_phsp(phsp_path: Path) -> pd.DataFrame:
    # whitespace-delimited, no header in file; assume 11 columns as per TOPAS phase-space
    # Some pandas versions don't accept `delim_whitespace` in read_csv; use a regex sep with python engine
    df = pd.read_csv(phsp_path, sep=r"\s+", engine='python', header=None, names=COL_NAMES)
    # ensure correct dtypes
    df['pdg'] = df['pdg'].astype(int)
    df['zneg'] = df['zneg'].astype(int)
    return df


def compute_uz(df: pd.DataFrame) -> pd.Series:
    # uz = +/- sqrt(1 - ux^2 - uy^2), sign from zneg flag (1 means negative)
    r2 = df['ux']**2 + df['uy']**2
    # numerical safety
    r2 = np.clip(r2, 0, 0.999999)
    uz = np.sqrt(1.0 - r2)
    uz[df['zneg'] == 1] = -uz[df['zneg'] == 1]
    return uz


def make_plots(df: pd.DataFrame, meta: dict, out_dir: Path, stem: str, filter_pdg=None, sample_n=None):
    out_dir.mkdir(parents=True, exist_ok=True)

    if filter_pdg is not None:
        df = df[df['pdg'] == int(filter_pdg)].copy()

    total = len(df)
    if total == 0:
        print(f'No entries after PDG filter; skipping {stem}')
        return

    if sample_n is not None and total > sample_n:
        df_sample = df.sample(n=sample_n, random_state=1)
    else:
        df_sample = df

    # compute derived columns
    df['uz'] = compute_uz(df)
    df['theta_deg'] = np.degrees(np.arccos(np.clip(df['uz'], -1.0, 1.0)))
    df['phi_deg'] = (np.degrees(np.arctan2(df['uy'], df['ux'])) + 360.0) % 360.0
    df['r_cm'] = np.sqrt(df['x_cm']**2 + df['y_cm']**2)

    # 1) XY scatter colored by energy
    fig, ax = plt.subplots(figsize=(6,5))
    sc = ax.scatter(df_sample['x_cm'], df_sample['y_cm'], c=df_sample['energy_MeV'], s=6, cmap='viridis', alpha=0.8)
    ax.set_xlabel('X (cm)'); ax.set_ylabel('Y (cm)')
    ax.set_title(f'{stem}: XY scatter (N={total})')
    plt.colorbar(sc, label='Energy (MeV)')
    plt.tight_layout()
    fig.savefig(out_dir / f'{stem}_xy_scatter.png', dpi=200)
    plt.close(fig)

    # 2) XY heatmap (2D hist)
    fig, ax = plt.subplots(figsize=(6,5))
    hb = ax.hist2d(df['x_cm'], df['y_cm'], bins=200, cmap='inferno')
    ax.set_xlabel('X (cm)'); ax.set_ylabel('Y (cm)')
    ax.set_title(f'{stem}: XY density')
    plt.colorbar(hb[3], label='Counts')
    plt.tight_layout()
    fig.savefig(out_dir / f'{stem}_xy_heatmap.png', dpi=200)
    plt.close(fig)

    # 3) Radial profile: counts per radius and mean energy
    bins = np.linspace(0, max(5.0, df['r_cm'].max()), 50)
    inds = np.digitize(df['r_cm'], bins)
    counts = [np.sum(inds == i) for i in range(1, len(bins))]
    meanE = [df.loc[inds == i, 'energy_MeV'].mean() if np.any(inds==i) else 0 for i in range(1, len(bins))]
    r_centers = 0.5*(bins[:-1]+bins[1:])
    fig, ax = plt.subplots(figsize=(6,4))
    ax.plot(r_centers, counts, label='counts')
    ax.set_xlabel('Radius (cm)'); ax.set_ylabel('Counts')
    ax2 = ax.twinx()
    ax2.plot(r_centers, meanE, color='C1', label='mean E (MeV)')
    ax2.set_ylabel('Mean Energy (MeV)')
    ax.set_title(f'{stem}: Radial profile (N={total})')
    ax.grid(True)
    plt.tight_layout()
    fig.savefig(out_dir / f'{stem}_radial_profile.png', dpi=200)
    plt.close(fig)

    # 4) Angular distributions
    fig, ax = plt.subplots(figsize=(6,4))
    ax.hist(df['theta_deg'], bins=100)
    ax.set_xlabel('Theta (deg)'); ax.set_ylabel('Counts')
    ax.set_title(f'{stem}: Polar angle theta (deg)')
    plt.tight_layout()
    fig.savefig(out_dir / f'{stem}_angle_theta_hist.png', dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6,4))
    ax.hist(df['phi_deg'], bins=100)
    ax.set_xlabel('Phi (deg)'); ax.set_ylabel('Counts')
    ax.set_title(f'{stem}: Azimuth phi (deg)')
    plt.tight_layout()
    fig.savefig(out_dir / f'{stem}_angle_phi_hist.png', dpi=200)
    plt.close(fig)

    # 5) 2D Theta-Phi heatmap
    fig, ax = plt.subplots(figsize=(6,5))
    hb = ax.hist2d(df['phi_deg'], df['theta_deg'], bins=[180,90], cmap='magma')
    ax.set_xlabel('Phi (deg)'); ax.set_ylabel('Theta (deg)')
    ax.set_title(f'{stem}: Theta-Phi density')
    plt.colorbar(hb[3], label='Counts')
    plt.tight_layout()
    fig.savefig(out_dir / f'{stem}_ang2d_theta_phi.png', dpi=200)
    plt.close(fig)

    # 6) Energy histogram
    fig, ax = plt.subplots(figsize=(5,4))
    ax.hist(df['energy_MeV'], bins=100)
    ax.set_xlabel('Energy (MeV)'); ax.set_ylabel('Counts')
    ax.set_title(f'{stem}: Energy distribution')
    plt.tight_layout()
    fig.savefig(out_dir / f'{stem}_energy_hist.png', dpi=200)
    plt.close(fig)

    # 7) Time-of-flight histogram
    fig, ax = plt.subplots(figsize=(5,4))
    ax.hist(df['tof_ns'], bins=100)
    ax.set_xlabel('Time-of-flight (ns)'); ax.set_ylabel('Counts')
    ax.set_title(f'{stem}: TOF distribution')
    plt.tight_layout()
    fig.savefig(out_dir / f'{stem}_tof_hist.png', dpi=200)
    plt.close(fig)

    # Summary
    summary = {
        'file': stem,
        'entries_total': int(total),
        'entries_after_pdg': int(len(df)),
        'mean_energy_MeV': float(df['energy_MeV'].mean()),
        'median_energy_MeV': float(df['energy_MeV'].median()),
        'max_energy_MeV': float(df['energy_MeV'].max()),
        'min_energy_MeV': float(df['energy_MeV'].min()),
        'mean_theta_deg': float(df['theta_deg'].mean()),
        'mean_phi_deg': float(df['phi_deg'].mean()),
        'n_histories_reported': meta.get('Number of Original Histories', meta.get('n_histories', 'unknown'))
    }
    s = '\n'.join([f'{k}: {v}' for k, v in summary.items()])
    (out_dir / f'{stem}_stats.txt').write_text(s)
    print(f'Wrote plots and summary to {out_dir} (N={total})')


def process_path(inp: Path, out_parent: Path|None, recursive: bool, pattern: str, filter_pdg, sample_n):
    if inp.is_file():
        phs = [inp]
    elif inp.is_dir():
        if recursive:
            phs = sorted(inp.rglob(pattern))
        else:
            phs = sorted(inp.glob(pattern))
    else:
        raise SystemExit('Input not found: ' + str(inp))

    if not phs:
        print('No phase-space files found with pattern:', pattern)
        return

    for p in phs:
        stem = p.stem
        header = p.with_suffix('.header')
        meta = read_header(header)
        try:
            df = load_phsp(p)
        except Exception as e:
            print('Failed to read', p, '->', e)
            continue
        if out_parent is not None:
            out_dir = Path(out_parent) / stem
        else:
            out_dir = p.parent / 'plots' / stem
        make_plots(df, meta, out_dir, stem, filter_pdg=filter_pdg, sample_n=sample_n)


def main():
    parser = argparse.ArgumentParser(description='Plot TOPAS ASCII phase-space (.phsp) files')
    parser.add_argument('input', help='Path to .phsp file or directory to search')
    parser.add_argument('-r', '--recursive', action='store_true', help='Search recursively when input is a directory')
    parser.add_argument('--pattern', default='*.phsp', help='Glob pattern to find phase-space files')
    parser.add_argument('-o', '--out', help='Optional parent output directory')
    parser.add_argument('--filter-pdg', type=int, default=22, help='Filter by PDG particle code (default 22=gamma), omit with 0 to include all')
    parser.add_argument('-n', '--sample', type=int, default=5000, help='Number of points to scatter-plot (subsample)')
    args = parser.parse_args()

    inp = Path(args.input)
    filter_pdg = args.filter_pdg if args.filter_pdg != 0 else None
    process_path(inp, Path(args.out) if args.out else None, args.recursive, args.pattern, filter_pdg, args.sample)


if __name__ == '__main__':
    main()
