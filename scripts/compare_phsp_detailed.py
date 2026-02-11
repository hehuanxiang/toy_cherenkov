#!/usr/bin/env python3
"""
详细对比不同 seed 的相位空间数据，查看统计分布的差异
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

def load_phsp(phsp_file):
    """加载相位空间文件，返回数据数组"""
    data = []
    with open(phsp_file, 'r') as f:
        for line in f:
            if line.startswith('#'):
                continue
            vals = line.strip().split()
            if len(vals) >= 6:
                try:
                    data.append([float(v) for v in vals[:6]])
                except:
                    pass
    return np.array(data)

def compare_phsp_distributions(energy, seeds, results_dir="results/cherenkov_dataset"):
    """对比相位空间分布"""
    
    energy_str = f"{energy:.1f}".replace('.', '_')
    all_data = {}
    
    for seed in seeds:
        phsp_path = Path(results_dir) / f"energy_{energy_str}MeV" / f"seed_{seed}" / "Cherenkov_PS.phsp"
        if phsp_path.exists():
            data = load_phsp(str(phsp_path))
            all_data[seed] = data
            print(f"Seed {seed}: {len(data)} 粒子")
    
    if not all_data:
        return None
    
    print(f"\n数据统计 (能量 {energy} MeV):")
    print("=" * 80)
    
    seeds_list = sorted(all_data.keys())
    
    # 比较各种统计量
    for col_idx in range(min(6, min(d.shape[1] for d in all_data.values()))):
        print(f"\n列 {col_idx} (X 位置):" if col_idx == 0 else 
              f"列 {col_idx} (Y 位置):" if col_idx == 1 else
              f"列 {col_idx} (Z 位置):" if col_idx == 2 else
              f"列 {col_idx} (Px 动量):" if col_idx == 3 else
              f"列 {col_idx} (Py 动量):" if col_idx == 4 else
              f"列 {col_idx} (Pz 动量):")
        
        print("-" * 80)
        print(f"{'Seed':<8} {'Mean':<15} {'Std':<15} {'Min':<15} {'Max':<15}")
        
        for seed in seeds_list:
            col_data = all_data[seed][:, col_idx]
            print(f"{seed:<8} {np.mean(col_data):<15.6f} {np.std(col_data):<15.6f} {np.min(col_data):<15.6f} {np.max(col_data):<15.6f}")
    
    # 检查数据是否完全相同
    print(f"\n{'='*80}")
    print("差异检测:")
    print("-" * 80)
    
    ref_data = all_data[seeds_list[0]]
    for seed in seeds_list[1:]:
        other_data = all_data[seed]
        diff = np.abs(ref_data - other_data)
        max_diff = np.max(diff)
        mean_diff = np.mean(diff)
        print(f"Seed {seed} vs Seed {seeds_list[0]}: Max Diff = {max_diff:.6e}, Mean Diff = {mean_diff:.6e}")
    
    # 绘图对比
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    fig.suptitle(f"Phase Space Distribution Comparison - Energy {energy} MeV", fontsize=14)
    
    titles = ['X Position (cm)', 'Y Position (cm)', 'Z Position (cm)', 
              'Px Momentum', 'Py Momentum', 'Pz Momentum']
    
    for col_idx, (ax, title) in enumerate(zip(axes.flat, titles)):
        for seed in seeds_list:
            col_data = all_data[seed][:, col_idx]
            ax.hist(col_data, bins=50, alpha=0.6, label=f'Seed {seed}')
        
        ax.set_xlabel(title)
        ax.set_ylabel('Count')
        ax.legend()
        ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    output_path = Path("plots") / f"phsp_detail_comparison_energy_{energy:.1f}MeV.png"
    plt.savefig(output_path, dpi=100, bbox_inches='tight')
    print(f"\n图表已保存: {output_path}")
    plt.close()

if __name__ == "__main__":
    
    energies = [3.0, 5.0]
    seeds = [0, 1, 2, 3, 4]
    
    for energy in energies:
        print(f"\n\n{'#'*80}")
        print(f"# 能量 {energy} MeV 详细分析")
        print(f"{'#'*80}\n")
        compare_phsp_distributions(energy, seeds)
