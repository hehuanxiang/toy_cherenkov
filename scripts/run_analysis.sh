#!/usr/bin/env bash
# ============================================================
# run_analysis.sh - 扫描结果目录并调用绘图脚本
# ============================================================
# 用法：
#   bash scripts/run_analysis.sh results/cherenkov_dataset plots

RESULTS_DIR="${1:-results/cherenkov_dataset}"
OUTPUT_DIR="${2:-plots}"

if [ ! -d "$RESULTS_DIR" ]; then
    echo "Error: Results directory not found: $RESULTS_DIR"
    exit 1
fi

mkdir -p "$OUTPUT_DIR"

echo "Scanning: $RESULTS_DIR"
echo "Output: $OUTPUT_DIR"
echo ""

# 查找所有 DoseWater.csv 和相空间文件
CSV_FILES=$(find "$RESULTS_DIR" -name "DoseWater.csv" 2>/dev/null)
PHSP_FILES=$(find "$RESULTS_DIR" -name "*.phsp" 2>/dev/null)

total_csvs=$(echo "$CSV_FILES" | grep -c . || echo 0)
total_phsp=$(echo "$PHSP_FILES" | grep -c . || echo 0)

echo "Found: $total_csvs CSV files, $total_phsp phase-space files"
echo ""

# 绘制剂量图表
if [ $total_csvs -gt 0 ]; then
    echo "Processing dose files..."
    for csv_file in $CSV_FILES; do
        echo "  $csv_file"
        python scripts/plot_dosewater.py "$csv_file" -o "$OUTPUT_DIR" || true
    done
    echo ""
fi

# 绘制相空间图表
if [ $total_phsp -gt 0 ]; then
    echo "Processing phase-space files..."
    for phsp_file in $PHSP_FILES; do
        echo "  $phsp_file"
        python scripts/plot_phasespace.py "$phsp_file" -o "$OUTPUT_DIR" || true
    done
    echo ""
fi

echo "======================================================================"
echo "Analysis completed. Output in: $OUTPUT_DIR"
echo "======================================================================"
