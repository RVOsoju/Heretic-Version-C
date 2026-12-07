"""
Heretic Version C - Radar blip tren minimap: EMA muot vi tri + afterglow

Mot store duy nhat cho ca dich lan dong doi. Renderer chi ve theo state ma
`items()` tra ve, khong tu giu trang thai giua cac khung -> test goi truc tiep
duoc ma khong can frame OpenCV.

Tai sao EMA theo THOI GIAN chu khong theo so khung: a = 1 - exp(-dt/TAU) giu
hang so doc lap voi FPS. EMA theo so khung (a = 0.35 moi khung) se mem/khong
tuy may — cung mot duong bay, 15 FPS o laptop va 35 FPS o server cho hai blip
bi tre khac nhau ma khong may nao trong hai may do bi loi.

Tai sao blip con hien lai sau khi mat tin hieu (afterglow): target mat khoi
frame YOLO mot nhip (ao, bi che, box truong) khong phai mat that. Ve het ngay
lap tuc = nhay nhac lien tuc; con ve den het 2.5s roi tat dan = nguoi lau
phan biet duoc "vo hinh tam thoi" voi "that su rut lui".

Vi tri blip luon la Cartesian (dx Dong, dy Bac) quanh linh. Dich den tu polar
(distance_m, angle_deg) — day la phep dao nguoc CHINH XAC cua ENU (500 diem 0.5-300m,
sai so max 5.68e-14m) nen khong can them toa do lat/lon that vao tactical.
"""

import math

EMA_TAU_S = 0.4        # hang so thoi gian lam muot vi tri blip
STALE_LIVE_S = 0.5     # <= nay tinh tu lan cuoi thay: live (cham dan + vien)
AFTERGLOW_S = 2.5      # hon nay: fading (chi vien mau dim); qua -> xoa khoi store

STATE_LIVE = "live"
STATE_FADING = "fading"

# Phuong vi (chu) -> goc (do) khi muc tieu khong co angle_deg (duong cu con thieu
# no). 0=Dong (phai), 90=Bac (len man hinh), 180=Tay (trai), 270=Nam (xuoi duoi).
BEARING_ANGLE = {"Đông": 0, "Bắc": 90, "Tây": 180, "Nam": 270}


class BlipStore:
    """key -> [dx, dy, ts, side]. key la track_id (dich) hoac node id (dong doi).

    Key phai bounded: track_id tang vo han theo so muc tieu xuat hien, con node id
    thi co han. `prune()` goi moi khung de key roi bo khong tich dem thanh RAM."""

    def __init__(self):
        self._blips = {}

    def update(self, key, dx, dy, ts, side):
        """Gom vi tri moi. Lan dau = SNAP, khong EMA tu (0,0): blip phai xuat hien
        dung cho nao, khong truot tu tam map vao — mau do lai thuoc ve vi tri that.
        `dt <= 0` (hai frame cung timestamp) thi giu nguyen vi tri, tuong duong a=0."""
        cur = self._blips.get(key)
        if cur is None:
            self._blips[key] = [dx, dy, ts, side]
            return
        dt = ts - cur[2]
        if dt > 0.0:
            a = 1.0 - math.exp(-dt / EMA_TAU_S)
            cur[0] += (dx - cur[0]) * a
            cur[1] += (dy - cur[1]) * a
        cur[2] = ts
        cur[3] = side

    def items(self, now):
        """[(dx, dy, side, state)] chi cho don vi con trong afterglow.

        Fading dung vi tri CUOI, khong EMA tiep: neu blip ma van chay theo du lieu
        cu no se nhin giong anh guong, khong con phan biet duoc target nao da mat."""
        out = []
        for dx, dy, ts, side in self._blips.values():
            age = now - ts
            if age <= AFTERGLOW_S:
                out.append((dx, dy, side,
                            STATE_LIVE if age <= STALE_LIVE_S else STATE_FADING))
        return out

    def prune(self, now):
        """Xoa key qua afterglow. Tra so key da xoa (chi de test/log, HUD bo qua)."""
        dead = [k for k, blip in self._blips.items() if now - blip[2] > AFTERGLOW_S]
        for k in dead:
            del self._blips[k]
        return len(dead)

    def __len__(self):
        return len(self._blips)


