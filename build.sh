#!/usr/bin/env bash
# build.sh — Bundle minizinc-solver into a single self-contained executable.
#
# Usage:
#   ./build.sh                        # download MiniZinc 2.8.7 and build
#   ./build.sh --minizinc-ver 2.9.0   # use a different MiniZinc version
#   ./build.sh --skip-download        # reuse existing minizinc_bundle/ (faster rebuilds)
#
# Output: bin/minizinc-solver

set -euo pipefail

MINIZINC_VER="2.8.7"
SKIP_DOWNLOAD=0
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --minizinc-ver)  MINIZINC_VER="$2"; shift 2 ;;
        --skip-download) SKIP_DOWNLOAD=1;   shift   ;;
        *) echo "Unknown option: $1" >&2; exit 1     ;;
    esac
done

cd "$SCRIPT_DIR"

# ---------------------------------------------------------------------------
# 1. Download MiniZinc bundle (Linux x86_64)
# ---------------------------------------------------------------------------
BUNDLE_DIR="$SCRIPT_DIR/minizinc_bundle"
ARCHIVE="/tmp/minizinc-${MINIZINC_VER}.tgz"
DOWNLOAD_URL="https://github.com/MiniZinc/MiniZincIDE/releases/download/${MINIZINC_VER}/MiniZincIDE-${MINIZINC_VER}-bundle-linux-x86_64.tgz"

if [[ $SKIP_DOWNLOAD -eq 0 ]]; then
    echo "▶ Downloading MiniZinc ${MINIZINC_VER}..."
    curl -L --progress-bar "$DOWNLOAD_URL" -o "$ARCHIVE"

    echo "▶ Extracting..."
    rm -rf "$BUNDLE_DIR"
    mkdir -p "$BUNDLE_DIR"
    tar -xzf "$ARCHIVE" -C "$BUNDLE_DIR" --strip-components=1
    echo "✓ Bundle ready at $BUNDLE_DIR"
else
    [[ -d "$BUNDLE_DIR/bin" ]] || { echo "✗ minizinc_bundle/ not found. Remove --skip-download."; exit 1; }
    echo "▶ Reusing existing $BUNDLE_DIR"
fi

# Quick sanity check
"$BUNDLE_DIR/bin/minizinc" --version 2>/dev/null | head -1 || { echo "✗ MiniZinc binary failed"; exit 1; }

# ---------------------------------------------------------------------------
# 2. Set up Python venv and install dependencies
# ---------------------------------------------------------------------------
echo "▶ Installing Python dependencies..."
python3 -m venv .build_venv
# shellcheck source=/dev/null
source .build_venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet minizinc pyinstaller
echo "✓ Dependencies ready"

# ---------------------------------------------------------------------------
# 3. Build with PyInstaller
# ---------------------------------------------------------------------------
echo "▶ Building binary with PyInstaller..."
pyinstaller solver.spec --noconfirm 2>&1 | grep -E '(INFO|WARN|ERROR|Building)' | tail -10

[[ -f "dist/minizinc-solver" ]] || { echo "✗ Build failed: dist/minizinc-solver not found"; exit 1; }

# ---------------------------------------------------------------------------
# 4. Install to bin/
# ---------------------------------------------------------------------------
mkdir -p bin
cp dist/minizinc-solver bin/minizinc-solver
chmod +x bin/minizinc-solver
echo "✓ Installed: bin/minizinc-solver ($(du -sh bin/minizinc-solver | cut -f1))"

# ---------------------------------------------------------------------------
# 5. Smoke test
# ---------------------------------------------------------------------------
echo "▶ Smoke test..."
TMPFILE=$(mktemp /tmp/mzn_test_XXXXXX.mzn)
cat > "$TMPFILE" <<'EOF'
var 1..5: x;
constraint x > 2;
solve satisfy;
output ["x = ", show(x), "\n"];
EOF

if bin/minizinc-solver "$TMPFILE" --solver gecode 2>/dev/null | grep -q "x = "; then
    echo "✓ Smoke test passed"
else
    echo "✗ Smoke test failed"
    bin/minizinc-solver "$TMPFILE" --solver gecode
    exit 1
fi
rm -f "$TMPFILE"

deactivate

echo ""
echo "  Binary: $SCRIPT_DIR/bin/minizinc-solver"
echo "  Install plugin: open Claude Code → Settings → Plugins → Add local → select this directory"
