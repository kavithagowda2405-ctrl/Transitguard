// TransitGuard GPS test: ESP32 + NEO-6M
// Wiring: GPS VCC->3V3 (or 5V per module), GND->GND,
//         GPS TX -> GPIO16 (ESP32 RX2), GPS RX -> GPIO17 (ESP32 TX2)
// Library: TinyGPSPlus (Mikal Hart), install from Library Manager.
#include <TinyGPSPlus.h>

TinyGPSPlus gps;
HardwareSerial GPSSerial(2);

void setup() {
  Serial.begin(115200);
  GPSSerial.begin(9600, SERIAL_8N1, 16, 17);   // NEO-6M default 9600 baud
  Serial.println("lat,lon,fix,sats,speed_kmh");
}

void loop() {
  while (GPSSerial.available()) gps.encode(GPSSerial.read());

  static uint32_t last = 0;
  if (millis() - last >= 5000) {               // one line every 5 s
    last = millis();
    bool fix = gps.location.isValid() && gps.location.age() < 5000;
    if (fix) {
      Serial.printf("%.6f,%.6f,1,%d,%.1f\n",
                    gps.location.lat(), gps.location.lng(),
                    (int)gps.satellites.value(), gps.speed.kmph());
    } else {
      Serial.println(",,0,0,");                // no fix: empty position
    }
  }
}
