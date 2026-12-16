#!/bin/sh
# 더블클릭하면 인터넷 어디서나 접속할 수 있는 주소와 QR을 만듭니다. 창을 닫으면 꺼집니다.
cd "$(dirname "$0")" && exec python3 start_online.py
