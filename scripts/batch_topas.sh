#!/usr/bin/env bash
# ============================================================
# batch_topas.sh - 从 YAML 配置循环运行 TOPAS
# ============================================================
# 用法：
#   bash scripts/batch_topas.sh config/data_matrix.yaml topas_runs/cherenkov_3.txt
#
# 工作流程：
#   1. 读取 YAML 配置（能量列表、种子列表、历史数等）
#   2. 对每个 (能量, 种子) 组合：
#      - 从模板复制参数文件
#      - 用 sed 替换占位符（@BEAM_ENERGY@、@RANDOM_SEED@、@NUM_HISTORIES@）
#      - 运行 topas

set -uo pipefail

if [ $# -lt 2 ]; then
    echo "Usage: $0 config.yaml template.txt"
    exit 1
fi

CONFIG_PATH="$1"
TEMPLATE_PATH="$2"

if [ ! -f "$CONFIG_PATH" ]; then
    echo "Error: Config file not found: $CONFIG_PATH"
    exit 1
fi

if [ ! -f "$TEMPLATE_PATH" ]; then
    echo "Error: Template file not found: $TEMPLATE_PATH"
    exit 1
fi

# ============================================================
# 简单的 YAML 参数解析（使用 grep + sed）
# ============================================================

parse_yaml() {
    local yaml_file="$1"
    
    # 提取 output_root
    OUTPUT_ROOT=$(grep "output_root:" "$yaml_file" | head -1 | sed 's/.*: *//; s/[[:space:]]*#.*//' | tr -d '"' | tr -d "'")
    [ -z "$OUTPUT_ROOT" ] && OUTPUT_ROOT="results/cherenkov_dataset"
    
    # 提取 seeds: [0, 1, 2, ...] 并转换为数组
    # 使用 tr 和 sed 将 "0, 1, 2" 转换为多行，然后逐行读取
    SEEDS_STR=$(grep "seeds:" "$yaml_file" | head -1 | sed 's/.*\[\(.*\)\].*/\1/')
    SEEDS=()
    for seed in $(echo "$SEEDS_STR" | tr ',' '\n'); do
        seed=$(echo "$seed" | xargs)
        [ -n "$seed" ] && SEEDS+=("$seed")
    done
    
    # 提取 energies_MeV: [3.0, 5.0, ...] 并转换为数组
    ENERGIES_STR=$(grep "energies_MeV:" "$yaml_file" | head -1 | sed 's/.*\[\(.*\)\].*/\1/')
    ENERGIES=()
    for energy in $(echo "$ENERGIES_STR" | tr ',' '\n'); do
        energy=$(echo "$energy" | xargs)
        [ -n "$energy" ] && ENERGIES+=("$energy")
    done
    
    # 提取 histories_per_run
    HISTORIES=$(grep "histories_per_run:" "$yaml_file" | head -1 | sed 's/.*: *//; s/[[:space:]]*#.*//')
    [ -z "$HISTORIES" ] && HISTORIES="100000"
}

echo "Parsing config: $CONFIG_PATH"
parse_yaml "$CONFIG_PATH"

echo "Output root: $OUTPUT_ROOT"
echo "Seeds: ${SEEDS[*]}"
echo "Energies (MeV): ${ENERGIES[*]}"
echo "Histories: $HISTORIES"
echo ""

mkdir -p "$OUTPUT_ROOT"

# ============================================================
# 循环遍历数据矩阵
# ============================================================

total_runs=$(( ${#ENERGIES[@]} * ${#SEEDS[@]} ))
run_counter=0

for energy in "${ENERGIES[@]}"; do
    for seed in "${SEEDS[@]}"; do
        run_counter=$((run_counter + 1))
        
        # 生成输出子目录
        energy_str=$(printf "%.1f" "$energy" | tr '.' '_')
        RUN_OUTDIR="$OUTPUT_ROOT/energy_${energy_str}MeV/seed_${seed}"
        mkdir -p "$RUN_OUTDIR"
        
        # 生成该运行的参数文件（从模板复制并替换占位符）
        RUN_PARAM="$RUN_OUTDIR/cherenkov_run.txt"
        cp "$TEMPLATE_PATH" "$RUN_PARAM"
        
        # 用 sed 替换占位符
        sed -i "s/@BEAM_ENERGY@/$energy/g" "$RUN_PARAM"
        sed -i "s/@RANDOM_SEED@/$seed/g" "$RUN_PARAM"
        sed -i "s/@NUM_HISTORIES@/$HISTORIES/g" "$RUN_PARAM"
        
        # 若参数文件中有 OutputFile 占位符，也替换为该运行的输出目录
        # 例如：OutputFile = "@OUTPUT_DIR@/DoseWater"
        sed -i "s|@OUTPUT_DIR@|$RUN_OUTDIR|g" "$RUN_PARAM"
        
        echo "[$run_counter / $total_runs] E=${energy} MeV, Seed=${seed}"
        echo "  Param: $RUN_PARAM"
        
        # 运行 topas
        LOGFILE="$RUN_OUTDIR/topas.log"
        if command -v topas &>/dev/null; then
            if topas "$RUN_PARAM" > "$LOGFILE" 2>&1; then
                echo "  Status: SUCCESS ✓"
            else
                echo "  Status: FAILED (see $LOGFILE)"
            fi
        else
            echo "  WARNING: 'topas' not found in PATH"
            echo "  Prepared: $RUN_PARAM (run manually or load TOPAS environment)"
        fi
        echo ""
    done
done

echo "======================================================================"
echo "Batch completed: $total_runs parameter files prepared"
echo "Output structure: $OUTPUT_ROOT/energy_*/seed_*/"
echo "======================================================================"
