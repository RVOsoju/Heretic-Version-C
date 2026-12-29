/*
 * Heretic Version C - Node DONG DOI (ally): ESP32 WROOM-32 + NEO-6M
 * Gui id "ally-1" 1Hz -> laptop (khong la ban, khong alt).
 * Noi day nhu node UAV (NEO-6M TX -> GPIO16, RX -> GPIO17).
 * Board: ESP32 Dev Module, 115200
 */
#include "heretic_telemetry.h"

#define GPS_RX 16
#define GPS_TX 17

HardwareSerial gps(1);

void setup() {
    Serial.begin(115200);
    gps.begin(9600, SERIAL_8N1, GPS_RX, GPS_TX);
    wifi_begin();
    Serial.println("[ALLY] node san sang");
}

void loop() {
    static char line[128]; static int li = 0;
    while (gps.available()) {
        char c = gps.read();
        if (c == '\n') {
            line[li] = 0; li = 0;
            if (line[0] == '$') {
                char buf[128]; strcpy(buf, line);
                GpsFix f = parse_gprmc(buf);
                if (f.ok) {
                    send_telemetry("ally-1", f.lat, f.lon, -999, -1, -30);
                    delay(1000);
                }
            }
        } else if (li < 127) line[li++] = c;
    }
}
