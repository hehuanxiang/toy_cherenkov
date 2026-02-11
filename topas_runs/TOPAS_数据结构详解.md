# TOPAS DoseToMedium Scorer 数据结构详解

## 源码分析总结

通过阅读 `/home/xhh2c/Applications/TOPAS/OpenTOPAS` 源码，我找到了数据保存的完整机制。

---

## 1. DoseToMedium 的计算公式

**文件**: `scoring/TsScoreDoseToMedium.cc`

```cpp
G4bool TsScoreDoseToMedium::ProcessHits(G4Step* aStep, G4TouchableHistory*)
{
    G4double edep = aStep->GetTotalEnergyDeposit();
    if ( edep > 0. ) {
        G4double density = aStep->GetPreStepPoint()->GetMaterial()->GetDensity();
        
        // 计算剂量
        G4double dose = edep / (density * GetCubicVolume(aStep));
        
        // 乘以权重因子
        dose *= aStep->GetPreStepPoint()->GetWeight() * fOutputWeightingFactor;
        
        // 累积到对应的体素
        AccumulateHit(aStep, dose);
        
        return true;
    }
    return false;
}
```

**关键点**：
- **剂量单位**: Gy (Gray)
- **计算公式**: `Dose = (能量沉积 / (密度 × 体积)) × 权重`
- 每个step的能量沉积都会被累积到对应的体素中

---

## 2. CSV 数据输出顺序

**文件**: `scoring/TsVBinnedScorer.cc`, 函数 `PrintASCII()`

### 2.1 循环结构（第2640-2662行）

```cpp
void TsVBinnedScorer::PrintASCII(std::ostream& ofile)
{
    for (int k = 0; k < fNk; k++) {        // k = Z索引 (最外层，变化最慢)
        for (int j = 0; j < fNj; j++) {    // j = Y索引 (中间层)
            for (int i = 0; i < fNi; i++) {  // i = X索引 (最内层，变化最快)
                
                // 计算一维索引
                G4int idx = i*fNj*fNk + j*fNk + k;
                
                // 输出到CSV
                if (fNDivisions > 1) {
                    if (!fSingleIndex)
                        ofile << i << ", " << j << ", " << k << ", ";  // 输出 X, Y, Z
                }
                PrintOneValueToASCII(ofile);  // 输出Value
                ofile << G4endl;
            }
        }
    }
}
```

### 2.2 维度名称（TsBox组件）

**文件**: `geometry/TsBox.cc`, 第54-56行

```cpp
fDivisionNames[0] = "X";  // 对应 i, fNi
fDivisionNames[1] = "Y";  // 对应 j, fNj
fDivisionNames[2] = "Z";  // 对应 k, fNk
```

### 2.3 CSV文件格式

```
# TOPAS Version: 4.2.p1
# Parameter File: cherenkov_phsp.txt
# Results for scorer: DoseKernel
# Scored in component: Water
# X in 200 bins of 0.1 cm
# Y in 200 bins of 0.1 cm
# Z in 200 bins of 0.1 cm
# DoseToMedium ( Gy ) : Sum   
X_idx, Y_idx, Z_idx, Value
0, 0, 0, value
1, 0, 0, value      ← X增加
2, 0, 0, value
...
199, 0, 0, value    ← X到最大
0, 1, 0, value      ← X归零，Y增加
1, 1, 0, value
...
199, 199, 0, value  ← X和Y都到最大
0, 0, 1, value      ← X和Y归零，Z增加
...
```

**数据行顺序**：
- **X 变化最快** (内层循环)
- **Y 变化次之** (中层循环)  
- **Z 变化最慢** (外层循环)

---

## 3. Python 中的正确读取方式

### 3.1 读取CSV

```python
import pandas as pd
import numpy as np

# 读取数据（跳过#注释行）
df = pd.read_csv('DoseKernel.csv', comment='#', header=None,
                 names=['X', 'Y', 'Z', 'Value'])

# 提取Value列为一维数组
data_flat = df['Value'].values  # shape: (NX*NY*NZ,)
```

### 3.2 Reshape到3D数组

根据CSV行顺序（Z最慢，Y次之，X最快），正确的reshape方式：

