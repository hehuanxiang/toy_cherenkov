# TOPAS 计分器参考（基于源码）

本文件用中文说明每个内置 scorer 的输出格式、每一列代表什么含义、
以及数据如何解读。所有结论来自源码：
../../Applications/TOPAS/OpenTOPAS。

## 通用输出规则

### 1) Binned scorers（体素/网格输出，TsVBinnedScorer）
- 支持 OutputType: CSV, Binary, Root, XML, Dicom。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc)

#### CSV 文件结构
CSV 文件由两部分组成：
1) 以 # 开头的注释头部
2) 数据行

**头部包含：**
- TOPAS 版本、参数文件
- scorer 名称、组件/表面
- X/Y/Z 的 bin 信息
- Quantity 名称与单位
- Report 列表（Sum/Mean/Count 等）

源码: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc)

**数据行列格式（不按能量/时间分箱时）：**

```
X_idx, Y_idx, Z_idx, Value
```

- `X_idx`, `Y_idx`, `Z_idx`: 体素索引（从 0 开始）
- `Value`: 对应体素的统计值（由 Report 决定）

**行顺序：**
Z 最慢、Y 次之、X 最快。
源码: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc)

**如果开启能量/时间分箱：**
同一行会追加多个能量/时间 bin 的值（含 underflow/overflow）。
源码: [Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVBinnedScorer.cc)

**Value 列含义如何解释？**
取决于 `Sc/<name>/Report`：
- `Sum`: 累加值（默认）
- `Mean`: 平均值
- `Count_in_Bin`: 命中计数
- `Variance`, `Standard_Deviation` 等

### 2) Ntuple scorers（事件行输出，TsVNtupleScorer）
- 支持 OutputType: ASCII, Binary, ROOT；PhaseSpace 额外支持 Limited。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsVNtupleScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVNtupleScorer.cc)

**数据行：**每一行就是一次“事件/命中”的记录，列名由 scorer 注册。

## 如何在 TOPAS 参数文件中调用

### 1) 通用写法（binned）

最基本的 3 个参数：

```
s:Sc/<ScorerName>/Quantity  = "DoseToMedium"
s:Sc/<ScorerName>/Component = "Water"
s:Sc/<ScorerName>/OutputType = "CSV"
s:Sc/<ScorerName>/OutputFile = "/path/to/output/MyDose"
```

说明：
- `Quantity` 是 scorer 类型名称（大小写不敏感）。
- `Component` 指定几何组件名。
- `OutputType` 和 `OutputFile` 控制输出格式与文件名。

