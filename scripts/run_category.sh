#!/bin/bash
# 批量跑一个类别: ./run_category.sh <category>
CAT="$1"
SRC="/opt/bilibili-api-collect/docs/$CAT"
OUT="/opt/bilibili-api-collect-api-registry/$CAT"
mkdir -p "$OUT"
total=0
for md in "$SRC"/*.md; do
  sub=$(basename "$md" .md)
  n=$(python3 /opt/bilibili-api-collect-api-registry/scripts/extract.py "$md" "$CAT" "$sub" "$OUT/$sub.json" | cut -d' ' -f1)
  total=$((total + n))
  echo "$sub: $n"
done
echo "== $CAT total: $total =="
