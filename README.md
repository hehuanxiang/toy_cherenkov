# Cherenkov toy project — 简洁工作流 🚀

本项目用于运行 TOPAS Cherenkov 模拟，采用**配置驱动 + 占位符模板**的简化方案。

---

## 快速开始

### 1. 编辑配置

修改 `config/data_matrix.yaml`：

```yaml
beam:
  energies_MeV: [3.0, 5.0, 7.0, 10.0]

monte_carlo:
  seeds: [0, 1, 2, 3, 4]
  histories_per_run: 100000
```

### 2. 查看模板中的占位符

`topas_runs/cherenkov_3.txt` 中的占位符：
- `@BEAM_ENERGY@` → 从配置读取能量（MeV）
- `@RANDOM_SEED@` → 从配置读取种子
  - 注意：TOPAS 使用的参数名为 `i:Ts/Seed`（已修正模板）。如果你需要控制随机数，请确保模板中使用 `i:Ts/Seed = @RANDOM_SEED@`，并在 `config/data_matrix.yaml` 中设置不同的种子。
- `@NUM_HISTORIES@` → 从配置读取历史数
- `@OUTPUT_DIR@` → 运行输出目录

### 3. 运行批量模拟

```bash
bash scripts/batch_topas.sh config/data_matrix.yaml topas_runs/cherenkov_3.txt
```

此命令将自动循环所有能量和种子组合，为每个生成参数文件并运行 TOPAS。

### 4. 生成分析图表

```bash
bash scripts/run_analysis.sh results/cherenkov_dataset plots
```

此命令扫描结果目录并自动调用绘图脚本。

---

## 配置文件说明

### `config/data_matrix.yaml`

```yaml
project:
  name: toy_cherenkov
  output_root: results/cherenkov_dataset        # 所有输出的根目录

monte_carlo:
  seeds: [0, 1, 2, 3, 4]                        # MC 种子列表
  histories_per_run: 100000                     # 每次运行的粒子数

beam:
  energies_MeV: [3.0, 5.0, 7.0, 10.0]          # 能量扫描点
```

---

## 目录结构

```
toy_cherenkov/
├── config/
│   └── data_matrix.yaml              ← 配置文件
├── topas_runs/
│   └── cherenkov_3.txt               ← 参数模板（含占位符）
├── scripts/
│   ├── batch_topas.sh                ← 循环运行模拟
│   ├── run_analysis.sh               ← 自动分析和绘图
│   ├── plot_dosewater.py             ← 单个剂量图
│   ├── plot_phasespace.py            ← 单个相空间图
│   └── run_topas.sh                  ← 单次运行（legacy）
├── results/
│   └── cherenkov_dataset/energy_*/seed_*/
└── plots/                            ← 分析图表输出
```

---

## 主要脚本说明 🔧

### `scripts/batch_topas.sh`

从 YAML 配置循环运行 TOPAS：

```bash
bash scripts/batch_topas.sh config/data_matrix.yaml topas_runs/cherenkov_3.txt
```

工作流程：
1. 读取配置（能量、种子、历史数）
2. 为每个 (能量, 种子) 组合：
   - 从模板复制参数文件
   - 用 sed 替换占位符
   - 运行 topas

输出目录：`results/cherenkov_dataset/energy_*/seed_*/`

### `scripts/run_analysis.sh`

扫描结果目录并自动调用绘图脚本：

```bash
bash scripts/run_analysis.sh results/cherenkov_dataset plots
```

### `scripts/plot_dosewater.py` — 剂量分布分析

```bash
# 单个 CSV
python scripts/plot_dosewater.py /path/to/DoseWater.csv -o plots

# 递归查找
python scripts/plot_dosewater.py /path/to/results_dir -r -o plots
```

**输出：**
- `_depth_mean.png` : 深度-剂量曲线
- `_xy_zcenter.png` : 中心 Z 平面热图
- `_xy_zmax.png` : 最大平均剂量平面热图
- `_hist.png` : 剂量直方图
- `_stats.txt` : 统计摘要

