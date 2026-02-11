#!/usr/bin/env bash
# 直接对比不同seed的phsp文件

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║          直接对比 PHSP 文件 (二进制和文本层面)               ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

RESULTS_DIR="results/cherenkov_dataset"

# 对比3.0 MeV的Cherenkov_PS.phsp文件
echo "【能量 3.0 MeV - Cherenkov_PS.phsp 对比】"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

PHSP_0="$RESULTS_DIR/energy_3_0MeV/seed_0/Cherenkov_PS.phsp"
PHSP_1="$RESULTS_DIR/energy_3_0MeV/seed_1/Cherenkov_PS.phsp"
PHSP_4="$RESULTS_DIR/energy_3_0MeV/seed_4/Cherenkov_PS.phsp"

# 文件大小
echo "1. 文件大小对比："
ls -lh "$PHSP_0" "$PHSP_1" "$PHSP_4" | awk '{print "  " $9 ": " $5}'
echo ""

# 文件行数
echo "2. 文件行数对比："
for f in "$PHSP_0" "$PHSP_1" "$PHSP_4"; do
    lines=$(wc -l < "$f")
    echo "  $(basename $(dirname $f))/Cherenkov_PS.phsp: $lines 行"
done
echo ""

# MD5校验和（二进制对比）
echo "3. 二进制校验和对比 (MD5)："
md5sum "$PHSP_0" | awk '{print "  Seed 0: " $1}'
md5sum "$PHSP_1" | awk '{print "  Seed 1: " $1}'
md5sum "$PHSP_4" | awk '{print "  Seed 4: " $1}'
echo ""

# 字节级对比
echo "4. 字节级对比 (cmp)："
if cmp -s "$PHSP_0" "$PHSP_1"; then
    echo "  ✗ Seed 0 和 Seed 1: 完全相同 (byte-for-byte)"
else
    first_diff=$(cmp -l "$PHSP_0" "$PHSP_1" | head -1)
    echo "  ✓ Seed 0 和 Seed 1: 不同 - 首次差异在: $first_diff"
fi

if cmp -s "$PHSP_0" "$PHSP_4"; then
    echo "  ✗ Seed 0 和 Seed 4: 完全相同 (byte-for-byte)"
else
    first_diff=$(cmp -l "$PHSP_0" "$PHSP_4" | head -1)
    echo "  ✓ Seed 0 和 Seed 4: 不同 - 首次差异在: $first_diff"
fi
echo ""

# 提取数据部分（跳过header）进行对比
echo "5. 数据内容对比（跳过注释头）:"
echo ""
echo "  Seed 0 首3行数据："
grep -v "^#" "$PHSP_0" | head -3 | sed 's/^/    /'

echo ""
echo "  Seed 1 首3行数据："
grep -v "^#" "$PHSP_1" | head -3 | sed 's/^/    /'

echo ""
echo "  Seed 4 首3行数据："
grep -v "^#" "$PHSP_4" | head -3 | sed 's/^/    /'

echo ""

# diff对比（前100行）
echo "6. Diff对比（前100行）："
DATA_DIFF=$(diff <(grep -v "^#" "$PHSP_0" | head -100) <(grep -v "^#" "$PHSP_1" | head -100) | wc -l)
echo "  Seed 0 vs Seed 1 前100行数据行差异: $DATA_DIFF 行"

if [ "$DATA_DIFF" -eq 0 ]; then
    echo "  ✗ 完全相同"
else
    echo "  ✓ 存在差异"
    diff <(grep -v "^#" "$PHSP_0" | head -100) <(grep -v "^#" "$PHSP_1" | head -100) | head -20 | sed 's/^/    /'
fi

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║          其他能量的 DoseWater.csv 对比                        ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# 对比所有能量的DoseWater.csv
for energy in 3.0 5.0 7.0 10.0; do
    energy_str=$(printf "%.1f" "$energy" | tr '.' '_')
    echo "【能量 ${energy} MeV - DoseWater.csv】"
    
    CSV_0="$RESULTS_DIR/energy_${energy_str}MeV/seed_0/DoseWater.csv"
    CSV_1="$RESULTS_DIR/energy_${energy_str}MeV/seed_1/DoseWater.csv"
    
    # 文件大小
    size_0=$(du -b "$CSV_0" | awk '{print $1}')
    size_1=$(du -b "$CSV_1" | awk '{print $1}')
    echo "  Seed 0 文件大小: $size_0 字节"
    echo "  Seed 1 文件大小: $size_1 字节"
    
    # MD5
    md5_0=$(md5sum "$CSV_0" | awk '{print $1}')
    md5_1=$(md5sum "$CSV_1" | awk '{print $1}')
    
    if [ "$md5_0" = "$md5_1" ]; then
        echo "  MD5: ✗ 完全相同"
    else
        echo "  MD5: ✓ 不同"
        echo "    Seed 0: $md5_0"
        echo "    Seed 1: $md5_1"
    fi
    echo ""
done

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                      分析完成                                 ║"
echo "╚════════════════════════════════════════════════════════════════╝"
