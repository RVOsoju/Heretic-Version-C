"""Test node LÍNH (bom §4): NEO-6M -> USB TTL -> read_soldier_gps().
Mock pyserial: khong can phan cuong. Chay: test_soldier_gps_serial.py
"""
import sys
import types

from tests.test_harness import Harness

import heretic.tactical_telemetry_feed as feed_mod


class FakeSerial:
    """Doc cac dong GPRMC do san truoc, roi tra ve rong."""
    def __init__(self, lines):
        self._lines = list(lines)
        self.closed = False

    def readline(self):
        if self._lines:
            return self._lines.pop(0).encode() + b"\r\n"
        return b""

    def close(self):
        self.closed = True


def install_fake_serial(lines):
    fake = FakeSerial(lines)
    mod = types.ModuleType("serial")
    mod.Serial = lambda port, baud, timeout=None: fake
    sys.modules["serial"] = mod
    return fake


# GPRMC fix: lat 21.0333 N (21 deg 02.0' -> 21.0333), lon 105.7333 E
GPRMC_FIX = "$GPRMC,123519,A,2102.000,N,10544.000,E,022.4,084.4,191220,,,A*6A"
# GPRMC khong fix: status V
GPRMC_VOID = "$GPRMC,123519,V,2102.000,N,10544.000,E,022.4,084.4,191220,,,A*6A"


def main():
    suite = Harness("test_soldier_gps_serial")

    install_fake_serial([GPRMC_FIX])
    pos = feed_mod.read_soldier_gps("/dev/ttyUSB0")
    suite.check("GPRMC fix -> tra (lat, lon)",
                pos is not None and abs(pos[0] - 21.0333) < 0.001
                and abs(pos[1] - 105.7333) < 0.001, f"({pos})")

    install_fake_serial([GPRMC_VOID])
    suite.check("GPRMC status V -> None", feed_mod.read_soldier_gps("/dev/ttyUSB0") is None)

    install_fake_serial([])
    suite.check("khong co du lieu -> None", feed_mod.read_soldier_gps("/dev/ttyUSB0") is None)

    suite.finish()


if __name__ == "__main__":
    main()
