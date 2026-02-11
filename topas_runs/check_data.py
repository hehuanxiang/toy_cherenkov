#!/usr/bin/env python3
import pandas as pd
import numpy as np

# 读取数据
df = pd.read_csv('/home/xhh2c/project/toy_cherenkov/results/phsp/CherenkovKernel_PHSP.csv', 
                 comment='#', header=None, names=['X', 'Y', 'Z', 'Value'])

# 找到所有非零体素
nonzero = df[df['Value'] > 0]

print("="*60)
print("Data Distribution Analysis")
print("="*60)
print(f"\nTotal voxels: {len(df)}")
print(f"Non-zero voxels: {len(nonzero)}")
print(f"Percentage: {100*len(nonzero)/len(df):.4f}%")

print(f"\n--- Non-zero Value Statistics ---")
print(f"Min: {nonzero['Value'].min():.6e}")
print(f"Max: {nonzero['Value'].max():.6e}")
print(f"Mean: {nonzero['Value'].mean():.6e}")
print(f"Total: {nonzero['Value'].sum():.6e}")

print(f"\n--- Spatial Distribution (Index) ---")
print(f"X range: {nonzero['X'].min()} - {nonzero['X'].max()}")
print(f"Y range: {nonzero['Y'].min()} - {nonzero['Y'].max()}")
print(f"Z range: {nonzero['Z'].min()} - {nonzero['Z'].max()}")

print(f"\n--- Unique positions ---")
print(f"Unique X: {nonzero['X'].nunique()}")
print(f"Unique Y: {nonzero['Y'].nunique()}")
print(f"Unique Z: {nonzero['Z'].nunique()}")

print(f"\n--- First 20 non-zero voxels ---")
print(nonzero.head(20))

print(f"\n--- Z distribution ---")
z_counts = nonzero.groupby('Z').size()
print(z_counts)
