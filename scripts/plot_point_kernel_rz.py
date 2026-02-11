#!/usr/bin/env python3
"""
Plot Cherenkov and Dose point kernels in r-z projection.

Data files:
- Cherenkov: /home/xhh2c/project/toy_cherenkov/results/point/CherenkovKernel_point.csv
- Dose: /home/xhh2c/project/toy_cherenkov/results/point/DoseKernel_point.csv
"""

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LogNorm, Normalize
import os

# ============================================================================
# CONFIGURATION
# ============================================================================

CHERENKOV_FILE = "/home/xhh2c/project/toy_cherenkov/results/point/CherenkovKernel_point_paper.csv"
DOSE_FILE = "/home/xhh2c/project/toy_cherenkov/results/point/DoseKernel_point_paper.csv"
OUTPUT_DIR = "/home/xhh2c/project/toy_cherenkov/plots/point"

# Grid parameters (from TOPAS config)
N_BINS_X = 200
N_BINS_Y = 200
N_BINS_Z = 200
BIN_SIZE = 0.1  # cm


def get_voxel_center(i_x, i_y, i_z, n_x=N_BINS_X, n_y=N_BINS_Y, n_z=N_BINS_Z, bin_size=BIN_SIZE):
    """
    Convert voxel indices to center coordinates.
    """
    grid_half_size_x = n_x * bin_size / 2.0
    grid_half_size_y = n_y * bin_size / 2.0
    grid_half_size_z = n_z * bin_size / 2.0
    
    x = -grid_half_size_x + (i_x + 0.5) * bin_size
    y = -grid_half_size_y + (i_y + 0.5) * bin_size
    z = -grid_half_size_z + (i_z + 0.5) * bin_size
    
    return x, y, z


def load_csv_data(csv_file):
    """Load voxel data from CSV file."""
    print(f"Loading data from {csv_file}...")
    
    # Skip comment lines
    data = pd.read_csv(csv_file, comment='#', skipinitialspace=True, header=None)
    
    # Extract columns: i_x, i_y, i_z, value
    i_x = data[0].values.astype(int)
    i_y = data[1].values.astype(int)
    i_z = data[2].values.astype(int)
    values = data[3].values.astype(float)
    
    print(f"  Loaded {len(data)} voxels")
    print(f"  Non-zero entries: {np.sum(values > 0)}")
    print(f"  Value range: [{np.min(values):.3e}, {np.max(values):.3e}]")
    
    return i_x, i_y, i_z, values


def project_to_rz_grid(i_x, i_y, i_z, values, n_bins_r=150, n_bins_z=150,
                       r_max=None, z_min=None, z_max=None):
    """
    Project 3D data onto (r, z) grid using cylindrical coordinates.
    
    Returns:
    - rz_grid: 2D array of projected values
    - r_edges: radial bin edges
    - z_edges: axial bin edges
    """
    
    # Get voxel coordinates
    coords = [get_voxel_center(ix, iy, iz) for ix, iy, iz in zip(i_x, i_y, i_z)]
    coords = np.array(coords)
    
    x = coords[:, 0]
    y = coords[:, 1]
    z = coords[:, 2]
    
    # Calculate radial distance
    r = np.sqrt(x**2 + y**2)
    
    # Set limits
    if r_max is None:
        r_max = np.max(r) * 1.1 if np.max(r) > 0 else 1.0
    
    if z_min is None:
        z_min = np.min(z)
    if z_max is None:
        z_max = np.max(z)
    
    # Create 2D histogram with weighted sum
    rz_grid, r_edges, z_edges = np.histogram2d(
        r, z, bins=[n_bins_r, n_bins_z],
        range=[[0, r_max], [z_min, z_max]],
        weights=values
    )
    
    return rz_grid, r_edges, z_edges


