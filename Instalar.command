#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3 -c 'import sys; assert sys.version_info >= (3,10)' || { echo "Instale Python 3.12 do python.org"; exit 1; }
python3 -m venv .venv
.venv/bin/python -m pip install thinqconnect==1.0.15 certifi pyinstaller pywebview==6.2.1 pyobjc-framework-Cocoa
.venv/bin/pyinstaller --windowed --add-data "ui:ui" --name Brisa --collect-all thinqconnect --collect-data certifi --copy-metadata thinqconnect --noconfirm brisa.py
if [ -f sparkle.pub ]; then
  mkdir -p build/sparkle
  curl -fsSL --retry 3 https://github.com/sparkle-project/Sparkle/releases/download/2.11.0/Sparkle-2.11.0.tar.xz -o build/sparkle.tar.xz
  echo "34940e60a4f8a0b1c3bcbb8a6ecc15a0708b55d0b667e9a3bfc732df354bb89e  build/sparkle.tar.xz" | shasum -a 256 -c -
  tar -xf build/sparkle.tar.xz -C build/sparkle
  ditto build/sparkle/Sparkle.framework dist/Brisa.app/Contents/Frameworks/Sparkle.framework
  cp build/sparkle/LICENSE dist/Brisa.app/Contents/Resources/Sparkle-LICENSE
  .venv/bin/python release.py configure
  codesign --force --sign - dist/Brisa.app
  codesign --verify --deep dist/Brisa.app
elif [ -n "${CI:-}" ]; then
  echo "Falta sparkle.pub"; exit 1
fi
if [ -z "${CI:-}" ]; then open dist; fi
