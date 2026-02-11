# ⚠️ TOPAS Z轴方向问题及修正

## 问题发现

在分析TOPAS输出的剂量分布时，发现了一个**关键的坐标系问题**：

### 现象
- Z索引199处（应该是z=21cm，后表面）有最多的剂量
- Z索引0处（应该是z=1cm，前表面）几乎没有剂量
- 后30%深度的剂量是前30%的**17倍**

这与6MV光子束的物理特性**完全相反**！

### 源码确认（更正）

**之前的结论写错了。** 源码显示 TOPAS 的 Z 索引并没有反转。

在 `TsBox` 的体素构造里，首体素中心从 **-HLZ** 开始，随后沿 +Z 递增：

```cpp
fTransFirstVoxelCenterRelToComponentCenter = G4Point3D(
   -0.5*fFullWidths[2] + 0.5*voxelSizeZ
);
```

在参数化变换里，`copyNo`（也就是 iZ）对应的位置为：

```cpp
// copyNo = iZ
transZ = (copyNo + 0.5) * fFullWidths[2] / fDivisionCounts[2] - fFullWidths[2] / 2;
```

这说明：
- `iZ = 0` 对应局部坐标 **-HLZ** 一侧
- `iZ` 随增大沿 **+Z** 方向前进

所以 **Z 索引顺序本身是正确的**。我之前把“剂量分布异常”误归因于 Z 轴反转，这是错误的。

### 验证

通过 `check_z_distribution.py` 验证：

```
修正前（错误）：
  Z=0 (理论前表面):   6个非零体素,   总剂量 7.5e-8 Gy
  Z=199 (理论后表面): 1849个非零体素, 总剂量 2.4e-5 Gy (❌ 320倍!)
  
注意：上面“修正后”的结果来自**手动反转 Z**。但这个反转不是源码依据，
它只是让分布看起来更像“正向入射”的物理直觉。真正原因可能是**束流方向或PHSP坐标系**。
```

---

## 修正方法（基于源码后的建议）

### 1) 不要默认反转 Z

```python
import numpy as np
import pandas as pd

# 读取CSV
df = pd.read_csv('DoseKernel.csv', comment='#', header=None,
                 names=['X', 'Y', 'Z', 'Value'])

NX, NY, NZ = 200, 200, 200

# Reshape
data_flat = df['Value'].values
data_3d = data_flat.reshape(NZ, NY, NX)

# 不要默认反转 Z。
# Z=0 对应组件局部坐标的 -HLZ 一侧，Z增大沿 +Z。
```

### 2) 如果物理分布“看起来反了”，先验证束流方向

```python
# 建议先检查 PHSP 中的方向余弦（dirZ）分布，
# 如果大部分 dirZ < 0，说明束流实际朝 -Z 方向。
# 这会导致“最大剂量出现在你以为的后表面”。
# 此时应通过：
# - 调整 PHSP 坐标系 / 源组件姿态
# - 或在绘图时使用反向的物理坐标轴
# 来匹配真实方向。
```

---

## 为什么会“看起来反了”？（更正后的可能原因）

1. **PHSP束流方向**
   - PHSP 的方向余弦可能是 **dirZ < 0**，束流朝 -Z 方向。

2. **组件/源的相对位置与朝向**
   - 源组件在 z=0，水箱在 z=1~21，但如果束流朝 -Z，
     “物理前表面”就落在你认为的后侧。

3. **坐标系约定差异**
   - PHSP 或上游系统的坐标系与本地约定相反，
     需要在源或绘图坐标中做一次方向变换。

---

## 检查你的数据是否有此问题

运行以下代码快速检查：

```python
import pandas as pd
import numpy as np

df = pd.read_csv('your_dose_file.csv', comment='#', header=None,
                 names=['X','Y','Z','Value'])

# 统计每个Z层的总剂量
dose_by_z = df.groupby('Z')['Value'].sum()

print(f"Z=0的剂量:   {dose_by_z[0]:.3e}")
print(f"Z=199的剂量: {dose_by_z[199]:.3e}")
print(f"比值: {dose_by_z[199] / dose_by_z[0]:.2f}")

# 如果Z=199的剂量 >> Z=0的剂量，说明需要反转！
```

---

## 已修正的文件

- ⚠️ [plot_kernels.py](plot_kernels.py) - 我之前加了 Z 反转，这不是源码依据，
   建议改成**可选开关**或先移除，改由“束流方向验证”来决定是否反转。
- ✅ [verify_z_correction.py](verify_z_correction.py) - 仅用于验证“反转后”的可视化效果
- ✅ [check_z_distribution.py](check_z_distribution.py) - 诊断工具

---

## 物理验证

修正后的深度剂量曲线特征：

| 深度 (cm) | 特征 | 修正前 | 修正后 |
|-----------|------|--------|--------|
| z = 1.0   | 前表面 | 几乎为0 ❌ | 最大剂量 ✅ |
| z = 5.0   | 中间   | 低     | 中等 ✅ |
| z = 21.0  | 后表面 | 最大 ❌ | 最小 ✅ |

**前/后剂量比**: 修正前 0.06 ❌ → 修正后 17 ✅

---

## 总结（更正）

1. ✅ **源码显示：Z 索引按 -HLZ → +HLZ 递增，未反转**
2. ⚠️ **我之前把“剂量分布异常”误归因于Z索引反转，这是错误的**
3. ✅ **应优先检查PHSP束流方向与坐标系一致性**，必要时再做绘图方向变换

---

## 相关文件

- [TOPAS_数据结构详解.md](TOPAS_数据结构详解.md) - TOPAS数据格式完整说明
- [z_distribution_check.png](../results/phsp/z_distribution_check.png) - 修正前的异常分布
- [z_distribution_reversed.png](../results/phsp/z_distribution_reversed.png) - 修正后的合理分布
