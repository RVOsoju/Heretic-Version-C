"""Scenario sim AC6: target GT di chuyển thật -> ground_to_pixel -> box -> pipeline.
Không chạy YOLO (detect-proxy từ GT), chỉ để đo sai số geolocation + badge flip.
"""
import socket
import time

import cv2
import numpy as np

from heretic.tactical_geolocation import (CameraPose, ground_to_pixel,
                                          offset_latlon)
from heretic.tactical_height_anchor import CLASS_HEIGHT_M, sim_frame_scale
from heretic.tactical_targets import SOLDIER_GPS

EST_PORT = 8889


class SimScene:
    """Target GT: từ 120m hướng Tây -> lính -> 20m, 1.4 m/s."""

    def __init__(self, start_ground=(-120.0, 0.0), speed_mps=1.4, t0=None):
        self.start = start_ground  # (dx_east, dy_north) quanh lính
        self.speed = speed_mps
        self.t0 = time.time() if t0 is None else t0

    def ground_at(self, t):
        """(lat, lon) GT tại thời điểm t (giây từ t0)."""
        dx = self.start[0] + self.speed * (t - self.t0)
        dy = self.start[1]
        return offset_latlon(SOLDIER_GPS["lat"], SOLDIER_GPS["lon"], 90.0, dx) if dx >= 0 else \
            offset_latlon(SOLDIER_GPS["lat"], SOLDIER_GPS["lon"], 270.0, -dx)

    def frame_and_box(self, t, pose, frame_w=1280, frame_h=720):
        """(frame, box, gt_ground). None khi target ngoài vùng phủ."""
        gt = self.ground_at(t)
        uv = ground_to_pixel(pose, gt[0], gt[1], frame_w, frame_h)
        if uv is None:
            return None, None, gt
        u, v = uv
        scale = sim_frame_scale(frame_w, pose.alt_m, pose.fov_deg)
        box_h = CLASS_HEIGHT_M.get("soldier", 1.7) / scale
        box_w = box_h * 0.5
        box = (int(u - box_w / 2), int(v - box_h), int(u + box_w / 2), int(v))
        frame = np.zeros((frame_h, frame_w, 3), dtype=np.uint8) + 60
        cv2.rectangle(frame, (box[0], box[1]), (box[2], box[3]), (200, 200, 200), -1)
        return frame, box, gt


def publish_estimate(latlon, ip="127.0.0.1", port=EST_PORT):
    """Gửi estimate của HUD -> sim (2Hz)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.sendto((f'{{"id":"est-target","lat":{latlon[0]},"lon":{latlon[1]},"t":{time.time()}}}').encode(),
                (ip, port))
    sock.close()
