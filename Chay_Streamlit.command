#!/bin/bash
# Bấm đúp trên máy Mac để mở app. Lần đầu mất vài phút để cài thư viện.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null; then
  echo "Chưa có Python 3. Tải tại https://www.python.org/downloads/ rồi chạy lại."
  read -r -p "Nhấn Enter để đóng."; exit 1
fi
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
python -m pip install -q -r requirements.txt || { read -r -p "Cài thư viện bị lỗi. Nhấn Enter để đóng."; exit 1; }
python -m streamlit run app.py --browser.gatherUsageStats false
