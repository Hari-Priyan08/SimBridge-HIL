// NodeMCU 1.0 (ESP-12E). Momentary switches from each pin to GND.
const uint8_t pins[] = {D1, D2, D5, D6};
uint16_t sequenceNumber;
uint32_t changed, sent;
uint8_t previous, stable;

const char *action(uint8_t mask) {
  switch (mask) {
    case 1: return "FORWARD";
    case 2: return "BACKWARD";
    case 4: return "LEFT";
    case 8: return "RIGHT";
    case 3: return "TAKEOFF";
    case 12: return "LAND";
    default: return "HOVER";
  }
}

void setup() {
  Serial.begin(115200);
  for (auto pin : pins) pinMode(pin, INPUT_PULLUP);
}

void loop() {
  uint8_t mask = 0;
  for (int i = 0; i < 4; ++i)
    if (digitalRead(pins[i]) == LOW) mask |= 1 << i;
  uint32_t now = millis();
  if (mask != previous) {
    changed = now;
    previous = mask;
  }
  if (now - changed >= 30) stable = mask;
  if (now - sent >= 50) {
    sent = now;
    char body[48];
    snprintf(body, sizeof(body), "CMD,%u,%s", (unsigned)sequenceNumber++, action(stable));
    uint8_t check = 0;
    for (char *p = body; *p; ++p) check ^= *p;
    Serial.printf("$%s*%02X\n", body, (unsigned)check);
  }
  // Drain feedback so an attached display can be added without changing the link.
  while (Serial.available()) Serial.read();
  delay(1);
}
