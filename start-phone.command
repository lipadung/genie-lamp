#!/bin/sh
# 더블클릭하면 휴대폰 연결용 중계 서버가 켜집니다. 창을 닫으면 꺼집니다.
cd "$(dirname "$0")" && exec python3 bridge.py