def plot_rz_heatmap(rz_grid, r_edges, z_edges, title, output_file, use_log=True, cbar_label=""):
    """Plot 2D heatmap in r-z coordinates with axially symmetric mirror display."""
    
    fig, ax = plt.subplots(figsize=(8, 6))
    
    # Mirror the data along r-axis for axially symmetric visualization
    # Original data: r >= 0 (right half)
    # Mirrored data: r <= 0 (left half)
    rz_mirrored = np.concatenate([np.flip(rz_grid, axis=0), rz_grid], axis=0)
    
    # Create mirrored r_edges: [-r_max, ..., 0, ..., +r_max]
    # Convert to mm (from cm)
    r_max = r_edges[-1]
    r_edges_mirrored = np.concatenate([-np.flip(r_edges[1:]), r_edges]) * 10  # cm to mm
    z_edges_mm = z_edges * 10  # cm to mm
    
    extent = [r_edges_mirrored[0], r_edges_mirrored[-1], z_edges_mm[0], z_edges_mm[-1]]
    
    data_to_plot = rz_mirrored.T.copy()
    
    # Apply log scale if requested
    if use_log:
        # Replace zeros with small value to avoid log(0)
        data_to_plot[data_to_plot <= 0] = 1e-15
        nonzero = data_to_plot[data_to_plot > 0]
        if len(nonzero) > 0:
            vmin = np.min(nonzero)
            vmax = np.max(nonzero)
        else:
            vmin = 1e-15
            vmax = 1.0
        norm = LogNorm(vmin=vmin, vmax=vmax)
    else:
        data_to_plot[data_to_plot < 0] = 0
        vmin = 0
        vmax = np.max(data_to_plot)
        norm = Normalize(vmin=vmin, vmax=vmax)
    
    # Plot with jet colormap (rainbow colors: blue->cyan->green->yellow->orange->red)
    im = ax.imshow(data_to_plot, extent=extent, origin='lower',
                   cmap='jet', norm=norm, aspect='auto', interpolation='gaussian')
    
    # Labels
    ax.set_xlabel('r [mm]', fontsize=14)
    ax.set_ylabel('z [mm]', fontsize=14)
    ax.set_title(title, fontsize=14, fontweight='bold')
    
    # Colorbar with scientific notation
    cbar = plt.colorbar(im, ax=ax, label=cbar_label, format='%.0e')
    cbar.ax.tick_params(labelsize=11)
    
    # Remove grid
    ax.tick_params(labelsize=12)
    
    plt.tight_layout()
    
    # Create output directory if needed
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"Saved: {output_file}")
    plt.close()


