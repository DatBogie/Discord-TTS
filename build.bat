@echo off
SET VERSION=2.0
.\.venv\Scripts\activate
pip3 install pyinstaller
pyinstaller main.py -n Discord-TTS --onefile -w --noconfirm --collect-data kokorog2p --collect-data pykokoro --collect-data lexphon --collect-all onnxruntime --collect-all soundfile --collect-all espeakng_loader
copy /Y dist\Discord-TTS.exe .
zip "Discord-TTS-%VERSION%.zip" Discord-TTS-tray.png config.yaml Discord-TTS.exe
del Discord-TTS.exe
