/*
 * Heretic Version C - Node UAV (T2): ESP32 WROOM-32 + NEO-6M + QMC5883L
 * Gui id "uav" 1Hz -> laptop. alt = GPS (GPGGA), hdg = la ban I2C.
 *
 * Noi day (xem docs/hardware-bom.md §3):
 *   NEO-6M TX -> ESP32 GPIO16 (RX2)   NEO-6M RX -> ESP32 GPIO17 (TX2)
 *   QMC5883L SDA -> GPIO21, SCL -> GPIO22, VCC -> 3V3
 *   Pin: LiPo 1S + TP4056 + MT3608 5V -> ESP32 VIN, NEO-6M VCC
 * Board: ESP32 Dev Module, 115200, Upload Speed 921600
 */
#include <Wire.h>
#include "heretic_telemetry.h"

#define GPS_RX 16
#define GPS_TX 17
#define COMPASS_ADDR 0x0D

HardwareSerial gps(1);  // UART1

void compass_init() {
    Wire.begin(21, 22);
    Wire.beginTransmission(COMPASS_ADDR);
    Wire.write(0x09); Wire.write(0x10);   // CTRL1: 8-bit, 200Hz, cont. mode
    Wire.endTransmission();
    Wire.beginTransmission(COMPASS_ADDR);
    Wire.write(0x0A); Wire.write(0x01);   // CTRL2: normal, 1090LSB/Ga
    Wire.endTransmission();
    delay(100);
}

double compass_heading() {
    Wire.beginTransmission(COMPASS_ADDR);
    Wire.write(0x00);                     // Data Output
    Wire.endTransmission();
    Wire.requestFrom(COMPASS_ADDR, 6);
    if (Wire.available() < 6) return -1;
    int16_t x = Wire.read() | (Wire.read() << 8);
    int16_t y = Wire.read() | (Wire.read() << 8);
    int16_t z = Wire.read() | (Wire.read() << 8);
    double h = atan2((double)y, (double)x) * 180.0 / PI;
    return (h < 0) ? h + 360.0 : h;       // 0=Bac, 90=Dong (sau calibrate)
}

void setup() {
    Serial.begin(115200);
    gps.begin(9600, SERIAL_8N1, GPS_RX, GPS_TX);
    wifi_begin();
    compass_init();
    Serial.println("[UAV] node san sang");
}

void loop() {
    static char line[128]; static int li = 0;
    static double last_alt = -999;
    while (gps.available()) {
        char c = gps.read();
        if (c == '\n') {
            line[li] = 0; li = 0;
            if (line[0] == '$') {
                char buf[128]; strcpy(buf, line);
                double a = parse_gpgga_alt(buf);
                if (a > -999) last_alt = a;
                strcpy(buf, line);
                GpsFix f = parse_gprmc(buf);
                if (f.ok) {
                    double hdg = compass_heading();
                    send_telemetry("uav", f.lat, f.lon, last_alt, hdg, -30.0);
                    delay(1000);  // 1Hz (GPRMC moi sau 1s)
                }
            }
        } else if (li < 127) line[li++] = c;
    }
}