def plot_side_by_side(cherenkov_rz, cherenkov_r_edges, cherenkov_z_edges,
                      dose_rz, dose_r_edges, dose_z_edges,
                      output_file):
    """Create side-by-side comparison plot with axially symmetric mirror display."""
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Mirror Cherenkov data along r-axis
    cheren_rz_mirrored = np.concatenate([np.flip(cherenkov_rz, axis=0), cherenkov_rz], axis=0)
    cheren_r_max = cherenkov_r_edges[-1]
    cheren_r_edges_mirrored = np.concatenate([-np.flip(cherenkov_r_edges[1:]), cherenkov_r_edges]) * 10  # to mm
    cheren_z_edges_mm = cherenkov_z_edges * 10  # to mm
    
    # Cherenkov plot
    cheren_extent = [cheren_r_edges_mirrored[0], cheren_r_edges_mirrored[-1], 
                     cheren_z_edges_mm[0], cheren_z_edges_mm[-1]]
    cheren_data = cheren_rz_mirrored.T.copy()
    cheren_data[cheren_data <= 0] = 1e-15
    cheren_nonzero = cheren_data[cheren_data > 0]
    if len(cheren_nonzero) > 0:
        cheren_vmin = np.min(cheren_nonzero)
        cheren_vmax = np.max(cheren_nonzero)
    else:
        cheren_vmin = 1e-15
        cheren_vmax = 1.0
    cheren_norm = LogNorm(vmin=cheren_vmin, vmax=cheren_vmax)
    
    im1 = ax1.imshow(cheren_data, extent=cheren_extent, origin='lower',
                     cmap='jet', norm=cheren_norm, aspect='auto', interpolation='gaussian')
    ax1.set_xlabel('r [mm]', fontsize=13)
    ax1.set_ylabel('z [mm]', fontsize=13)
    ax1.set_title('(a)', fontsize=14, loc='left', fontweight='bold')
    ax1.tick_params(labelsize=11)
    cbar1 = plt.colorbar(im1, ax=ax1, format='%.0e')
    cbar1.set_label('Emission [photons/mm³]', fontsize=11)
    cbar1.ax.tick_params(labelsize=10)
    
    # Mirror Dose data along r-axis
    dose_rz_mirrored = np.concatenate([np.flip(dose_rz, axis=0), dose_rz], axis=0)
    dose_r_max = dose_r_edges[-1]
    dose_r_edges_mirrored = np.concatenate([-np.flip(dose_r_edges[1:]), dose_r_edges]) * 10  # to mm
    dose_z_edges_mm = dose_z_edges * 10  # to mm
    
    # Dose plot
    dose_extent = [dose_r_edges_mirrored[0], dose_r_edges_mirrored[-1], 
                   dose_z_edges_mm[0], dose_z_edges_mm[-1]]
    dose_data = dose_rz_mirrored.T.copy()
    dose_data[dose_data <= 0] = 1e-15
    dose_nonzero = dose_data[dose_data > 0]
    if len(dose_nonzero) > 0:
        dose_vmin = np.min(dose_nonzero)
        dose_vmax = np.max(dose_nonzero)
    else:
        dose_vmin = 1e-15
        dose_vmax = 1.0
    dose_norm = LogNorm(vmin=dose_vmin, vmax=dose_vmax)
    
    im2 = ax2.imshow(dose_data, extent=dose_extent, origin='lower',
                     cmap='jet', norm=dose_norm, aspect='auto', interpolation='gaussian')
    ax2.set_xlabel('r [mm]', fontsize=13)
    ax2.set_ylabel('z [mm]', fontsize=13)
    ax2.set_title('(b)', fontsize=14, loc='left', fontweight='bold')
    ax2.tick_params(labelsize=11)
    cbar2 = plt.colorbar(im2, ax=ax2, format='%.0e')
    cbar2.set_label('Dose [Gy]', fontsize=11)
    cbar2.ax.tick_params(labelsize=10)
    
    plt.tight_layout()
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"Saved: {output_file}")
    plt.close()


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("="*70)
    print("Point Source Kernel: r-z Projection Analysis")
    print("="*70 + "\n")
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Load data
    print("Loading Cherenkov data...")
    cheren_ix, cheren_iy, cheren_iz, cheren_values = load_csv_data(CHERENKOV_FILE)
    
    print("\nLoading Dose data...")
    dose_ix, dose_iy, dose_iz, dose_values = load_csv_data(DOSE_FILE)
    
    # Calculate common limits
    print("\nCalculating spatial limits...")
    
    cheren_coords = np.array([get_voxel_center(ix, iy, iz) 
                              for ix, iy, iz in zip(cheren_ix, cheren_iy, cheren_iz)])
    cheren_r = np.sqrt(cheren_coords[:, 0]**2 + cheren_coords[:, 1]**2)
    cheren_z = cheren_coords[:, 2]
    
    dose_coords = np.array([get_voxel_center(ix, iy, iz) 
                            for ix, iy, iz in zip(dose_ix, dose_iy, dose_iz)])
    dose_r = np.sqrt(dose_coords[:, 0]**2 + dose_coords[:, 1]**2)
    dose_z = dose_coords[:, 2]
    
    r_max = max(np.percentile(cheren_r, 99), np.percentile(dose_r, 99)) * 1.05
    z_min = min(np.min(cheren_z), np.min(dose_z))
    z_max = max(np.max(cheren_z), np.max(dose_z))
    
    print(f"r range: [0, {r_max:.2f}] cm")
    print(f"z range: [{z_min:.2f}, {z_max:.2f}] cm")
    
    # Project to r-z grid
    print("\nProjecting Cherenkov data to r-z grid...")
    cheren_rz, cheren_r_edges, cheren_z_edges = project_to_rz_grid(
        cheren_ix, cheren_iy, cheren_iz, cheren_values,
        n_bins_r=150, n_bins_z=150,
        r_max=r_max, z_min=z_min, z_max=z_max
    )
    
    print(f"Cherenkov r-z grid shape: {cheren_rz.shape}")
    cheren_nonzero = cheren_rz[cheren_rz > 0]
    if len(cheren_nonzero) > 0:
        print(f"Non-zero bins: {np.sum(cheren_rz > 0)}")
        print(f"Value range: [{np.min(cheren_nonzero):.3e}, {np.max(cheren_nonzero):.3e}]")
    
    print("\nProjecting Dose data to r-z grid...")
    dose_rz, dose_r_edges, dose_z_edges = project_to_rz_grid(
        dose_ix, dose_iy, dose_iz, dose_values,
        n_bins_r=150, n_bins_z=150,
        r_max=r_max, z_min=z_min, z_max=z_max
    )
    
    print(f"Dose r-z grid shape: {dose_rz.shape}")
    dose_nonzero = dose_rz[dose_rz > 0]
    if len(dose_nonzero) > 0:
        print(f"Non-zero bins: {np.sum(dose_rz > 0)}")
        print(f"Value range: [{np.min(dose_nonzero):.3e}, {np.max(dose_nonzero):.3e}]")
    
    # Plot individual heatmaps
    print("\nGenerating plots...")
    
    plot_rz_heatmap(
        cheren_rz, cheren_r_edges, cheren_z_edges,
        'Cherenkov Point Source Kernel (r-z projection)',
        os.path.join(OUTPUT_DIR, 'cherenkov_kernel_rz_paper.png'),
        use_log=True,
        cbar_label='Log(Cherenkov Density)'
    )
    
    plot_rz_heatmap(
        dose_rz, dose_r_edges, dose_z_edges,
        'Dose Point Source Kernel (r-z projection)',
        os.path.join(OUTPUT_DIR, 'dose_kernel_rz_paper.png'),
        use_log=True,
        cbar_label='Log(Dose Density)'
    )
    
    # Plot side-by-side comparison
    plot_side_by_side(
        cheren_rz, cheren_r_edges, cheren_z_edges,
        dose_rz, dose_r_edges, dose_z_edges,
        os.path.join(OUTPUT_DIR, 'kernel_comparison_rz_paper.png')
    )
    
    print("\n" + "="*70)
    print("✓ Analysis complete!")
    print("="*70)
    print(f"\nGenerated plots in: {OUTPUT_DIR}/")
    print("  1. cherenkov_kernel_rz_paper.png   - Cherenkov distribution")
    print("  2. dose_kernel_rz_paper.png        - Dose distribution")
    print("  3. kernel_comparison_rz_paper.png  - Side-by-side comparison")


if __name__ == "__main__":
    main()
