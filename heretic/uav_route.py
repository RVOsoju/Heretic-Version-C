"""Hình học route/follow dùng chung bởi sim (actor) và HUD (guidance phi công).
Pure math, không I/O — variant A (MAVLink) sau này chỉ gọi các hàm này.
"""
import math

from heretic.tactical_geolocation import offset_latlon, range_bearing

PATROL_RADIUS_M = 60.0
PATROL_POINTS = 5
PATROL_SPEED_MPS = 5.0
FOLLOW_STANDOFF_M = 30.0


def patrol_route(center_latlon, radius_m=PATROL_RADIUS_M, n=PATROL_POINTS, start_deg=0.0):
    """n waypoint đều trên vòng bán kính radius quanh tâm, theo compass."""
    return [offset_latlon(center_latlon[0], center_latlon[1],
                          start_deg + 360.0 * i / n, radius_m) for i in range(n)]


def leg_guidance(uav_latlon, waypoint):
    """(bearing_compass_deg, dist_m) từ UAV tới waypoint."""
    return range_bearing(uav_latlon, waypoint)


def follow_waypoint(uav_latlon, target_latlon, standoff_m=FOLLOW_STANDOFF_M):
    """Điểm cách target đúng standoff_m về phía UAV (không đè lên target)."""
    bearing, _ = range_bearing(target_latlon, uav_latlon)  # hướng target -> UAV
    return offset_latlon(target_latlon[0], target_latlon[1], bearing, standoff_m)


def follow_ready(track_frames, conf, min_frames=10, min_conf=0.5):
    """Follow chỉ khi target ổn định: đủ khung + đủ confidence."""
    return track_frames >= min_frames and conf >= min_conf


def advance(latlon, waypoint, speed_mps, dt):
    """Di đều về waypoint; arrived khi dist < speed*dt + 1m."""
    bearing, dist = range_bearing(latlon, waypoint)
    step = min(dist, speed_mps * dt)
    nxt = offset_latlon(latlon[0], latlon[1], bearing, step)
    return nxt, dist <= speed_mps * dt + 1.0
