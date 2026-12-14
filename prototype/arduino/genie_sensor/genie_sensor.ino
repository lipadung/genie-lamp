// Genie Lamp — 온습도 센서값을 화면에 보내고, 화면의 호흡에 맞춰 LED를 밝힙니다.
// 라이브러리: Adafruit "DHT sensor library" (+ Adafruit Unified Sensor)
//
// 배선
//   센서: VCC→5V, GND→GND, OUT→D7  (모듈이 아닌 맨 부품이면 OUT-VCC 사이에 10kΩ)
//   LED : 긴 다리(+)→D9, 짧은 다리(−)→220~330Ω 저항→GND
//         D9가 HIGH일수록 밝습니다. 켜짐/꺼짐이 반대로 나오면 ACTIVE_LOW를 true로 바꾸세요.
//
// 시리얼(9600)
//   보냄: "온도,습도"            예) 23.4,45.2
//   받음: "I4000"(들숨 4초) "H"(참기) "O6000"(날숨 6초) "X"(끄기)
#include <DHT.h>

#define SENSOR 7
#define LED    9
#define ACTIVE_LOW false   // LED를 5V와 D9 사이에 연결했으면 true
#define TYPE   DHT22   // 파란색 DHT11을 쓰면 DHT11로 바꾸세요.

DHT dht(SENSOR, TYPE);

const unsigned long INTERVAL = TYPE == DHT22 ? 2000 : 1000;   // 센서의 최소 측정 간격
unsigned long lastRead = 0;

float level = 0, from = 0, to = 0;    // LED 밝기 0(꺼짐) ~ 1(최대)
unsigned long fadeStart = 0, fadeTime = 0;

void fadeTo(float target, unsigned long ms) {
  from = level;
  to = target;
  fadeStart = millis();
  fadeTime = ms;
}

void readCommand() {
  static char line[12];
  static byte n = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n') {
      if (n < sizeof(line) - 1) line[n++] = c;
      continue;
    }
    line[n] = '\0';
    n = 0;
    unsigned long ms = atol(line + 1);
    if (line[0] == 'I') fadeTo(1, ms);
    else if (line[0] == 'O') fadeTo(0, ms);
    else if (line[0] == 'H') fadeTo(1, 200);
    else if (line[0] == 'X') fadeTo(0, 500);
  }
}

void updateLed() {
  unsigned long passed = millis() - fadeStart;
  level = passed >= fadeTime ? to : from + (to - from) * passed / fadeTime;
  int duty = (int)(level * level * 255);                // 제곱: 눈에 고르게 변하도록
  analogWrite(LED, ACTIVE_LOW ? 255 - duty : duty);
}

void setup() {
  pinMode(LED, OUTPUT);
  digitalWrite(LED, ACTIVE_LOW ? HIGH : LOW);   // 시작은 꺼진 상태
  Serial.begin(9600);
  dht.begin();
}

void loop() {
  readCommand();
  updateLed();

  if (millis() - lastRead < INTERVAL) return;
  lastRead = millis();
  float t = dht.readTemperature();
  float h = dht.readHumidity();
  if (isnan(t) || isnan(h)) return;
  Serial.print(t, 1);
  Serial.print(',');
  Serial.println(h, 1);
}