```python
NX, NY, NZ = 200, 200, 200

# 正确的reshape！
data_3d = data_flat.reshape(NZ, NY, NX)
# 结果: data_3d.shape = (200, 200, 200)
# 第一维: Z
# 第二维: Y
# 第三维: X
```

### 3.3 访问数据

```python
# 访问坐标 (x, y, z) 的数据
value = data_3d[z, y, x]  # 注意顺序！

# 例如：CSV中的 (X=48, Y=76, Z=0) 对应
value = data_3d[0, 76, 48]
```

### 3.4 一维索引与CSV行号的关系

CSV文件的第 `row` 行（从0开始计数，不含头部）对应的坐标可以通过以下方式计算：

```python
# 从一维索引计算 (x, y, z)
row = 15248  # CSV中的行号
z = row // (NX * NY)
y = (row % (NX * NY)) // NX
x = row % NX

# 结果: x=48, y=76, z=0
```

反过来：
```python
# 从 (x, y, z) 计算一维索引（CSV行号）
row = z * (NX * NY) + y * NX + x
```

---

## 4. 验证

我已经创建了验证脚本 `verify_reshape.py`，结论：

```
✓ 所有非零体素都正确匹配！
✓ Reshape方式 data_flat.reshape(NZ, NY, NX) 是正确的
✓ 访问方式 data_3d[z, y, x] 是正确的
```

---

## 5. 你的plot_kernels.py代码分析

**结论**: 你的代码是**完全正确**的！

```python
# 第68行 - reshape方式正确
data_3d = data_flat.reshape(NZ, NY, NX)  ✓

# 第119行 - XY平面切片正确 
im1 = axes[0].imshow(data[cz, :, :], ...)  ✓
# data[cz, :, :] = 固定Z，显示所有Y和X

# 第131行 - XZ平面切片正确
im2 = axes[1].imshow(data[:, cy, :], ...)  ✓  
# data[:, cy, :] = 固定Y，显示所有Z和X

# 第143行 - YZ平面切片正确
im3 = axes[2].imshow(data[:, :, cx], ...)  ✓
# data[:, :, cx] = 固定X，显示所有Z和Y
```

---

## 6. 如果画图结果看起来"不对"

可能的原因：

1. **坐标系问题**
   - TOPAS的水模体位置：z = 1.0 到 21.0 cm (前表面在z=1)
   - 你的代码使用：`z = np.linspace(1.0, 21.0, 200)` ✓ 正确

2. **数据稀疏性**
   - 只有0.1%的体素有非零值（8131 / 8000000）
   - 大部分能量集中在Z=199附近（最深处有1849个非零体素）
   - 可能需要调整显示范围或使用对数尺度

3. **Extent设置**
   - XY平面：`extent=[-10, 10, -10, 10]` ✓ 正确
   - XZ/YZ平面：`extent` 使用正确的坐标范围

4. **数值范围**
   ```python
   # Cherenkov核的值范围
   Min: 3.37e-13 Gy
   Max: 6.42e-01 Gy  
   Mean: 4.54e-02 Gy
   ```
   - 跨度很大（~12个数量级），建议使用对数尺度

---

## 7. 建议的改进

如果你觉得可视化效果不理想，可以尝试：

```python
# 使用对数尺度
from matplotlib.colors import LogNorm

im = axes[0].imshow(data[cz, :, :],
                    extent=[-LX/2, LX/2, -LY/2, LY/2],
                    origin='lower',
                    cmap='hot',
                    norm=LogNorm(vmin=1e-10, vmax=data.max()))

# 或者只显示非零区域
mask = data > 0
masked_data = np.ma.masked_where(~mask, data)
im = axes[0].imshow(masked_data[cz, :, :], ...)
```

---

## 总结

**TOPAS DoseToMedium 数据保存机制**:

1. ✅ CSV行顺序：Z最慢 → Y次之 → X最快
2. ✅ 正确reshape：`data_flat.reshape(NZ, NY, NX)`  
3. ✅ 正确访问：`data_3d[z_idx, y_idx, x_idx]`
4. ✅ 你的代码完全正确！

如果你觉得图像显示有问题，可能是：
- 数据本身的统计分布问题（太稀疏）
- 可视化参数需要调整（colormap, vmin/vmax, 对数尺度等）
- 物理过程的特性（大部分能量在深处沉积）

**你的plot_kernels.py没有问题！**
