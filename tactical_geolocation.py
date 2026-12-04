"""
Heretic Version C - Tam giac phan GPS (geolocation) tu anh UAV

Xac dinh vi tri muc tieu tren mat dat (lat, lon) tu: pose UAV (GPS + alt),
gimbal pitch, FOV camera, heading, va pixel box trong khung anh. Model pinhole
don gian, goc tinh tu nadir (huong thang xuong).

Hai chieu cua cung mot mo hinh:
  - pixel_to_ground  (inverse): pixel -> (lat, lon) muc tieu   [geolocation that]
  - ground_to_pixel  (forward): (lat, lon) -> pixel            [sim + FOV badge]
Round-trip exact den ~1e-6 m => badge "trong/ngoai tam nhinh" chi can hoi
ground_to_pixel khac None, khong can da giac/point-in-polygon rieng (DRY).

He toa do: ENU local (met), tai dung EARTH_M_PER_DEG_LAT + cos(lat) cua
tactical_telemetry_feed (sai so <0.3m o do lon 300m — du dung cho ban kinh
canh bao 100m). Compass: 0 = Bac, 90 = Dong (chieu kim dong ho).

Thuat toan thuan (chi math) -> chay duoc khong can phan cuong, khong anh huong
FPS. Moi ham guard tra ve None (khong raise) khi ray sai (ngoai frame, alpha/psi
qua lon, xa qua MAX_RANGE_M) -> HUD fallback ve object-height anchor.
"""
import math
from collections import namedtuple

from tactical_telemetry_feed import EARTH_M_PER_DEG_LAT

# Tham so nominal khi chua do thuc te (UAV moi ve, chua bay test) — override bang CLI.
NOMINAL_ALT_M = 30.0        # cao bay UAV (m)
NOMINAL_FOV_DEG = 60.0      # FOV ngang camera (do)
NOMINAL_PITCH_DEG = -30.0   # gimbal pitch (do; 0 = ngang, am = chui xuong) -> tilt 60
MAX_RANGE_M = 300.0         # bo qua muc tieu xa hon (noise GPS/box lon doc)
MIN_NADIR_DEG = 1.0         # guard: goc tu nadir qua nho (gan tren dau) -> mirror
MAX_NADIR_DEG = 89.0        # guard: goc tu nadir qua lon (gan duong chan) -> d_noi no
MAX_PSI_DEG = 89.0          # guard: muc tieu sau camera (|psi| >= 90) -> mirror ~200%
MIN_HEADING_MOVE_M = 2.0    # heading tu GPS: di >= 2m moi tin
MIN_HEADING_DT_S = 2.0      # heading tu GPS: cach >= 2s moi tin

# Pose UAV + camera tai mot khung hinh: vi tri GPS, cao, gimbal pitch, FOV, heading.
CameraPose = namedtuple("CameraPose",
                        "lat lon alt_m pitch_deg fov_deg heading_deg")


def focal_px(frame_w, fov_deg):
    """Tieu cy f (px) tu FOV ngang: f = (W/2) / tan(fov/2)."""
    return (frame_w / 2.0) / math.tan(math.radians(fov_deg) / 2.0)


def offset_latlon(lat, lon, compass_deg, dist_m):
    """Diem cach (lat, lon) mot khoang dist_m theo compass do (0=Bac, 90=Dong).
    Cung quy uoc + cong thuc voi udp_position_sender.offset (equirectangular)."""
    b = math.radians(compass_deg)
    dlat = dist_m * math.cos(b) / EARTH_M_PER_DEG_LAT
    dlon = dist_m * math.sin(b) / (EARTH_M_PER_DEG_LAT * math.cos(math.radians(lat)))
    return lat + dlat, lon + dlon


def range_bearing(soldier, target):
    """(dist_m, compass_deg) tu linh den muc tieu — equirectangular ENU."""
    slat, slon = soldier
    tlat, tlon = target
    dy = (tlat - slat) * EARTH_M_PER_DEG_LAT                              # Bac (m)
    dx = (tlon - slon) * EARTH_M_PER_DEG_LAT * math.cos(math.radians(slat))  # Dong (m)
    return math.hypot(dx, dy), math.degrees(math.atan2(dx, dy)) % 360.0


def bearing_label(compass_deg):
    """Compass (do) -> nhan 4 phuong, trung khop bin calculate_tactical_telemetry.
    Dong [45,135] | Tay [225,315] | Nam (135,225) | con lai Bac."""
    c = compass_deg % 360.0
    if 45.0 <= c <= 135.0:
        return "Đông"
    if 225.0 <= c <= 315.0:
        return "Tây"
    if 135.0 < c < 225.0:
        return "Nam"
    return "Bắc"


