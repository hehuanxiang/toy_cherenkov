#!/usr/bin/env python3
"""
深入对比 DoseWater.csv 的差异
"""

import numpy as np
import pandas as pd
from pathlib import Path

def compare_dose_csv_detailed(energy, seed1=0, seed2=1):
    """详细对比两个dose文件"""
    
    energy_str = f"{energy:.1f}".replace('.', '_')
    
    csv1_path = f"results/cherenkov_dataset/energy_{energy_str}MeV/seed_{seed1}/DoseWater.csv"
    csv2_path = f"results/cherenkov_dataset/energy_{energy_str}MeV/seed_{seed2}/DoseWater.csv"
    
    # 读取文件（跳过注释）
    with open(csv1_path, 'r') as f:
        lines1 = [l.strip() for l in f if not l.startswith('#')]
    
    with open(csv2_path, 'r') as f:
        lines2 = [l.strip() for l in f if not l.startswith('#')]
    
    print(f"\n【能量 {energy} MeV - DoseWater.csv 详细对比】")
    print("=" * 70)
    
    # 行数
    print(f"行数: Seed {seed1} = {len(lines1)}, Seed {seed2} = {len(lines2)}")
    
    # 找到首次不同的行
    print("\n首次不同的行:")
    for i, (l1, l2) in enumerate(zip(lines1, lines2)):
        if l1 != l2:
            print(f"  行 {i+1}:")
            print(f"    Seed {seed1}: {l1}")
            print(f"    Seed {seed2}: {l2}")
            
            # 数值对比
            try:
                v1 = [float(x) for x in l1.split(',')]
                v2 = [float(x) for x in l2.split(',')]
                print(f"    数值差异:")
                for j, (a, b) in enumerate(zip(v1, v2)):
                    if a != b:
                        rel_diff = abs(a - b) / (abs(a) + 1e-10) * 100
                        print(f"      列 {j}: {a} vs {b} (相对差异: {rel_diff:.2f}%)")
            except:
                pass
            break
    
    # 随机抽样对比
    print("\n随机行对比（第500, 1000, 5000行）:")
    for line_no in [500, 1000, 5000]:
        if line_no < len(lines1) and line_no < len(lines2):
            l1 = lines1[line_no]
            l2 = lines2[line_no]
            if l1 != l2:
                print(f"  行 {line_no+1}: ✓ 不同")
                try:
                    v1 = [float(x) for x in l1.split(',')]
                    v2 = [float(x) for x in l2.split(',')]
                    # 只显示剂量值（通常是最后一列）
                    if v1[-1] != v2[-1]:
                        rel_diff = abs(v1[-1] - v2[-1]) / (abs(v1[-1]) + 1e-10) * 100
                        print(f"      Dose: {v1[-1]:.6e} vs {v2[-1]:.6e} (差异: {rel_diff:.6f}%)")
                except:
                    pass
            else:
                print(f"  行 {line_no+1}: ✗ 相同")
    
    # 统计分析
    print("\n统计分析:")
    try:
        data1 = pd.read_csv(csv1_path, comment='#', header=None)
        data2 = pd.read_csv(csv2_path, comment='#', header=None)
        
        # 假设最后一列是剂量值
        dose1 = data1.iloc[:, -1].values
        dose2 = data2.iloc[:, -1].values
        
        print(f"  Seed {seed1} 剂量统计:")
        print(f"    Sum: {np.sum(dose1):.6e}, Mean: {np.mean(dose1):.6e}, Std: {np.std(dose1):.6e}")
        print(f"  Seed {seed2} 剂量统计:")
        print(f"    Sum: {np.sum(dose2):.6e}, Mean: {np.mean(dose2):.6e}, Std: {np.std(dose2):.6e}")
        
        # 差异
        diff = np.abs(dose1 - dose2)
        rel_diff = diff / (np.abs(dose1) + 1e-10)
        
        print(f"\n  差异分析:")
        print(f"    Max Abs Diff: {np.max(diff):.6e}")
        print(f"    Max Rel Diff: {np.max(rel_diff[np.isfinite(rel_diff)])*100:.6f}%")
        print(f"    Mean Rel Diff: {np.mean(rel_diff[np.isfinite(rel_diff)])*100:.6f}%")
        
        # 数据排序是否导致差异
        print(f"\n  数据顺序对比:")
        if np.array_equal(dose1, dose2):
            print(f"    ✗ 完全相同")
        else:
            print(f"    ✓ 不同")
            
            # 检查是否是排序问题
            if np.array_equal(np.sort(dose1), np.sort(dose2)):
                print(f"    (但排序后相同 - 可能只是输出顺序不同)")
            
    except Exception as e:
        print(f"  读取失败: {e}")

if __name__ == "__main__":
    print("\n╔════════════════════════════════════════════════════════════════════╗")
    print("║         DoseWater.csv 深入详细对比分析                          ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    
    for energy in [3.0, 5.0, 7.0, 10.0]:
        compare_dose_csv_detailed(energy, seed1=0, seed2=1)