### `scripts/plot_phasespace.py` — 相空间分析

```bash
# 单个相空间
python scripts/plot_phasespace.py /path/to/CameraPS.phsp -o plots

# 递归查找
python scripts/plot_phasespace.py /path/to/results_dir -r --pattern "*.phsp" -o plots

# 仅光子
python scripts/plot_phasespace.py /path/to/results_dir -r --filter-pdg 22 -o plots
```

**输出：**
- `_xy_scatter.png` : XY 散点（按能量着色）
- `_xy_heatmap.png` : XY 密度热图
- `_radial_profile.png` : 径向分布
- `_angle_theta_hist.png` : **极角（θ = arccos(uz)，相对于 +Z 束流轴）**
- `_angle_phi_hist.png` : 方位角分布
- `_energy_hist.png` : 能量分布
- `_tof_hist.png` : 飞行时间分布
- `_stats.txt` : 统计摘要

---

## 工作流示例

**小规模测试（1 能量 × 1 种子）：**

编辑 `config/data_matrix.yaml`：
```yaml
beam:
  energies_MeV: [5.0]
monte_carlo:
  seeds: [0]
```

运行：
```bash
bash scripts/batch_topas.sh config/data_matrix.yaml topas_runs/cherenkov_3.txt
bash scripts/run_analysis.sh results/cherenkov_dataset plots
```

**完整扫描（4 能量 × 5 种子）：**

编辑 `config/data_matrix.yaml`：
```yaml
beam:
  energies_MeV: [3.0, 5.0, 7.0, 10.0]
monte_carlo:
  seeds: [0, 1, 2, 3, 4]
```

运行：
```bash
bash scripts/batch_topas.sh config/data_matrix.yaml topas_runs/cherenkov_3.txt
bash scripts/run_analysis.sh results/cherenkov_dataset plots
```

---

## 故障排除

### topas 命令未找到

若看到 "WARNING: 'topas' not found"：

1. 确保 TOPAS 已安装
2. 加载环境（如果使用 module system）：
   ```bash
   module load topas
   ```
3. 参数文件已准备好，手动运行：
   ```bash
   topas results/cherenkov_dataset/energy_5_0MeV/seed_0/cherenkov_run.txt
   ```

### 绘图依赖缺失

安装依赖：
```bash
pip install numpy pandas matplotlib
```

### 随机数/种子行为（重要）

如果你希望不同的 `seed` 产生统计独立的结果，请注意：

- TOPAS 接受的随机数参数为 `i:Ts/Seed`（范围 0..2147483647）。我们已在模板中使用该参数。
- 有时演示模板或特定配置可能会导致每次运行使用相同的 RNG 状态，出现看似相同的输出。
- 验证方法：在生成的参数文件中检查 `i:Ts/Seed = <seed>` 是否正确写入；若写入正确但结果仍相同，请尝试：

```bash
# 仅重跑单个 seed 快速验证
bash scripts/batch_topas.sh config/data_matrix.yaml topas_runs/cherenkov_3.txt
# 或手动运行某个参数文件
topas results/cherenkov_dataset/energy_3_0MeV/seed_1/cherenkov_run.txt
```

- 若仍然相同，参考 TOPAS 文档中关于 "Random Number Seed" 的章节，或尝试启用随机数统计输出（例如文档中建议的选项）以诊断 RNG 行为。

---

## 核心设计原则

- **占位符方案** — 在 TOPAS 模板中使用 `@PARAM@` 占位符，脚本通过 sed 替换
- **配置驱动** — 修改 YAML 即可改变所有参数，无需编辑脚本
- **自动组织** — `energy_*/seed_*/` 目录结构便于后处理
- **模块化绘图** — 单文件绘图可独立调用或批量处理

---

**最后更新：** 2026-02-06
