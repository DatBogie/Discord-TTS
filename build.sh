#!/bin/sh
VERSION="2.1"
# shellcheck disable=SC1091
. ./.venv/bin/activate
pip3 install pyinstaller
pyinstaller main.py -n Discord-TTS --onefile --noconfirm --collect-data kokorog2p --collect-data pykokoro --collect-data lexphon --collect-all onnxruntime --collect-all soundfile --collect-all espeakng_loader
cp dist/Discord-TTS .
zip "dist/Discord-TTS-$VERSION.zip" Discord-TTS-tray.png config.yaml Discord-TTS
rm Discord-TTS