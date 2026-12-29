"""Procedural & CG visual effects + seasonal color grading.
Every effect is a pure function of absolute time `t`, so shots render in any order without seams."""
import math
from functools import lru_cache

import cv2
import numpy as np

from . import vfx_classic


def _blend(img, mask_small, color):
    """Alpha blend a flat color through a (possibly half-res) uint8 mask (integer SIMD)."""
    h, w = img.shape[:2]
    if mask_small.shape != (h, w):
        mask_small = cv2.resize(mask_small, (w, h), interpolation=cv2.INTER_LINEAR)
    a = cv2.merge((mask_small, mask_small, mask_small))
    col = np.empty_like(img)
    col[:] = color
    return cv2.add(cv2.multiply(img, 255 - a, scale=1 / 255), cv2.multiply(col, a, scale=1 / 255))


def _screen_add(img, layer_small, gain=1.0):
    """Additive / soft-bloom CG light composite from half/quarter-res RGB float or uint8 buffer."""
    h, w = img.shape[:2]
    if layer_small.shape[:2] != (h, w):
        layer_small = cv2.resize(layer_small, (w, h), interpolation=cv2.INTER_LINEAR)
    if gain != 1.0:
        layer_small = cv2.convertScaleAbs(layer_small, alpha=gain)
    return cv2.add(img, layer_small)


@lru_cache(maxsize=32)
def _particles(seed, n):
    return np.random.default_rng(seed).random((n, 4))


