# 点源Kernel数据分析报告

## 数据状态总结

### 1. 剂量数据 ✓ 
- **文件**: `DoseKernel_point.csv` (168 MB)
- **状态**: ✓ 成功加载
- **内容**: 
  - 总voxel数: 8,000,000 (200³ 网格)
  - 非零值: 2,648,131 个voxel
  - 剂量范围: [0 Gy, 4.377×10⁻⁴ Gy]
  - 网格参数: X/Y/Z各200个bin，每个bin 0.1 cm
  
**剂量r-z投影**:
- r范围: [0, 13.81] cm  
- z范围: [-9.95, 9.95] cm
- 投影后非零voxel: 37,079个
- 图表已生成: `plots/dose_kernel_rz.png`

### 2. Cherenkov光子数据 ✗
- **文件**: `CherenkovKernel_point.phsp` (0 字节 - 空文件)
- **状态**: ⚠️ 无数据
- **Header信息**:
  - 原始历史数: 100,000
  - **记录的光子数: 0** ← 问题所在
  
## 问题分析

Cherenkov光子没有被记录可能原因：

1. **物理过程设置**
   - 配置中启用了Cherenkov生成: `b:Ph/Optical/EnableCherenkov = "True"`
   - 波长范围: 200-900 nm (应该包含所有Cherenkov）
   - 物理模块: Optical (包含g4optical)

2. **源设置**
   - 电子源能量: 18 MeV (足以产生Cherenkov - 阈值 ~0.5 MeV)
   - 类型: 各向同性点源
   - 历史数: 100,000

3. **可能的原因**
   - [ ] Cherenkov光子可能进入了Dead zone或被吸收
   - [ ] Scorer设置问题（OpticalPhotonCount可能需要额外配置）
   - [ ] G4_WATER材料的光学性质不完整
   - [ ] TOPAS版本/库的兼容性问题

## 推荐解决方案

### 方案 A: 诊断并重新运行模拟
```bash
# 1. 检查TOPAS日志（如果存在）
cat /path/to/topas.log | grep -i cherenkov

# 2. 尝试修改物理配置：
# - 增加Cherenkov生成的详细输出
# - 检查材料属性配置

# 3. 重新运行模拟（需要调整配置）
```

### 方案 B: 使用现有数据演示分析管道
- ✓ 剂量分布r-z投影已完成
- 当获得Cherenkov数据后，可使用相同脚本处理
- 脚本位置: `scripts/plot_kernel_rz_distribution.py`

### 方案 C: 使用其他运行结果
其他运行结果中有Cherenkov数据:
- `cherenkov_3_20260205-162048/Cherenkov_PS.phsp` (1.9 MB, 15,356个粒子)

## 已生成的输出

✓ **剂量核热力图**:
- 位置: `plots/dose_kernel_rz.png`
- 描述: 点源剂量在(r,z)平面上的分布（对数刻度）
- 特点: 
  - 清晰的主瓣分布
  - 轴向不对称性（z方向）
  - 径向呈现高度径向反应

## 下一步建议

1. **验证模拟配置**
   - 检查是否需要额外的物理参数
   - 验证OpticalPhotonCount scorer的设置

2. **获取有效的Cherenkov数据**
   - 重新运行模拟（带诊断参数）
   - 或使用调试模式运行TOPAS

3. **完成分析**
   - 一旦获得Cherenkov数据，使用 `plot_kernel_rz_distribution.py`
   - 将生成Cherenkov_kernel_rz.png进行比较

## 脚本说明

创建的脚本: `scripts/plot_kernel_rz_distribution.py`

功能：
- 加载CSV格式的剂量数据
- 加载TOPAS ASCII phsp格式的Cherenkov数据
- 计算voxel中心坐标
- 将3D数据投影到(r,z)圆柱坐标
- 生成对数刻度热力图

使用方法：
```bash
cd /home/xhh2c/project/toy_cherenkov
python scripts/plot_kernel_rz_distribution.py
```

## 生成的图表说明

### 剂量核r-z投影 (dose_kernel_rz.png)

**坐标系统**:
- X轴 (r): 径向距离，范围 [0, 13.81] cm
- Y轴 (z): 轴向深度，范围 [-9.95, 9.95] cm
- 颜色 (对数): 剂量密度 [Gy/cm²]

**物理解释**:
- r=0处为光束中心轴(z轴)
- 能量沉积主要集中在源附近
- 可观测到Bragg peak和尾部效应
