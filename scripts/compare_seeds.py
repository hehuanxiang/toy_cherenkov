#!/usr/bin/env python3
"""
对比不同 seed 的蒙特卡洛运行结果，验证可重复性和统计涨落
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from pathlib import Path
import sys

def load_dose_data(csv_file):
    """加载 CSV 文件，返回剂量数组"""
    df = pd.read_csv(csv_file, header=None, names=['ix', 'iy', 'iz', 'dose'])
    return df

def load_phsp_data(phsp_file):
    """加载相位空间数据"""
    try:
        data = np.loadtxt(phsp_file, comments=['#'])
        return data
    except:
        return None

def compare_energy_doses(energy, seeds, results_dir="results/cherenkov_dataset"):
    """对比同一能量不同 seed 的剂量分布"""
    
    doses = {}
    energy_str = f"{energy:.1f}".replace('.', '_')
    
    for seed in seeds:
        csv_path = Path(results_dir) / f"energy_{energy_str}MeV" / f"seed_{seed}" / "DoseWater.csv"
        if csv_path.exists():
            df = load_dose_data(csv_path)
            doses[seed] = df['dose'].values
    
    if not doses:
        print(f"No data found for energy {energy} MeV")
        return None
    
    print(f"\n{'='*60}")
    print(f"能量 {energy} MeV - 不同 Seed 对比")
    print(f"{'='*60}")
    
    # 统计数据
    seed_list = list(doses.keys())
    dose_values = [doses[s] for s in seed_list]
    
    print(f"{'Seed':<8} {'Mean (Gy)':<15} {'Std (Gy)':<15} {'Min (Gy)':<15} {'Max (Gy)':<15}")
    print("-" * 60)
    for seed in seed_list:
        d = doses[seed]
        print(f"{seed:<8} {np.mean(d):<15.6e} {np.std(d):<15.6e} {np.min(d):<15.6e} {np.max(d):<15.6e}")
    
    # 计算均值和标准差
    mean_dose = np.mean(dose_values, axis=0)
    std_dose = np.std(dose_values, axis=0)
    
    print(f"\n{'统计':<8} {'Mean (Gy)':<15} {'Std (Gy)':<15} {'Min (Gy)':<15} {'Max (Gy)':<15}")
    print("-" * 60)
    print(f"{'平均':<8} {np.mean(mean_dose):<15.6e} {np.mean(std_dose):<15.6e} {np.min(mean_dose):<15.6e} {np.max(mean_dose):<15.6e}")
    
    # 计算相对标准差 (RSD)
    rsd = (np.std(dose_values, axis=0) / np.mean(dose_values, axis=0) * 100)
    valid_rsd = rsd[np.isfinite(rsd)]
    
    print(f"\n相对标准差 (RSD):")
    print(f"  平均 RSD: {np.mean(valid_rsd):.2f}%")
    print(f"  最大 RSD: {np.max(valid_rsd):.2f}%")
    
    return doses, mean_dose, std_dose

def compare_phsp_data(energy, particle_type, seeds, results_dir="results/cherenkov_dataset"):
    """对比相位空间数据"""
    
    phsp_data = {}
    energy_str = f"{energy:.1f}".replace('.', '_')
    
    for seed in seeds:
        # 选择相位空间文件
        if particle_type == "cherenkov":
            phsp_path = Path(results_dir) / f"energy_{energy_str}MeV" / f"seed_{seed}" / "Cherenkov_PS.phsp"
        else:
            phsp_path = Path(results_dir) / f"energy_{energy_str}MeV" / f"seed_{seed}" / "CameraPS.phsp"
        
        if phsp_path.exists():
            data = load_phsp_data(phsp_path)
            if data is not None:
                phsp_data[seed] = data
    
    if not phsp_data:
        return None
    
    print(f"\n{particle_type.upper()} 相位空间数据对比:")
    print("-" * 60)
    for seed in sorted(phsp_data.keys()):
        data = phsp_data[seed]
        print(f"Seed {seed}: {len(data)} 粒子")
        # 第5列通常是能量
        if data.shape[1] >= 5:
            energy_col = data[:, 4]
            print(f"  能量: Mean={np.mean(energy_col):.4f}, Std={np.std(energy_col):.4f}")
    
    return phsp_data

def plot_comparison(doses, mean_dose, std_dose, energy, output_dir="plots"):
    """绘制对比图表"""
    
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    fig = plt.figure(figsize=(14, 10))
    gs = gridspec.GridSpec(3, 2, figure=fig)
    
    # 图1: 所有 seed 的剂量直方图
    ax1 = fig.add_subplot(gs[0, :])
    for seed, dose in doses.items():
        ax1.hist(dose[dose > 0], bins=50, alpha=0.5, label=f"Seed {seed}")
    ax1.set_xlabel("Dose (Gy)")
    ax1.set_ylabel("Frequency")
    ax1.set_title(f"Energy {energy} MeV - Dose Distribution by Seed")
    ax1.legend()
    ax1.set_yscale('log')
    
    # 图2: 均值和标准差
    ax2 = fig.add_subplot(gs[1, 0])
    seeds = sorted(doses.keys())
    means = [np.mean(doses[s]) for s in seeds]
    stds = [np.std(doses[s]) for s in seeds]
    
    x = np.arange(len(seeds))
    ax2.errorbar(x, means, yerr=stds, fmt='o', capsize=5, capthick=2)
    ax2.set_xticks(x)
    ax2.set_xticklabels(seeds)
    ax2.set_xlabel("Seed")
    ax2.set_ylabel("Mean Dose (Gy)")
    ax2.set_title("Mean Dose ± Std by Seed")
    ax2.grid(True, alpha=0.3)
    
    # 图3: 相对标准差分布
    ax3 = fig.add_subplot(gs[1, 1])
    rsd = (np.std([doses[s] for s in seeds], axis=0) / np.mean([doses[s] for s in seeds], axis=0) * 100)
    valid_rsd = rsd[np.isfinite(rsd) & (rsd > 0)]
    ax3.hist(valid_rsd, bins=50)
    ax3.set_xlabel("RSD (%)")
    ax3.set_ylabel("Frequency")
    ax3.set_title("Relative Standard Deviation Distribution")
    ax3.axvline(np.mean(valid_rsd), color='r', linestyle='--', label=f"Mean: {np.mean(valid_rsd):.2f}%")
    ax3.legend()
    
    # 图4: 平均剂量和误差
    ax4 = fig.add_subplot(gs[2, 0])
    nonzero_mask = mean_dose > 0
    ax4.hist(mean_dose[nonzero_mask], bins=50, alpha=0.7, label="Mean Dose")
    ax4.set_xlabel("Mean Dose (Gy)")
    ax4.set_ylabel("Frequency")
    ax4.set_title("Mean Dose Distribution (All Seeds)")
    ax4.set_yscale('log')
    ax4.legend()
    
    # 图5: 不确定性相对大小
    ax5 = fig.add_subplot(gs[2, 1])
    relative_uncertainty = std_dose / (mean_dose + 1e-10) * 100
    nonzero_mask = (mean_dose > 0) & np.isfinite(relative_uncertainty)
    ax5.hist(relative_uncertainty[nonzero_mask], bins=50, alpha=0.7)
    ax5.set_xlabel("Relative Uncertainty (%)")
    ax5.set_ylabel("Frequency")
    ax5.set_title("Statistical Uncertainty Distribution")
    ax5.set_yscale('log')
    
    plt.tight_layout()
    output_path = Path(output_dir) / f"seed_comparison_energy_{energy:.1f}MeV.png"
    plt.savefig(output_path, dpi=100, bbox_inches='tight')
    print(f"\nPlot saved: {output_path}")
    plt.close()

if __name__ == "__main__":
    
    energies = [3.0, 5.0, 7.0, 10.0]
    seeds = [0, 1, 2, 3, 4]
    results_dir = "results/cherenkov_dataset"
    output_dir = "plots"
    
    print("\n" + "="*60)
    print("蒙特卡洛种子 (Seed) 对比分析")
    print("="*60)
    
    for energy in energies:
        # 对比剂量
        result = compare_energy_doses(energy, seeds, results_dir)
        if result:
            doses, mean_dose, std_dose = result
            
            # 对比相位空间数据
            compare_phsp_data(energy, "cherenkov", seeds, results_dir)
            
            # 绘制对比图表
            plot_comparison(doses, mean_dose, std_dose, energy, output_dir)
    
    print("\n" + "="*60)
    print("分析完成！")
    print("="*60)