def angle_from_compass(compass_deg):
    """Compass (0=Bac) -> goc minimap (0=Dong, 90=Bac len, ccw) cho draw_minimap."""
    return (90.0 - compass_deg) % 360.0


def _in_frame(u, v, frame_w, frame_h):
    return 0.0 <= u < frame_w and 0.0 <= v < frame_h


def pixel_to_ground(pose, u, v, frame_w, frame_h):
    """Pixel (u, v) trong anh UAV -> (lat, lon) muc tieu tren mat dat, hoac None (guard).
    alpha = goc tu nadir toi ray anh; d_nadir = alt * tan(alpha); azimuth = heading + psi."""
    if not _in_frame(u, v, frame_w, frame_h):
        return None
    f = focal_px(frame_w, pose.fov_deg)
    cx, cy = frame_w / 2.0, frame_h / 2.0
    delta = math.degrees(math.atan((v - cy) / f))       # duoi tam anh = duong
    alpha = (90.0 + pose.pitch_deg) - delta             # tilt - delta, tinh tu nadir
    if not (MIN_NADIR_DEG < alpha < MAX_NADIR_DEG):
        return None
    psi = math.degrees(math.atan((u - cx) / f))         # phai tam anh = duong
    if abs(psi) >= MAX_PSI_DEG:
        return None
    d_nadir = pose.alt_m * math.tan(math.radians(alpha))
    if d_nadir > MAX_RANGE_M:
        return None
    azimuth = (pose.heading_deg + psi) % 360.0
    return offset_latlon(pose.lat, pose.lon, azimuth, d_nadir)


def ground_to_pixel(pose, lat, lon, frame_w, frame_h):
    """(lat, lon) muc tieu -> pixel (u, v) trong anh UAV, hoac None (backward + trong
    frame + trong range). Day la chieu nguoc exact cua pixel_to_ground — dung de chieu
    ground truth vao anh (sim) va kiem tra trong/ngoai tam nhinh (FOV badge)."""
    slat, slon = pose.lat, pose.lon
    dy = (lat - slat) * EARTH_M_PER_DEG_LAT
    dx = (lon - slon) * EARTH_M_PER_DEG_LAT * math.cos(math.radians(slat))
    d_h = math.hypot(dx, dy)
    if d_h > MAX_RANGE_M:
        return None
    compass = math.degrees(math.atan2(dx, dy)) % 360.0
    psi = ((compass - pose.heading_deg + 180.0) % 360.0) - 180.0    # chuan [-180, 180)
    if abs(psi) >= MAX_PSI_DEG:
        return None
    alpha = math.degrees(math.atan2(d_h, pose.alt_m))               # tu nadir toi muc tieu
    beta = (90.0 + pose.pitch_deg) - alpha                          # goc anh so voi tam anh
    f = focal_px(frame_w, pose.fov_deg)
    u = frame_w / 2.0 + f * math.tan(math.radians(psi))
    v = frame_h / 2.0 + f * math.tan(math.radians(beta))
    if not _in_frame(u, v, frame_w, frame_h):
        return None
    return u, v


def telemetry_from_pixel(pose, pixel_uv, soldier, frame_w, frame_h):
    """Diem nap duy nhat cho HUD: pixel -> (distance_m, bearing_label, angle_deg) hoac
    None (guard) -> HUD fallback object-height anchor. Interface gater (distance_m/bearing/
    track_id) khong doi."""
    ground = pixel_to_ground(pose, pixel_uv[0], pixel_uv[1], frame_w, frame_h)
    if ground is None:
        return None
    dist, compass = range_bearing(soldier, ground)
    return round(dist, 1), bearing_label(compass), angle_from_compass(compass)


def point_in_camera_view(pose, target, frame_w, frame_h):
    """Muc tieu co nam trong tam nhinh camera khong (FOV badge): chieu duoc vao frame
    thi True. Don gian hon point-in-polygon (DRY: 1 mo hinh geometry cho ca 3 noi)."""
    return ground_to_pixel(pose, target[0], target[1], frame_w, frame_h) is not None


def uav_heading_deg(prev_pos, prev_t, cur_pos, cur_t):
    """Heading UAV (compass) tinh tu 2 vi tri GPS. Chi tin khi di >= MIN_HEADING_MOVE_M
    va cach >= MIN_HEADING_DT_S (UAV dung yen -> None -> HUD dung --uav-heading)."""
    if cur_t - prev_t < MIN_HEADING_DT_S:
        return None
    dist, compass = range_bearing(prev_pos, cur_pos)
    if dist < MIN_HEADING_MOVE_M:
        return None
    return compass