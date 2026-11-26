#!/usr/bin/env bash
# CompoundKit 一键打包脚本 / one-shot build script
# 产出跨平台单文件 .pyz（Python zipapp，零依赖）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "[1/4] 运行全量测试 ..."
python3 -m unittest discover -s tests

echo "[2/4] 清理旧构建产物 ..."
rm -rf build dist compoundkit.pyz
find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

echo "[3/4] 生成单文件 zipapp ..."
STAGE="$(mktemp -d)"
cp -R compoundkit "$STAGE/compoundkit"
cat > "$STAGE/__main__.py" <<'PY'
from compoundkit.cli import main
raise SystemExit(main())
PY
python3 -m zipapp "$STAGE" \
  --python "/usr/bin/env python3" \
  --output compoundkit.pyz
chmod +x compoundkit.pyz
rm -rf "$STAGE"

echo "[4/4] 校验产物 ..."
./compoundkit.pyz --version
SHA="$(sha256sum compoundkit.pyz | awk '{print $1}')"
echo "compoundkit.pyz  SHA256: ${SHA}"
echo "构建完成 ✅  单文件即可运行： ./compoundkit.pyz --help"
