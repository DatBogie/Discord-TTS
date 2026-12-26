@echo off
python -m venv .venv
call .\.venv\Scripts\activate
pip3 install -r requirements.txt