源码中 GUI 添加 scorer 的逻辑就是添加这些参数：
[Applications/TOPAS/OpenTOPAS/scoring/TsScoringHub.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoringHub.cc#L139-L150)

### 2) 表面类 scorer 的写法

表面类（SurfaceCurrent / SurfaceTrackCount / PhaseSpace）需要 `Surface`：

```
s:Sc/<ScorerName>/Quantity = "SurfaceCurrent"
sc:Sc/<ScorerName>/Surface = "Water/ZPlusSurface"
s:Sc/<ScorerName>/OutputType = "CSV"
```

源码中判断了这些 quantity 会走 Surface 形式：
[Applications/TOPAS/OpenTOPAS/scoring/TsScoringHub.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoringHub.cc#L144-L149)

### 3) Ntuple 类输出（PhaseSpace / OpticalPhotonCount）

```
s:Sc/Phsp/Quantity = "PhaseSpace"
sc:Sc/Phsp/Surface = "World/ZPlusSurface"
s:Sc/Phsp/OutputType = "ASCII"   # 或 Binary/ROOT/Limited
s:Sc/Phsp/OutputFile = "/path/to/output/Phsp"
```

PhaseSpace 支持 Limited 输出：
[Applications/TOPAS/OpenTOPAS/scoring/TsVNtupleScorer.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsVNtupleScorer.cc#L52-L58)

### 4) 典型剂量/能量示例

```
s:Sc/Dose/Quantity = "DoseToMedium"
s:Sc/Dose/Component = "Water"
s:Sc/Dose/OutputType = "CSV"
s:Sc/Dose/OutputFile = "/path/to/output/Dose"
i:Sc/Dose/XBins = 200
i:Sc/Dose/YBins = 200
i:Sc/Dose/ZBins = 200
```

### 5) 用于指定材料的剂量

```
s:Sc/DoseMat/Quantity = "DoseToMaterial"
s:Sc/DoseMat/Component = "Water"
s:Sc/DoseMat/Material = "G4_WATER"   # 参考材料
```


## 剂量与能量类 scorers

### DoseToMedium
- 用途：计算介质内的吸收剂量（Dose to Medium）。
- 输出格式: **binned**（CSV/Binary/Root/XML/Dicom）
- 单位: Gy
- 公式（源码逻辑）:
  `dose = edep / (density * voxel_volume) * weight * OutputWeightingFactor`
  然后 `AccumulateHit` 到体素。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreDoseToMedium.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreDoseToMedium.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是体素内**累计剂量**（默认 Report=Sum 时）。


### DoseToMaterial / DoseToWater
- 用途：把剂量换算到参考材料（水或指定材料）的剂量。
- 输出格式: **binned**
- 单位: Gy
- 公式（概要）：先算“当前材料的剂量”，再按 stopping power
  比例换算到参考材料（水或指定材料），再累加到体素。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreDoseToMaterial.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreDoseToMaterial.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是**参考材料剂量**（不是当前材料）。

### EnergyDeposit
- 用途：统计体素内能量沉积总量。
- 输出格式: **binned**
- 单位: MeV
- 公式：`edep = total_edep * weight`，累加到体素。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreEnergyDeposit.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreEnergyDeposit.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是体素内**总能量沉积**。

## 通量类 scorers

### Fluence
- 用途：通量的轨迹长度估计（track-length fluence）。
- 输出格式: **binned**
- 单位: 1/mm^2
- 公式：`quantity = stepLength / voxel_volume * weight`
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreFluence.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreFluence.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是体素内**通量的轨迹长度估计**。

### EnergyFluence
- 用途：能量通量（通量按粒子能量加权）。
- 输出格式: **binned**
- 单位: MeV/mm^2
- 公式：`quantity = stepLength / voxel_volume * weight * kinetic_energy`
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreEnergyFluence.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreEnergyFluence.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是**能量通量**（通量按能量加权）。

## LET 类 scorers

### ProtonLET
- 用途：质子的 LET（剂量加权或通量加权）。
- 输出格式: **binned**
- 单位: MeV/mm/(g/cm^3)
- 只统计质子。
- 先算 dE/dx，再按 WeightBy 选择剂量权重或通量权重，
  累加 `weight * (dE/dx / density)`。
- 最终结果会除以分母 scorer（ProtonLET_Denominator）。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreProtonLET.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreProtonLET.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是剂量加权或通量加权的 LET。

### ProtonLET_Denominator
- 用途：LET 归一化的分母 scorer（与 ProtonLET 配套）。
- 输出格式: **binned**
- 单位: 无
- 若通量权重：累加 `stepLength/mm`
- 若剂量权重：累加 `eDep/MeV`
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreProtonLET_Denominator.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreProtonLET_Denominator.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是 LET 归一化分母。

## 表面相关 scorers

### SurfaceCurrent
- 用途：统计通过指定表面的表面电流密度。
- 输出格式: **binned（表面分箱）**
- 单位: 1/mm^2
- 逻辑：只统计命中指定表面的步长。
  `quantity = weight / surface_area`。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreSurfaceCurrent.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreSurfaceCurrent.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`（表面分箱）
- `Value` 是表面电流密度。

### SurfaceTrackCount
- 用途：统计通过指定表面的轨迹计数（加权）。
- 输出格式: **binned（表面分箱）**
- 单位: 无
- 逻辑：命中表面时累加 `weight`。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreSurfaceTrackCount.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreSurfaceTrackCount.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`（表面分箱）
- `Value` 是表面轨迹计数（加权）。

### KineticEnergyAtSurface
- 用途：设计上用于表面动能统计，但当前实现更像“边界命中计数”。
- 输出格式: **binned（表面分箱）**
- 单位: MeV
- 源码中当前实现只在边界命中时累加 `weight`，并未显式累加能量。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreKineticEnergyAtSurface.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreKineticEnergyAtSurface.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`（表面分箱）
- `Value` 实际更像“边界命中计数（加权）”。

## 计数与电荷类 scorers

### StepCount
- 用途：统计体素内步数（加权）。
- 输出格式: **binned**
- 单位: 无
- 逻辑：每步累加 `weight`。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreStepCount.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreStepCount.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是体素内步数计数（加权）。

### OriginCount
- 用途：统计在体素内产生的轨迹起点数量。
- 输出格式: **binned**
- 单位: 无
- 逻辑：若当前轨迹步号为 1，则累加 1。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreOriginCount.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreOriginCount.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是体素内“轨迹起点”计数。

### Charge
- 用途：统计体素内净电荷沉积（停止加电荷、生成扣电荷）。
- 输出格式: **binned**
- 单位: e+
- 逻辑：粒子停止时加电荷，二次粒子产生时减电荷。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreCharge.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreCharge.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是体素内净电荷沉积。

### EffectiveCharge
- 用途：与 Charge 类似，但用有效电荷，反映动态电荷态。
- 输出格式: **binned**
- 单位: e+
- 逻辑：与 Charge 类似，但使用 pre-step 的有效电荷。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreEffectiveCharge.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreEffectiveCharge.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是体素内净有效电荷。

## 辐射防护与 PET

### AmbientDoseEquivalent
- 用途：按能量-系数曲线把通量换算为环境剂量当量。
- 输出格式: **binned**
- 单位: Sv
- 逻辑：只统计指定粒子；
  `quantity = stepLength / voxel_volume * weight`，
  再乘以能量对应的 fluence-to-dose 系数。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreAmbientDoseEquivalent.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreAmbientDoseEquivalent.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是体素内环境剂量当量。

### PET
- 用途：基于截面表估算 PET 同位素生成。
- 输出格式: **binned**
- 单位: 无
- 逻辑：只针对质子；
  `quantity = stepLength * nAtoms * abundance * crossSection / volume`，
  乘以权重后累加。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScorePET.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScorePET.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是 PET 生成估计值。

## TrackLengthEstimator

### TrackLengthEstimator
- 用途：用 mu_en 表做剂量的轨迹长度估计（kerma 类）。
- 输出格式: **binned**
- 单位: Gy
- 逻辑：读取 mu_en 表，
  `quantity = mu_en(ekin) * ekin * stepLength * weight / volume`
  累加到体素。
  源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreTrackLengthEstimator.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreTrackLengthEstimator.cc)

**CSV 列解释：**
`X_idx, Y_idx, Z_idx, Value`
- `Value` 是基于 mu_en 的剂量估计。

## Ntuple 输出 scorers

### PhaseSpace
- 用途：记录粒子穿过指定表面的相空间（位置、方向、能量等）。
- 输出格式: **ntuple**（ASCII/Binary/ROOT；额外支持 Limited）
- 源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScorePhaseSpace.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScorePhaseSpace.cc)

**Limited 模式列：**
- Particle Type（z 方向符号）
- Energy（新 history 记为负值）
- Position X, Y, Z
- Direction Cosine X, Y
- Weight

**完整模式列：**
- Position X, Y, Z
- Direction Cosine X, Y
- Energy
- Weight
- Particle Type（PDG）
- CosZIsNegative（Z 方向为负的标志）
- IsNewHistory（是否为 history 的首条记录）
- 可选字段：TOPAS time、TOF、Run/Event/Track/Parent ID、
  charge、creator process、vertex 信息、随机种子

**数据解读：**
每一行对应一次粒子穿过指定表面的记录。

### OpticalPhotonCount
- 用途：记录光子在边界探测事件（位置、波长、时间、过程）。
- 输出格式: **ntuple**（ASCII/Binary/ROOT）
- 源码: [Applications/TOPAS/OpenTOPAS/scoring/TsScoreOpticalPhotonCount.cc](../../Applications/TOPAS/OpenTOPAS/scoring/TsScoreOpticalPhotonCount.cc)

**列：**
- Local position X, Y, Z
- Wavelength
- Arrival time
- ProcessID（1=Scintillation, 2=Cerenkov, 3=Absorption）

**数据解读：**
每一行对应一次在边界的光子探测事件。

## 数据解读注意事项

- 对于 binned 输出，值是“每个体素/分箱”的结果；如果需要物理积分，
  需要结合体素体积或使用 Sum 列。
- 对于 ntuple 输出，每一行就是一次事件，不是网格值。
- 画图前先确认坐标系和束流方向（PhaseSpace 里有方向余弦字段）。

如果你希望某个 scorer 写得更详细（参数、默认值、边界条件），告诉我名字。