def polar_to_enu(distance_m, angle_deg):
    """(khoang cach m, goc minimap) -> (dx Dong, dy Bac). Goc 0=Dong, 90=Bac, ccw.

    Day la phep dao nguoc cua range_bearing + angle_from_compass, khong xap xi:
    dx = d*cos(a) = d*sin(compass), dy = d*sin(a) = d*cos(compass)."""
    a = math.radians(angle_deg)
    return distance_m * math.cos(a), distance_m * math.sin(a)


def _angle_of(t):
    """Goc minimap cua mot muc tieu, fallback theo nhan phuong vi khi thieu angle_deg."""
    return t.get("angle_deg", BEARING_ANGLE.get(t.get("bearing"), 90))


def enemy_blips(tactical, dangerous_targets, ts):
    """[(key, dx, dy, ts, "enemy")] cho cac muc tieu bi coi la dac.

    Chi class nam trong `dangerous_targets` va side dich — `person` la dan thuong
    nen khong len radar. Loc o day chu khong o renderer de goi ham nay truyen set
    vao: module nay khong import tactical_slm, neu khong se keo theo `requests`
    vao duong render cua mot module chi lam so hoc.

    Khong co track_id (che do sim, hoac detector khong gan id) -> key "det:<class>"
    bounded toi da so class, khong sinh key moi khung lam store phinh.

    Khong co ban "friendly_blips" tuong ung: dong doi den tu feed GPS, va
    `tactical_targets.minimap_units_from_feed` da loc node "uav" + tra Cartesian
    (dx Dong, dy Bac) san trong `(uav_frac, gps_units)`. viet them mot ham doc feed
    lan nua = hai noi loc "uav" lech nhau mot ngay."""
    out = []
    for t in tactical:
        if t.get("side", "enemy") != "enemy" or t.get("target") not in dangerous_targets:
            continue
        tid = t.get("track_id")
        key = f"trk:{tid}" if tid is not None else f"det:{t.get('target')}"
        dx, dy = polar_to_enu(t.get("distance_m", 0.0), _angle_of(t))
        out.append((key, dx, dy, ts, "enemy"))
    return out


def blips_from_legacy(tactical_data, gps_units):
    """Adapter cho duong goi cu: [(dx, dy, side, "live")] khong qua store.

    Duong nay chi song de test cu (goi `render_hud` khong truyen `blips`) khong
    doi. No nhan state "live" cho TAT ca, khong EMA, khong afterglow — giong
    het hanh vi render truoc khi co blip store."""
    out = []
    for t in tactical_data:
        dx, dy = polar_to_enu(t.get("distance_m", 0.0), _angle_of(t))
        out.append((dx, dy, t.get("side", "enemy"), STATE_LIVE))
    out += [(dx, dy, side, STATE_LIVE) for dx, dy, side in gps_units]
    return out


def frame_blips(store, tactical, dangerous_targets, gps_units, now):
    """Cap nhat store tu cac detection dich, tra list blip cho renderer khung nay.

    Chi dich di qua store; dong doi GPS di thang (state "live", khong EMA, khong
    afterglow). Ly do: feed cap nhat 1Hz nen EMA tau 0.4s gan nhu khong mem ra
    (a = 1 - exp(-1/0.4) = 0.92 moi goi GPS), con viec mat tin hieu da duoc
    `relative_positions` loc san bang STALE_AFTER_S (5s) — them afterglow 2.5s
    chi la tre them 2.5s ma khong giu them thong tin. Store chi that su can cho
    dich: YOLO nhay toa do tung khung va mat box mot nhip, dung la cai can EMA
    + afterglow."""
    for key, dx, dy, ts, side in enemy_blips(tactical, dangerous_targets, now):
        store.update(key, dx, dy, ts, side)
    store.prune(now)
    return store.items(now) + [(dx, dy, side, STATE_LIVE) for dx, dy, side in gps_units]