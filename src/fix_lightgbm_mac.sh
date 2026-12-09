#!/bin/sh
# macOS only: let LightGBM use the OpenMP library bundled with scikit-learn (no Homebrew needed).
# Changes files inside .venv only. Alternative: brew install libomp
set -e
SP=$(cd "$(dirname "$0")/.." && pwd)/.venv/lib/python3.11/site-packages
LIB="$SP/lightgbm/lib/lib_lightgbm.dylib"
test -f "$SP/sklearn/.dylibs/libomp.dylib"
otool -l "$LIB" | grep -q 'sklearn/.dylibs' || install_name_tool -add_rpath "@loader_path/../../sklearn/.dylibs" "$LIB"
codesign --force -s - "$LIB"
