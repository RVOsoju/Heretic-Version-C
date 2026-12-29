/*
 * Heretic Version C - Node LINH (soldier): ESP32 IOT BLK Shield + NEO-6M
 * Gui id "soldier-1" 1Hz -> laptop (cho friend/foe bang WiFi, thay USB TTL).
 * Kiem tra pin GPS tren shield (mac dinh UART1: RX=GPIO16, TX=GPIO17).
 * Board: ESP32 Dev Module, 115200. Neu shield dung UART0 -> doi gps.begin(...)
 *        sang Serial (115200) va NEO-6M bang baud 9600.
 */
#include "heretic_telemetry.h"

#define GPS_RX 16
#define GPS_TX 17

HardwareSerial gps(1);

void setup() {
    Serial.begin(115200);
    gps.begin(9600, SERIAL_8N1, GPS_RX, GPS_TX);
    wifi_begin();
    Serial.println("[SOLDIER] node san sang");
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
                    send_telemetry("soldier-1", f.lat, f.lon, -999, -1, -30);
                    delay(1000);
                }
            }
        } else if (li < 127) line[li++] = c;
    }
}