@lru_cache(maxsize=8)
def _radial(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.sqrt((x / w - 0.5) ** 2 + (y / h - 0.5) ** 2) * 1.414


def _dots(img, t, seed, n, vx, vy, rad, color, alpha, sway=0.0, twinkle=False, blur=0):
    h, w = img.shape[0] // 2, img.shape[1] // 2
    m = np.zeros((h, w), np.uint8)
    for px, py, pz, ph in _particles(seed, max(1, n)):
        depth = 0.5 + pz
        x = (px * w + vx * depth * t * w + sway * np.sin(t * 1.3 + ph * 6.28) * w) % w
        y = (py * h + vy * depth * t * h) % h
        a = alpha * (0.55 + 0.45 * np.sin(t * 3 + ph * 6.28) if twinkle else 1.0)
        cv2.circle(m, (int(x), int(y)), max(1, int(rad * depth * h / 540)), int(255 * a), -1, cv2.LINE_AA)
    if blur:
        m = cv2.GaussianBlur(m, (0, 0), blur)
    return _blend(img, m, color)


def rain(img, t, amount=1.0):
    h, w = img.shape[0] // 2, img.shape[1] // 2
    m = np.zeros((h, w), np.uint8)
    for px, py, pz, _ in _particles(11, int(170 * amount)):
        spd, ln = 1.0 + pz, (0.025 + 0.04 * pz) * h
        x = (px * w - 0.22 * spd * t * h) % w
        y = (py * h + spd * t * h) % h
        cv2.line(m, (int(x), int(y)), (int(x - ln * 0.22), int(y + ln)), int(60 + 90 * pz), 1, cv2.LINE_AA)
    # Ground raindrop splash ripples along bottom floor
    for k in range(int(18 * amount)):
        q = (t * (1.8 + (k % 5) * 0.3) + k * 0.37) % 1.0
        if q < 0.55:
            rq = q / 0.55
            rx = int(((k * 0.618) % 1.0) * w)
            ry = int(h * (0.78 + 0.16 * ((k * 0.29) % 1.0)))
            cv2.ellipse(m, (rx, ry), (max(2, int(12 * rq)), max(1, int(3 * rq))), 0, 0, 360, int(140 * (1 - rq)), 1, cv2.LINE_AA)
    return _blend(img, m, (205, 222, 244))


def fog(img, t, amount=1.0):
    h, w = img.shape[0] // 4, img.shape[1] // 4
    m = np.zeros((h, w), np.uint8)
    for px, py, pz, ph in _particles(23, 16):
        x = (px * w * 1.6 + (0.02 + 0.03 * pz) * w * t) % (w * 1.6) - 0.3 * w
        y = h * (0.6 + 0.4 * py) + 0.02 * h * np.sin(t + ph * 6.28)
        cv2.ellipse(m, (int(x), int(y)), (int(w * (0.12 + 0.12 * pz)), int(h * 0.09)), 0, 0, 360, int(85 * amount), -1)
    return _blend(img, cv2.GaussianBlur(m, (0, 0), max(2, w / 40)), (205, 214, 228))


def lightning(img, t, amount=1.0):
    p = t % 4.7
    f = max((1 - abs(p - at) / 0.09 for at in (1.6, 1.85)), default=0)
    if f <= 0:
        return img
    out = cv2.addWeighted(img, 1.0, np.full_like(img, (215, 226, 255)), 0.55 * f * amount, 0)
    # Draw crisp forked CG lightning bolt in sky during peak flash
    if f > 0.35:
        h, w = out.shape[:2]
        bx = int(w * (0.68 if p < 1.72 else 0.32))
        pts = [(bx, 0), (bx - 28, int(h * 0.14)), (bx + 18, int(h * 0.24)), (bx - 36, int(h * 0.42))]
        cv2.polylines(out, [np.array(pts, np.int32)], False, (245, 250, 255), max(2, int(h / 180)), cv2.LINE_AA)
    return out


def _edge(img, color, strength, start=0.5):
    h, w = img.shape[0] // 4, img.shape[1] // 4
    m = (np.clip((_radial(w, h) - start) * 1.8, 0, 1) * min(255, 255 * strength)).astype(np.uint8)
    return _blend(img, m, color)


def vignette(img, t, amount=1.0):
    return _edge(img, (4, 3, 10), 0.75 * amount)


def blood_edge(img, t, amount=1.0):
    return _edge(img, (120, 6, 12), (0.55 + 0.2 * np.sin(t * 4)) * amount, 0.45)


def spirit(img, t, amount=1.0):
    img = _edge(img, (14, 10, 34), 0.6 * amount)
    return _dots(img, t, 31, int(26 * amount), 0.004, -0.04, 6, (214, 208, 255), 0.6, sway=0.015, twinkle=True, blur=2)


def speed_lines(img, t, amount=1.0):
    h, w = img.shape[0] // 2, img.shape[1] // 2
    m = np.zeros((h, w), np.uint8)
    rng = np.random.default_rng(int(t * 12))
    c = np.array([w / 2, h / 2])
    for ang, r0 in zip(rng.random(int(60 * amount)) * 6.283, rng.uniform(0.36, 0.55, int(60 * amount))):
        d = np.array([np.cos(ang) * w, np.sin(ang) * h])
        side = np.array([-d[1], d[0]]) / np.linalg.norm(d) * w * 0.004
        pts = np.array([c + d * r0, c + d * 0.98 + side, c + d * 0.98 - side], np.int32)
        cv2.fillPoly(m, [pts], 170, cv2.LINE_AA)
    return _blend(img, m, (245, 245, 245))


def grain(img, t, amount=1.0):
    rng = np.random.default_rng(int(t * 30) + 1)
    h, w = img.shape[:2]
    noise = rng.integers(0, int(18 * amount) + 1, (h // 2, w // 2), np.uint8)
    noise = cv2.cvtColor(cv2.resize(noise, (w, h), interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2RGB)
    return cv2.subtract(cv2.add(img, noise), np.full_like(img, int(9 * amount)))


def letterbox(img, t, amount=1.0):
    bar = int(img.shape[0] * 0.075 * amount)
    img[:bar] = 0
    img[-bar:] = 0
    return img


def flicker(img, t, amount=1.0):
    k = 1.0 - amount * (0.07 + 0.06 * np.sin(t * 17) * np.sin(t * 7.3))
    return cv2.convertScaleAbs(img, alpha=k)


# ---------------- New Cinematic CG Effects ----------------

def sun_shafts(img, t, amount=1.0):
    """CG volumetric golden god-rays streaming diagonally from sky/canopy + floating light bokeh."""
    sh, sw = img.shape[0] // 4, img.shape[1] // 4
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    xn, yn = xx / sw, yy / sh
    coord = xn * 0.82 - yn * 0.42
    rays = (
        0.55 * np.clip(np.sin(coord * 13.0 + math.sin(t * 0.6) * 0.4), 0, 1) ** 3.0 +
        0.45 * np.clip(np.sin(coord * 21.0 - t * 0.35 + 1.2), 0, 1) ** 4.0
    )
    fade = np.clip(1.05 - yn * 0.95, 0, 1) * (0.82 + 0.18 * math.sin(t * 1.1))
    beam = (rays * fade * 38.0 * amount)[..., None] * np.array([1.0, 0.88, 0.56], np.float32)
    layer = cv2.GaussianBlur(np.clip(beam, 0, 255).astype(np.uint8), (0, 0), max(2.0, sw / 32.0))
    out = _screen_add(img, layer, 1.0)
    return _dots(out, t, 83, int(34 * amount), 0.008, -0.014, 3.2, (255, 240, 185), 0.55, sway=0.015, twinkle=True, blur=1)


def campfire_glow(img, t, amount=1.0):
    """CG warm firelight bloom + soft dynamic warm shadows + multi-depth rising fire sparks."""
    sh, sw = img.shape[0] // 4, img.shape[1] // 4
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    xn, yn = xx / sw, yy / sh
    flick = 0.78 + 0.14 * math.sin(t * 11.3) + 0.08 * math.sin(t * 23.1)
    # Warm glow centered toward lower hearth
    d = np.sqrt((xn - 0.25) ** 2 * 0.7 + (yn - 0.84) ** 2 * 1.3)
    bloom = (np.clip(1.0 - d, 0, 1) ** 2.2 * 44.0 * flick * amount)[..., None] * np.array([1.0, 0.54, 0.16], np.float32)
    out = _screen_add(img, np.clip(bloom, 0, 255).astype(np.uint8), 1.0)
    return _dots(out, t, 89, int(38 * amount), 0.009, -0.14, 3.2, (255, 182, 68), 0.85, sway=0.02, twinkle=True, blur=1)


def water_caustics(img, t, amount=1.0):
    """CG shimmering water reflection caustics & sparkles across lower water/shore region."""
    sh, sw = img.shape[0] // 4, img.shape[1] // 4
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    xn, yn = xx / sw, yy / sh
    w1 = np.sin(xn * 28.0 + t * 2.6 + np.sin(yn * 18.0 - t * 1.9) * 1.8)
    w2 = np.sin(xn * 19.0 - t * 2.1 + yn * 24.0)
    caustic = np.clip((w1 + w2) * 0.5 - 0.35, 0, 1) ** 1.6
    band = np.exp(-((yn - 0.66) / 0.18) ** 2)
    rgb = (caustic * band * 48.0 * amount)[..., None] * np.array([0.72, 0.94, 1.0], np.float32)
    return _screen_add(img, np.clip(rgb, 0, 255).astype(np.uint8), 1.0)


def comic_impact(img, t, amount=1.0):
    """CG anime/cartoon impact shockwave ring + radial speed burst for punchlines & action hits."""
    out = speed_lines(img, t, 0.85 * amount)
    h, w = out.shape[:2]
    q = (t * 1.6) % 1.0
    if q < 0.65:
        rq = q / 0.65
        layer = np.zeros((h // 2, w // 2, 3), np.uint8)
        cx, cy = w // 4, h // 4
        rad = int(min(w, h) * 0.45 * rq)
        al = int(220 * (1 - rq) * min(amount, 1.5))
        cv2.circle(layer, (cx, cy), max(4, rad), (al, int(al * 0.92), int(al * 0.65)), max(2, int(8 * (1 - rq) + 1)), cv2.LINE_AA)
        layer = cv2.GaussianBlur(layer, (0, 0), 2.5)
        out = _screen_add(out, layer, 1.0)
    return out


def idea_sparkle(img, t, amount=1.0):
    """CG twinkling 4-point golden star sparkles & warm discovery aura."""
    h, w = img.shape[0] // 2, img.shape[1] // 2
    layer = np.zeros((h, w, 3), np.uint8)
    for k, (px, py, pz, ph) in enumerate(_particles(97, int(22 * amount))):
        tw = max(0.0, math.sin(t * 4.5 + ph * 6.28)) ** 2
        if tw < 0.08:
            continue
        cx = int(w * (0.15 + 0.70 * px))
        cy = int(h * (0.12 + 0.65 * py - (0.03 * t) % 0.15))
        sz = int((6 + 10 * pz) * tw * h / 540) + 1
        col = (int(255 * tw), int(236 * tw), int(130 * tw))
        cv2.line(layer, (cx - sz, cy), (cx + sz, cy), col, max(1, sz // 4), cv2.LINE_AA)
        cv2.line(layer, (cx, cy - sz), (cx, cy + sz), col, max(1, sz // 4), cv2.LINE_AA)
        cv2.circle(layer, (cx, cy), max(1, sz // 3), col, -1, cv2.LINE_AA)
    return _screen_add(img, cv2.GaussianBlur(layer, (0, 0), 1.2), 1.0)


def heat_haze(img, t, amount=1.0):
    """Subtle CG optical heat-shimmer wave for summer / dry / volcano scenes."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    amp = 2.4 * amount * (h / 1080.0) * np.clip((yy / h - 0.25) / 0.75, 0, 1)
    mx = xx + amp * np.sin(yy / (18.0 * h / 1080.0 + 1) - t * 6.0)
    return cv2.remap(img, mx.astype(np.float32), yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def autumn_leaves(img, t, amount=1.0):
    """Multi-toned falling prehistoric autumn leaves (gold, orange, crimson) tumbling in wind."""
    h, w = img.shape[0] // 2, img.shape[1] // 2
    out = img.copy()
    palette = ((226, 132, 38), (204, 74, 36), (242, 184, 54))
    for idx, col in enumerate(palette):
        m = np.zeros((h, w), np.uint8)
        for k, (px, py, pz, ph) in enumerate(_particles(101 + idx, max(1, int(14 * amount)))):
            depth = 0.6 + pz * 0.8
            x = (px * w - 0.09 * depth * t * w + 0.04 * np.sin(t * 1.9 + ph * 6.28) * w) % w
            y = (py * h + 0.075 * depth * t * h) % h
            rx = max(2, int(7 * depth * h / 540))
            ry = max(1, int(3.5 * depth * (0.4 + 0.6 * abs(math.sin(t * 3.8 + k))) * h / 540))
            cv2.ellipse(m, (int(x), int(y)), (rx, ry), (t * 85 + k * 37) % 360, 0, 360, 230, -1, cv2.LINE_AA)
        out = _blend(out, m, col)
    return out


def butterflies(img, t, amount=1.0):
    """Outlined colorful cartoon butterflies (blue, pink, amber) fluttering across forest & spring scenes."""
    out = img.copy()
    h, w = out.shape[:2]
    u = max(0.5, h / 1080.0)
    colors = ((118, 178, 246), (244, 126, 158), (248, 192, 74))
    lw = max(1, int(2.2 * u))
    for k, (px, py, pz, ph) in enumerate(_particles(113, max(1, int(5 * amount)))):
        cx = int(((px + 0.035 * t + 0.025 * math.sin(t * 2.1 + ph * 6.28)) % 1.0) * w)
        cy = int(h * (0.34 + 0.36 * py) + 18 * u * math.sin(t * 3.2 + k))
        flap = max(3, int((8 + 6 * abs(math.sin(t * 13 + k))) * u))
        ry = max(3, int(7 * u))
        col = colors[k % len(colors)]
        for side in (-1, 1):
            for dy_l, sc in ((-int(ry * 0.55), 1.0), (int(ry * 0.55), 0.78)):
                wx = cx + int(side * flap * 0.72 * sc)
                wy = cy + dy_l
                cv2.ellipse(out, (wx, wy), (int(flap * 0.72 * sc), int(ry * 0.72 * sc)), side * -15, 0, 360, col, -1, cv2.LINE_AA)
                cv2.ellipse(out, (wx, wy), (int(flap * 0.72 * sc), int(ry * 0.72 * sc)), side * -15, 0, 360, (35, 23, 16), lw, cv2.LINE_AA)
        cv2.line(out, (cx, cy - ry), (cx, cy + ry), (35, 23, 16), lw + 1, cv2.LINE_AA)
    return out


def starlight_aurora(img, t, amount=1.0):
    """CG shimmering prehistoric night-sky aurora + shooting star."""
    sh, sw = img.shape[0] // 4, img.shape[1] // 4
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    xn, yn = xx / sw, yy / sh
    curtain = np.sin(xn * 9.0 + t * 0.7 + np.sin(xn * 3.0 - t * 0.3) * 1.5) * 0.5 + 0.5
    sky_mask = np.exp(-((yn - 0.18 + 0.04 * np.sin(xn * 5.0 + t * 0.4)) / 0.14) ** 2)
    aur = (curtain * sky_mask * 42.0 * amount)[..., None] * np.array([0.32, 0.95, 0.76], np.float32)
    layer = cv2.GaussianBlur(np.clip(aur, 0, 255).astype(np.uint8), (0, 0), max(2.0, sw / 28.0))
    # Periodic shooting star across upper sky
    sq = (t * 0.28) % 1.0
    if sq < 0.18:
        p = sq / 0.18
        x0, y0 = int(sw * (0.78 - 0.42 * p)), int(sh * (0.08 + 0.20 * p))
        cv2.line(layer, (x0 + 18, y0 - 8), (x0, y0), (240, 248, 255), 2, cv2.LINE_AA)
    return _screen_add(img, layer, 1.0)


def earthquake(img, t, amount=1.0):
    """Violent earthquake CG VFX: multi-axis seismic camera tremor + jagged ground cracks + falling boulders + dust."""
    h, w = img.shape[:2]
    u = max(0.5, h / 1080.0)
    # Multi-frequency seismic frame shake
    sx = (math.sin(t * 47.0) * 14 + math.cos(t * 73.0) * 7) * u * amount
    sy = (math.cos(t * 53.0) * 11 + math.sin(t * 67.0) * 6) * u * amount
    M = np.array([[1.0, 0.0, sx], [0.0, 1.0, sy]], np.float32)
    out = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # Jagged seismic fissures splitting across the lower ground
    for cx_f in (0.28, 0.66):
        pts = [
            (int(w * cx_f), int(h * 0.78)),
            (int(w * (cx_f + 0.03)), int(h * 0.84)),
            (int(w * (cx_f - 0.02)), int(h * 0.90)),
            (int(w * (cx_f + 0.04)), h),
        ]
        cv2.polylines(out, [np.array(pts, np.int32)], False, (28, 18, 12), max(3, int(7 * u)), cv2.LINE_AA)
    # Tumbling falling rocks from top of frame
    for k, (px, py, pz, ph) in enumerate(_particles(127, max(4, int(14 * amount)))):
        q = (t * (0.65 + 0.45 * pz) + ph * 3.0) % 1.0
        rx = int(px * w + math.sin(t * 5 + k) * 12 * u)
        ry = int(q * q * h * 1.08)
        rad = max(3, int((8 + 12 * pz) * u))
        cv2.circle(out, (rx, ry), rad, (124, 114, 102), -1, cv2.LINE_AA)
        cv2.circle(out, (rx, ry), rad, (35, 23, 16), max(1, int(2.5 * u)), cv2.LINE_AA)
    return _dots(out, t, 131, int(55 * amount), 0.02, -0.06, 4.5, (218, 198, 168), 0.55, sway=0.02, blur=2)


def flood(img, t, amount=1.0):
    """Surging prehistoric floodwater CG VFX: animated rising muddy-blue waves, foam crests & floating driftwood."""
    h, w = img.shape[:2]
    u = max(0.5, h / 1080.0)
    out = img.copy()
    water_top = int(h * (0.76 - 0.08 * min(1.5, amount)))
    xs = np.linspace(0, w, 48)
    wave_y = [int(water_top + (12 * math.sin(x / (95 * u) - t * 4.8) + 6 * math.cos(x / (45 * u) + t * 3.1)) * u) for x in xs]
    poly = np.array([(int(x), y) for x, y in zip(xs, wave_y)] + [(w, h), (0, h)], np.int32)
    ov = out.copy()
    cv2.fillPoly(ov, [poly], (68, 128, 152), cv2.LINE_AA)
    cv2.addWeighted(ov, 0.72, out, 0.28, 0, dst=out)
    # White surging foam crest along wave line + secondary inner foam ripples
    crest = np.array([(int(x), y) for x, y in zip(xs, wave_y)], np.int32)
    cv2.polylines(out, [crest], False, (226, 244, 252), max(3, int(6 * u)), cv2.LINE_AA)
    for row_off in (0.07, 0.15):
        ry_w = [int(y + h * row_off + 5 * u * math.sin(x / (70 * u) + t * 5.2)) for x, y in zip(xs, wave_y)]
        cv2.polylines(out, [np.array([(int(x), y) for x, y in zip(xs, ry_w)], np.int32)], False, (186, 224, 240), max(1, int(3 * u)), cv2.LINE_AA)
    # Floating driftwood branches carried by the flood
    for kd in range(3):
        dx = int(((0.18 + kd * 0.34 + t * 0.14) % 1.2 - 0.1) * w)
        dy = int(water_top + h * (0.06 + kd * 0.05) + 8 * u * math.sin(t * 4.5 + kd))
        cv2.line(out, (dx - int(36 * u), dy), (dx + int(36 * u), dy + int(5 * u)), (118, 76, 42), max(3, int(8 * u)), cv2.LINE_AA)
    return out


GRADES = {  # per channel (gain, lift) in R,G,B
    "night": ((0.62, 2), (0.72, 4), (1.0, 14)),
    "cold": ((0.85, 0), (0.98, 2), (1.08, 8)),
    "warm": ((1.08, 6), (1.0, 2), (0.86, 0)),
    "sepia": ((1.05, 20), (0.90, 10), (0.68, 4)),
    "horror": ((0.95, 0), (0.78, 2), (0.82, 8)),
    "spring": ((1.02, 4), (1.06, 5), (0.96, 2)),
    "summer": ((1.07, 5), (1.02, 2), (0.90, 0)),
    "autumn": ((1.12, 10), (0.96, 2), (0.78, -4)),
    "winter": ((0.90, 8), (0.98, 12), (1.12, 18)),
    "sunset": ((1.14, 12), (0.92, 2), (0.82, 4)),
    "volcano": ((1.15, 10), (0.88, -2), (0.76, -4)),
}


def grade(img, name, amount=1.0):
    if name == "mono":
        g = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
        return cv2.addWeighted(img, 1 - amount, g, amount, 0)
    if name not in GRADES:
        return img
    x = np.arange(256, dtype=np.float32)
    lut = np.dstack([np.clip(x + ((x * g + l) - x) * amount, 0, 255) for g, l in GRADES[name]]).astype(np.uint8)
    return cv2.LUT(img, lut.reshape(1, 256, 3))


EFFECTS = {
    "rain": rain, "fog": fog, "lightning": lightning, "vignette": vignette, "blood_edge": blood_edge,
    "spirit": spirit, "speed_lines": speed_lines, "grain": grain, "letterbox": letterbox, "flicker": flicker,
    "snow": lambda i, t, a=1.0: _dots(i, t, 41, int(165 * a), 0.014, 0.095, 3.8, (248, 251, 255), 0.88, sway=0.025),
    "dust": lambda i, t, a=1.0: _dots(i, t, 43, int(70 * a), 0.012, -0.008, 2.5, (250, 236, 205), 0.6, sway=0.01, twinkle=True),
    "embers": lambda i, t, a=1.0: _dots(i, t, 47, int(60 * a), 0.006, -0.13, 3, (255, 170, 60), 0.9, sway=0.015, twinkle=True),
    "fireflies": lambda i, t, a=1.0: _dots(i, t, 53, int(28 * a), 0.008, -0.012, 5, (214, 255, 130), 0.95, sway=0.03, twinkle=True, blur=1),
    "leaves": lambda i, t, a=1.0: _dots(i, t, 59, int(30 * a), -0.11, 0.07, 6, (150, 110, 44), 0.95, sway=0.03),
    "petals": lambda i, t, a=1.0: _dots(i, t, 61, int(45 * a), -0.05, 0.08, 6, (255, 190, 205), 0.95, sway=0.04),
    # New CG & Seasonal Effects
    "sun_shafts": sun_shafts,
    "god_rays": sun_shafts,
    "campfire_glow": campfire_glow,
    "water_caustics": water_caustics,
    "comic_impact": comic_impact,
    "shockwave": comic_impact,
    "idea_sparkle": idea_sparkle,
    "magic_aura": idea_sparkle,
    "heat_haze": heat_haze,
    "autumn_leaves": autumn_leaves,
    "butterflies": butterflies,
    "starlight_aurora": starlight_aurora,
    "earthquake": earthquake,
    "flood": flood,
}

EFFECTS.update({k: (lambda i, t, a=1.0, k=k: vfx_classic.apply(i, k, t, a)) for k in vfx_classic.KINDS})
