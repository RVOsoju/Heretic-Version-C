"""Test node ESP32 (bom §5): UDP JSON 1Hz -> TelemetryFeed.
Muc tieu: khi lap mach ESP32+NEO-6M+la ban, feed phai nhan duoc lat/lon + alt/hdg
ngay khi goi dau tien, va het tin hieu >5s thi fresh() = None.
Chay: test_esp32_udp.py  (khong can phan cuong, sender giua lap bang socket)
"""
import json
import socket
import time

from heretic.tactical_telemetry_feed import TelemetryFeed
from tests.test_harness import Harness

PORT = 8891


def send(feed, pkt):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.sendto(json.dumps(pkt).encode(), ("127.0.0.1", PORT))
    s.close()


def wait_for(pred, timeout=3.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pred():
            return True
        time.sleep(0.05)
    return False


def main():
    suite = Harness("test_esp32_udp")
    feed = TelemetryFeed(port=PORT).start()
    try:
        suite.check("fresh() truoc goi dau = None", feed.fresh("uav") is None)

        send(feed, {"id": "uav", "lat": 21.0333, "lon": 105.7333,
                    "t": 1727600000.12, "alt": 30.0, "hdg": 137.0, "pitch": -30.0})
        suite.check("fresh('uav') sau goi dau != None",
                    wait_for(lambda: feed.fresh("uav") is not None))
        suite.check("fresh('uav') dung lat/lon",
                    feed.fresh("uav") == (21.0333, 105.7333), f"({feed.fresh('uav')})")
        suite.check("extra('uav','alt') == 30.0", feed.extra("uav", "alt") == 30.0)
        suite.check("extra('uav','hdg') == 137.0", feed.extra("uav", "hdg") == 137.0)
        suite.check("extra('uav','pitch') == -30.0", feed.extra("uav", "pitch") == -30.0)

        # Node gui thieu truong optional -> fresh van ok, extra = None
        send(feed, {"id": "ally-1", "lat": 21.0340, "lon": 105.7340, "t": 1727600001.0})
        suite.check("node ally fresh ok (khong alt/hdg)",
                    wait_for(lambda: feed.fresh("ally-1") is not None))
        suite.check("extra('ally-1','alt') == None", feed.extra("ally-1", "alt") is None)

        # GPRMC 'V' (khong fix) -> ESP32 khong gui (spec §5.4); feed giu vi tri cu
        # (ky thuat: test stale bang cho het 5s TTL)
        time.sleep(5.2)
        suite.check("het tin hieu >5s -> fresh('uav') = None", feed.fresh("uav") is None)
    finally:
        feed.stop()
    suite.finish()


if __name__ == "__main__":
    main()
