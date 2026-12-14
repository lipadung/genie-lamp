# Genie Lamp

늦은 밤 고민을 적고, 호흡하고, 기록을 남기는 인터랙티브 프로토타입입니다.

- 이번 달의 날짜마다 별이 하나씩 떠 있는 하늘 (three.js)
- 별을 누르면 고민 입력 → 호흡 → 노트
- 기록이 있는 날의 별은 밝게 빛남 (기록은 브라우저에 저장)
- 아두이노 온습도 센서와 LED 연동: 내쉬는 숨이 닿으면 조명이 꺼짐

## 소개 사이트

`intro/index.html`: Main, QR, Design System, Changes 화면을 오가는 반응형 소개 페이지입니다.

## 실행

`prototype/index.html`을 브라우저에서 엽니다. 라이브러리와 글꼴을 불러오므로 인터넷이 필요합니다.
센서 연결은 데스크톱 Chrome 또는 Edge에서만 됩니다.

## 휴대폰에서 쓰기 (노트북 중계)

휴대폰 ──Wi-Fi── 노트북 ──USB── 아두이노

1. 아두이노를 노트북에 연결하고, Arduino 시리얼 모니터와 센서를 연결한 Chrome 탭을 닫습니다.
2. `start-phone.command`를 더블클릭하거나 `python3 bridge.py`를 실행합니다. (macOS용)
3. 휴대폰을 노트북과 같은 Wi-Fi에 연결하고, 화면에 표시된 주소(`http://…:8000`)를 엽니다.

같은 네트워크의 다른 사람도 주소를 알면 접속할 수 있습니다.

## 하드웨어

아두이노에 `prototype/arduino/genie_sensor/genie_sensor.ino`를 업로드합니다.
라이브러리: Adafruit DHT sensor library, Adafruit Unified Sensor

| 부품 | 연결 |
|---|---|
| DHT22 | VCC→5V, GND→GND, OUT→D7 |
| LED | (+)→D9, (−)→220~330Ω 저항→GND |

## 수정

`prototype/index.html`은 빌드 결과물입니다. `src/template.html`을 고친 뒤 빌드합니다.

```sh
pip install pillow
python3 src/build.py
```
