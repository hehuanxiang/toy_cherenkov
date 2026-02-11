#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TOPAS Kernel Visualization Script
可视化切伦科夫代理(Fluence)与剂量分布
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import os

# 设置中文字体（如果需要）
plt.rcParams['font.sans-serif'] = ['DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ============================================================
# 配置参数
# ============================================================
DATA_DIR = "/home/xhh2c/project/toy_cherenkov/results/phsp"
OUTPUT_DIR = "/home/xhh2c/project/toy_cherenkov/results/phsp/plots"

# 文件名
CHERENKOV_FILE = "CherenkovProxyKernel_PHSP.csv"
DOSE_FILE = "DoseKernel_PHSP.csv"

# 网格参数
NX, NY, NZ = 200, 200, 200  # 网格分辨率
DX, DY, DZ = 0.1, 0.1, 0.1  # 体素大小 (cm)
LX, LY, LZ = 20.0, 20.0, 20.0  # 总尺寸 (cm)

# 水模体位置（根据配置文件）
WATER_CENTER_Z = 11.0  # cm
WATER_FRONT_Z = WATER_CENTER_Z - 10.0  # = 1.0 cm
WATER_BACK_Z = WATER_CENTER_Z + 10.0   # = 21.0 cm


# ============================================================
# 读取和处理数据
# ============================================================
def load_topas_csv(filepath):
    """
    读取TOPAS输出的CSV文件
    返回3D numpy数组
    """
    print(f"Loading: {filepath}")
    
    if not os.path.exists(filepath):
        print(f"  ❌ File not found!")
        return None
    
    # 读取CSV（跳过TOPAS的头部注释行）
    df = pd.read_csv(filepath, comment='#', header=None, 
                     names=['X_idx', 'Y_idx', 'Z_idx', 'Value'])
    print(f"  ✓ Loaded {len(df)} voxels")
    
    # 提取数据列（最后一列是值）
    data_flat = df['Value'].values
    
    print(f"  Value range: [{data_flat.min():.3e}, {data_flat.max():.3e}]")
    print(f"  Non-zero voxels: {np.count_nonzero(data_flat)} / {len(data_flat)}")
    
    # 重塑为3D数组
    # TOPAS输出顺序: X变化最快, Y次之, Z最慢
    # 重塑为 (Z, Y, X) 方便后续切片操作
    # 注意：TOPAS的Z索引0对应后表面，需要反转
    data_3d = data_flat.reshape(NZ, NY, NX)
    data_3d = data_3d[::-1, :, :]  # 反转Z轴，使得索引0对应前表面
    
    return data_3d


def create_coordinate_arrays():
    """创建坐标轴数组"""
    x = np.linspace(-LX/2, LX/2, NX)
    y = np.linspace(-LY/2, LY/2, NY)
    # 物理坐标范围: z in [1, 21] cm
    z = np.linspace(WATER_FRONT_Z, WATER_BACK_Z, NZ)
    return x, y, z


# ============================================================
# 绘图函数
# ============================================================
def plot_central_slices(data, title, output_file, value_label="Value", vmin=None, vmax=None):
    """
    绘制中心切面 (XY, XZ, YZ)
    """
    x, y, z = create_coordinate_arrays()
    
    # 找到中心索引
    cx, cy, cz = NX//2, NY//2, NZ//2
    
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    
    # XY平面 (中心深度)
    im1 = axes[0].imshow(data[cz, :, :], 
                         extent=[-LX/2, LX/2, -LY/2, LY/2],
                         origin='lower', cmap='hot',
                         vmin=vmin, vmax=vmax)
    axes[0].set_xlabel('X (cm)')
    axes[0].set_ylabel('Y (cm)')
    axes[0].set_title(f'XY slice at z={z[cz]:.1f} cm')
    axes[0].grid(True, alpha=0.3)
    plt.colorbar(im1, ax=axes[0], label=value_label)
    
    # XZ平面 (中心Y)
    im2 = axes[1].imshow(data[:, cy, :], 
                         extent=[-LX/2, LX/2, WATER_FRONT_Z, WATER_BACK_Z],
                         origin='lower', cmap='hot', aspect='auto',
                         vmin=vmin, vmax=vmax)
    axes[1].set_xlabel('X (cm)')
    axes[1].set_ylabel('Z (cm)')
    axes[1].set_title(f'XZ slice at y={y[cy]:.1f} cm')
    axes[1].grid(True, alpha=0.3)
    plt.colorbar(im2, ax=axes[1], label=value_label)
    
    # YZ平面 (中心X)
    im3 = axes[2].imshow(data[:, :, cx], 
                         extent=[-LY/2, LY/2, WATER_FRONT_Z, WATER_BACK_Z],
                         origin='lower', cmap='hot', aspect='auto',
                         vmin=vmin, vmax=vmax)
    axes[2].set_xlabel('Y (cm)')
    axes[2].set_ylabel('Z (cm)')
    axes[2].set_title(f'YZ slice at x={x[cx]:.1f} cm')
    axes[2].grid(True, alpha=0.3)
    plt.colorbar(im3, ax=axes[2], label=value_label)
    
    plt.suptitle(title, fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: {output_file}")
    plt.close()


def plot_depth_profile(data, title, output_file, value_label="Value"):
    """
    绘制深度分布曲线（归一化）
    """
    x, y, z = create_coordinate_arrays()
    
    # 沿Z轴积分XY平面
    dose_z = data.sum(axis=(1, 2))  # 每个深度的总值
    
    # 归一化到最大值（百分比）
    dose_z_percent = 100 * dose_z / dose_z.max()
    
    plt.figure(figsize=(10, 6))
    plt.plot(z, dose_z_percent, 'b-', linewidth=2, label='Central axis')
    
    # 标记关键点
    max_idx = np.argmax(dose_z)
    plt.axvline(z[max_idx], color='r', linestyle='--', alpha=0.5, 
                label=f'Max at z={z[max_idx]:.2f} cm')
    plt.axhline(80, color='gray', linestyle=':', alpha=0.5)
    plt.axhline(50, color='gray', linestyle=':', alpha=0.5)
    plt.axhline(20, color='gray', linestyle=':', alpha=0.5)
    
    plt.xlabel('Depth Z (cm)', fontsize=12)
    plt.ylabel(f'Relative {value_label} (%)', fontsize=12)
    plt.title(title, fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: {output_file}")
    plt.close()


def plot_lateral_profiles(data, title, output_file, value_label="Value"):
    """
    绘制横向分布（不同深度）
    """
    x, y, z = create_coordinate_arrays()
    
    # 选择几个深度
    depths_cm = [1.5, 5, 10, 15, 19]  # cm from front surface
    depth_indices = [int((d - WATER_FRONT_Z) / DZ) for d in depths_cm]
    depth_indices = [d for d in depth_indices if 0 <= d < NZ]
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # X方向剖面（沿中心Y轴）
    cy = NY // 2
    for idx in depth_indices:
        profile_x = data[idx, cy, :]
        axes[0].plot(x, profile_x, label=f'z={z[idx]:.1f} cm', linewidth=2)
    
    axes[0].set_xlabel('X (cm)', fontsize=12)
    axes[0].set_ylabel(value_label, fontsize=12)
    axes[0].set_title('X Profile (along central Y)', fontsize=12)
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()
    
    # Y方向剖面（沿中心X轴）
    cx = NX // 2
    for idx in depth_indices:
        profile_y = data[idx, :, cx]
        axes[1].plot(y, profile_y, label=f'z={z[idx]:.1f} cm', linewidth=2)
    
    axes[1].set_xlabel('Y (cm)', fontsize=12)
    axes[1].set_ylabel(value_label, fontsize=12)
    axes[1].set_title('Y Profile (along central X)', fontsize=12)
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()
    
    plt.suptitle(title, fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: {output_file}")
    plt.close()


def plot_comparison(dose_data, fluence_data, output_file):
    """
    对比剂量和通量
    """
    x, y, z = create_coordinate_arrays()
    
    # 沿Z轴的分布
    dose_z = dose_data.sum(axis=(1, 2))
    fluence_z = fluence_data.sum(axis=(1, 2))
    
    # 归一化
    dose_z_norm = dose_z / dose_z.max()
    fluence_z_norm = fluence_z / fluence_z.max()
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # 1. 深度曲线对比
    axes[0, 0].plot(z, dose_z_norm, 'r-', linewidth=2, label='Dose')
    axes[0, 0].plot(z, fluence_z_norm, 'b--', linewidth=2, label='Fluence')
    axes[0, 0].set_xlabel('Depth Z (cm)')
    axes[0, 0].set_ylabel('Normalized Value')
    axes[0, 0].set_title('Depth Distribution Comparison')
    axes[0, 0].grid(True, alpha=0.3)
    axes[0, 0].legend()
    
    # 2. 相关性散点图
    dose_flat = dose_data.flatten()
    fluence_flat = fluence_data.flatten()
    
    # 只保留非零值
    mask = (dose_flat > 0) & (fluence_flat > 0)
    axes[0, 1].scatter(fluence_flat[mask], dose_flat[mask],
                      alpha=0.1, s=1, c='blue')
    axes[0, 1].set_xlabel('Fluence')
    axes[0, 1].set_ylabel('Dose')
    axes[0, 1].set_title('Dose vs Fluence Correlation')
    axes[0, 1].set_xscale('log')
    axes[0, 1].set_yscale('log')
    axes[0, 1].grid(True, alpha=0.3)
    
    # 计算相关系数
    corr = np.corrcoef(dose_flat[mask], fluence_flat[mask])[0, 1]
    axes[0, 1].text(0.05, 0.95, f'Correlation: {corr:.4f}',
                    transform=axes[0, 1].transAxes,
                    verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    # 3. 中心切面对比 - Dose
    cz = NZ // 2
    im1 = axes[1, 0].imshow(dose_data[cz, :, :],
                           extent=[-LX/2, LX/2, -LY/2, LY/2],
                           origin='lower', cmap='hot')
    axes[1, 0].set_xlabel('X (cm)')
    axes[1, 0].set_ylabel('Y (cm)')
    axes[1, 0].set_title(f'Dose at z={z[cz]:.1f} cm')
    plt.colorbar(im1, ax=axes[1, 0])
    
    # 4. 中心切面对比 - Fluence
    im2 = axes[1, 1].imshow(fluence_data[cz, :, :],
                           extent=[-LX/2, LX/2, -LY/2, LY/2],
                           origin='lower', cmap='hot')
    axes[1, 1].set_xlabel('X (cm)')
    axes[1, 1].set_ylabel('Y (cm)')
    axes[1, 1].set_title(f'Fluence at z={z[cz]:.1f} cm')
    plt.colorbar(im2, ax=axes[1, 1])
    
    plt.suptitle('Dose vs Cherenkov Proxy (Fluence) Comparison',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: {output_file}")
    plt.close()


# ============================================================
# 主程序
# ============================================================
def main():
    print("\n" + "="*60)
    print("TOPAS Kernel Visualization")
    print("="*60 + "\n")
    
    # 创建输出目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"Output directory: {OUTPUT_DIR}\n")
    
    # 读取数据
    cherenkov_path = os.path.join(DATA_DIR, CHERENKOV_FILE)
    dose_path = os.path.join(DATA_DIR, DOSE_FILE)
    
    fluence_data = load_topas_csv(cherenkov_path)
    dose_data = load_topas_csv(dose_path)
    
    if fluence_data is None or dose_data is None:
        print("\n❌ Failed to load data files!")
        return
    
    print("\n" + "-"*60)
    print("Generating plots...")
    print("-"*60 + "\n")
    
    # 1. 通量可视化 (Cherenkov proxy)
    print("1. Cherenkov Proxy (Fluence):")
    plot_central_slices(
        fluence_data,
        "Fluence (Cherenkov Proxy) - Central Slices",
        os.path.join(OUTPUT_DIR, "cherenkov_slices.png"),
        value_label="Fluence (1/mm^2)"
    )
    
    plot_depth_profile(
        fluence_data,
        "Fluence (Cherenkov Proxy) vs Depth",
        os.path.join(OUTPUT_DIR, "cherenkov_depth.png"),
        value_label="Fluence"
    )
    
    plot_lateral_profiles(
        fluence_data,
        "Fluence (Cherenkov Proxy) - Lateral Profiles",
        os.path.join(OUTPUT_DIR, "cherenkov_profiles.png"),
        value_label="Fluence (1/mm^2)"
    )
    
    # 2. 剂量分布可视化
    print("\n2. Dose Distribution:")
    plot_central_slices(
        dose_data,
        "Dose Distribution - Central Slices",
        os.path.join(OUTPUT_DIR, "dose_slices.png"),
        value_label="Dose (Gy)"
    )
    
    plot_depth_profile(
        dose_data,
        "Percentage Depth Dose (PDD)",
        os.path.join(OUTPUT_DIR, "dose_depth.png"),
        value_label="Dose"
    )
    
    plot_lateral_profiles(
        dose_data,
        "Dose Distribution - Lateral Profiles",
        os.path.join(OUTPUT_DIR, "dose_profiles.png"),
        value_label="Dose (Gy)"
    )
    
    # 3. 对比分析
    print("\n3. Comparison Analysis:")
    plot_comparison(
        dose_data,
        fluence_data,
        os.path.join(OUTPUT_DIR, "comparison.png")
    )
    
    print("\n" + "="*60)
    print("✓ All plots generated successfully!")
    print(f"Check output directory: {OUTPUT_DIR}")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
