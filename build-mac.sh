#!/bin/sh
VERSION="1.0"
# shellcheck disable=SC1091
. ./.venv/bin/activate
pip3 install pyinstaller
pyinstaller main.py -n Discord-TTS -w --noconfirm --collect-data kokorog2p --collect-data pykokoro --collect-data lexphon --collect-all onnxruntime --collect-all soundfile --collect-all espeakng_loader
cp -rf dist/Discord-TTS.app .
zip -r "dist/Discord-TTS-$VERSION.zip" Discord-TTS-tray.png config.yaml Discord-TTS.app
rm -rf Discord-TTS.app
