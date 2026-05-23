# -*- mode: python ; coding: utf-8 -*-
#
# PyInstaller spec for minizinc-solver
#
# Run via: ./build.sh  (preferred)
# Or manually: pyinstaller solver.spec
#
# Requires minizinc_bundle/ to exist (produced by build.sh step 1).
# The bundle is extracted from the official MiniZinc Linux release and
# includes the minizinc binary, Gecode, Chuffed, and the stdlib.

from pathlib import Path

HERE = Path(SPECPATH)
BUNDLE = HERE / "minizinc_bundle"

if not BUNDLE.is_dir():
    raise SystemExit("minizinc_bundle/ not found — run ./build.sh first")

a = Analysis(
    [str(HERE / "src" / "solver.py")],
    pathex=[],
    binaries=[],
    datas=[
        # Bundle the entire MiniZinc installation (binary + solvers + stdlib)
        (str(BUNDLE), "minizinc_bundle"),
    ],
    hiddenimports=["minizinc"],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="minizinc-solver",
    debug=False,
    strip=False,
    upx=False,   # UPX can corrupt native ELF binaries in the bundle
    console=True,
    onefile=True,
)
