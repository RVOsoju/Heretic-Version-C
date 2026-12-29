/*
 * Heretic Version C - Telemetry sender chung cho cac node ESP32
 * Giao dien bat buoc khop tactical_telemetry_feed.py:
 *   UDP JSON 1Hz -> laptop 192.168.137.1:8888
 *   {"id":"uav","lat":21.0333,"lon":105.7333,"t":1727600000.12,"alt":30.0,"hdg":137.0}
 *   Truong optional: alt (m), hdg (deg), pitch (deg). Thieu thi bo di.
 *   GPRMC status != 'A' (khong fix) -> khong gui.
 */
#ifndef HERETIC_TELEMETRY_H
#define HERETIC_TELEMETRY_H

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>

#define LAPTOP_IP   IPAddress(192, 168, 137, 1)
#define TELEMETRY_PORT 8888
#define WIFI_SSID   "heretic"
#define WIFI_PASS   "heretic123"

static WiFiUDP udp;
static unsigned long epoch_offset = 0;  // ~time() - millis()/1000, tinh o setup

static void wifi_begin() {
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    Serial.printf("[WIFI] join %s ... ", WIFI_SSID);
    while (WiFi.status() != WL_CONNECTED) delay(500);
    Serial.printf("OK %s\n", WiFi.localIP().toString().c_str());
    udp.begin(TELEMETRY_PORT);
}

// GPRMC: $GPRMC,hhmmss,A,ddmm.mmmm,N,dddmm.mmmm,E,...   (status 'A' = fix)
static double nmea_to_decimal(const char* s, char hemi) {
    double v = atof(s);                 // vd 2102.000 / 10544.000
    double deg = (int)(v / 100.0);      // DD hoac DDD
    double mn = v - deg * 100.0;        // MM.mmmm
    double out = deg + mn / 60.0;
    return (hemi == 'S' || hemi == 'W') ? -out : out;
}

struct GpsFix { bool ok; double lat, lon, alt; };  // alt = -999 neu chua co GPGGA

static GpsFix parse_gprmc(char* line) {
    GpsFix f = {0, 0, 0, -999};
    if (strncmp(line, "$GPRMC", 6)) return f;
    char* p[12]; int n = 0; char* tok = strtok(line, ",");
    while (tok && n < 12) p[n++] = tok, tok = strtok(NULL, ",");
    if (n < 7 || p[2][0] != 'A') return f;          // status 'A' = fix
    f.lat = nmea_to_decimal(p[3], p[4][0]);
    f.lon = nmea_to_decimal(p[5], p[6][0]);
    f.ok = true;
    return f;
}

static double parse_gpgga_alt(char* line) {
    if (strncmp(line, "$GPGGA", 6)) return -999;
    char* p[15]; int n = 0; char* tok = strtok(line, ",");
    while (tok && n < 15) p[n++] = tok, tok = strtok(NULL, ",");
    if (n < 10 || p[6][0] == '0') return -999;      // quality 0 = khong fix
    return atof(p[9]);                              // chieu cao (m) tren MSL
}

static void send_telemetry(const char* id, double lat, double lon,
                           double alt, double hdg, double pitch) {
    char buf[160];
    double t = (millis() / 1000.0) + epoch_offset;
    if (alt >= 0) {
        if (hdg >= 0) snprintf(buf, sizeof(buf),
            "{\"id\":\"%s\",\"lat\":%.6f,\"lon\":%.6f,\"t\":%.2f,\"alt\":%.1f,\"hdg\":%.1f}",
            id, lat, lon, t, alt, hdg);
        else snprintf(buf, sizeof(buf),
            "{\"id\":\"%s\",\"lat\":%.6f,\"lon\":%.6f,\"t\":%.2f,\"alt\":%.1f}",
            id, lat, lon, t, alt);
    } else if (hdg >= 0) {
        snprintf(buf, sizeof(buf),
            "{\"id\":\"%s\",\"lat\":%.6f,\"lon\":%.6f,\"t\":%.2f,\"hdg\":%.1f}",
            id, lat, lon, t, hdg);
    } else {
        snprintf(buf, sizeof(buf),
            "{\"id\":\"%s\",\"lat\":%.6f,\"lon\":%.6f,\"t\":%.2f}", id, lat, lon, t);
    }
    udp.beginPacket(LAPTOP_IP, TELEMETRY_PORT);
    udp.write(buf, strlen(buf));
    udp.endPacket();
    Serial.printf("[TX] %s lat=%.6f lon=%.6f alt=%.1f hdg=%.1f\n", id, lat, lon, alt, hdg);
}

#endif
