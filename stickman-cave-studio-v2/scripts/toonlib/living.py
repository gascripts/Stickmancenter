"""Make one full illustration feel alive: local motion on any element, plus patches from edited variants.

Each motion names a region with "area" [x,y,w,h] or "polygon" [[x,y],...] (all 0..1 of the image).
Everything is a pure function of time, so shots render in any order and never jump.
"""
import math
from functools import lru_cache

import cv2
import numpy as np

MOTIONS = ("breathe", "sway", "swing", "lunge", "ripple",           # bodies and objects
           "water", "waterfall", "clouds", "smoke",                 # things that flow
           "tree", "grass", "cloth", "leaves",                      # wind
           "fire", "candle", "glow", "flicker", "eyes",             # light
           "headlight", "flashlight", "beacon", "twinkle", "drip")


def _rect(area, w, h):
    x, y, aw, ah = area
    x0, y0 = max(0, int(x * w)), max(0, int(y * h))
    return x0, y0, min(w, int((x + aw) * w)), min(h, int((y + ah) * h))


@lru_cache(maxsize=64)
def _mask(rw, rh):
    """Soft ellipse: 1 in the middle, 0 at the border, so edits never show a seam."""
    y, x = np.mgrid[0:rh, 0:rw].astype(np.float32)
    d = np.sqrt(((x + 0.5) / rw * 2 - 1) ** 2 + ((y + 0.5) / rh * 2 - 1) ** 2)
    return np.clip((1 - d) / 0.35, 0, 1)


@lru_cache(maxsize=64)
def _poly_mask(points, w, h):
    pts = np.array([[px * w, py * h] for px, py in points], np.float32)
    x0, y0 = np.maximum(pts.min(axis=0), 0).astype(int)
    x1, y1 = np.minimum(np.ceil(pts.max(axis=0)), (w, h)).astype(int)
    m = np.zeros((max(1, y1 - y0), max(1, x1 - x0)), np.uint8)
    cv2.fillPoly(m, [np.round(pts - (x0, y0)).astype(np.int32)], 255)
    soft = max(2.0, min(m.shape) * 0.05)
    # erode first so the feathered edge stays inside the polygon
    k = int(soft) * 2 + 1
    m = cv2.erode(m, np.ones((k, k), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0)
    return (x0, y0, x1, y1), cv2.GaussianBlur(m, (0, 0), soft / 2).astype(np.float32) / 255.0


@lru_cache(maxsize=64)
def _noise(rw, rh, cell, seed):
    """Tileable smooth noise in -1..1."""
    cell = max(4, int(cell))
    gw, gh = max(2, rw // cell), max(2, rh // cell)
    g = np.random.default_rng(seed).uniform(-1, 1, (gh, gw)).astype(np.float32)
    big = cv2.resize(np.tile(g, (3, 3)), (rw * 3, rh * 3), interpolation=cv2.INTER_CUBIC)
    return big[rh:rh * 2, rw:rw * 2].copy()


def _scroll(n, dx, dy):
    return np.roll(n, (int(round(dy)), int(round(dx))), axis=(0, 1))


def _grid(rw, rh):
    y, x = np.mgrid[0:rh, 0:rw].astype(np.float32)
    return x, y


def _remap(img, mx, my):
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _mix(roi, new, m):
    return cv2.blendLinear(new, roi, m, 1 - m)


def _add(roi, light, color, gain):
    return np.clip(roi + (light * gain)[..., None] * np.array(color, np.float32), 0, 255).astype(np.uint8)


def _flow(roi, x, y, vx, vy, t, period, wobble=None):
    """Endless directional flow: two offset copies cross-fade, so the region never runs out."""
    out = []
    for shift in (0.0, 0.5):
        ph = (t / period + shift) % 1.0 - 0.5
        mx, my = x - vx * period * ph, y - vy * period * ph
        if wobble is not None:
            mx, my = mx + wobble[0], my + wobble[1]
        out.append(_remap(roi, mx.astype(np.float32), my.astype(np.float32)))
    w = 1 - abs(2 * ((t / period) % 1.0) - 1)
    return cv2.addWeighted(out[0], w, out[1], 1 - w, 0)


def patch(canvas, variant, area):
    h, w = canvas.shape[:2]
    x0, y0, x1, y1 = _rect(area, w, h)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    m = np.minimum(_mask(x1 - x0, y1 - y0) * 1.6, 1.0)
    canvas[y0:y1, x0:x1] = _mix(canvas[y0:y1, x0:x1].copy(), variant[y0:y1, x0:x1].copy(), m)


def _flashlight(canvas, mo, t, u):
    h, w = canvas.shape[:2]
    amt = float(mo.get("amount", 1.0))
    sw, sh = w // 4, h // 4
    s = np.array(mo["source"], np.float32) * (sw, sh)
    d = np.array(mo["target"], np.float32) * (sw, sh) - s
    ang = math.atan2(d[1], d[0]) + math.radians(float(mo.get("sweep", 6))) * (math.sin(t * 1.3) + 0.4 * math.sin(t * 3.1))
    length, half = float(np.linalg.norm(d)), math.radians(float(mo.get("spread", 11)))
    pts = [s] + [s + length * np.array([math.cos(ang + a), math.sin(ang + a)]) for a in (-half, 0, half)]
    m = np.zeros((sh, sw), np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 120, cv2.LINE_AA)
    end = pts[2]
    cv2.circle(m, (int(end[0]), int(end[1])), max(2, int(length * math.sin(half) * 1.1)), 200, -1, cv2.LINE_AA)
    cv2.circle(m, (int(s[0]), int(s[1])), max(2, int(5 * u)), 255, -1, cv2.LINE_AA)
    m = cv2.resize(cv2.GaussianBlur(m, (0, 0), max(1.0, 3.5 * u)), (w, h)).astype(np.float32) / 255.0
    col = np.array(mo.get("color", [255, 244, 205]), np.float32)
    canvas[:] = _add(canvas, m, col, 0.45 * amt)


def _apply(roi, m, mo, t, u):
    """roi: RGB uint8 copy of the region. -> new region."""
    kind, amt = mo["type"], float(mo.get("amount", 1.0))
    rh, rw = m.shape
    x, y = _grid(rw, rh)
    speed = float(mo.get("speed", 1.0))
    t = t * speed

    if kind in ("water", "waterfall", "clouds"):
        deg, px, period, turb, cell = {"water": (0, 34, 1.5, 4.0, 40), "waterfall": (90, 150, 0.6, 2.0, 24),
                                       "clouds": (0, 9, 7.0, 3.0, 160)}[kind]
        rad = math.radians(float(mo.get("direction", deg)))
        v = px * u * amt
        n = _noise(rw, rh, cell * u, 3)
        wob = (turb * u * amt * _scroll(n, t * 30 * u, 0), turb * u * amt * _scroll(n, 0, t * 20 * u + rh // 3))
        out = _flow(roi, x, y, math.cos(rad) * v, math.sin(rad) * v, t, period, wob)
        if kind == "water":  # moving glints on the bright parts
            g = np.clip(_scroll(_noise(rw, rh, 9 * u, 8), t * 60 * u, t * 6 * u) - 0.45, 0, 1)
            out = _add(out, g * (out.mean(axis=2) / 255.0), (190, 215, 235), 1.2 * amt)
        return _mix(roi, out, m)

    if kind == "smoke":
        n1, n2 = _noise(rw, rh, 55 * u, 5), _noise(rw, rh, 55 * u, 6)
        wob = (9 * u * amt * _scroll(n1, 0, -t * 38 * u), 4 * u * amt * _scroll(n2, 0, -t * 38 * u))
        out = _flow(roi, x, y, 0, -16 * u * amt, t, 3.0, wob)
        puffs = np.clip(_scroll(_noise(rw, rh, 80 * u, 9), t * 8 * u, -t * 42 * u), 0, 1)
        out = _mix(out, np.full_like(out, mo.get("color", [185, 190, 196])), puffs * 0.22 * min(amt, 2.0))
        return _mix(roi, out, m)

    if kind in ("fire", "candle"):
        fine = kind == "candle"
        n1 = _noise(rw, rh, (14 if fine else 34) * u, 11)
        n2 = _noise(rw, rh, (22 if fine else 60) * u, 12)
        lift = 1 - 0.8 * y / rh  # tips move most, the base stays put
        rise = t * (70 if fine else 190) * u
        mx = x + _scroll(n1, 0, -rise) * lift * (3.5 if fine else 11) * u * amt
        my = y + _scroll(n2, 0, -rise * 1.3) * lift * (5 if fine else 16) * u * amt
        out = _remap(roi, mx.astype(np.float32), my.astype(np.float32))
        flick = 0.5 * math.sin(t * 11.3) + 0.3 * math.sin(t * 23.7) + 0.2 * math.sin(t * 5.1)
        hot = np.clip((out[..., 0].astype(np.float32) - out[..., 2] - 110) / 70, 0, 1)  # flames only, not tan walls
        out = _add(out, hot, (60, 32, 4), flick * amt)
        out = _add(out, m, (255, 130, 35), max(0.0, 0.09 + 0.06 * flick) * amt)
        out = _mix(roi, out, m)
        if not fine:  # sparks
            for k in range(int(18 * amt)):
                a, b = (k * 0.618) % 1.0, (k * 0.377) % 1.0
                q = (t * (0.45 + 0.5 * b) + a * 5) % 1.0
                px = int(rw * (0.5 + (a - 0.5) * (0.35 + 0.5 * q)) + 14 * u * math.sin(t * 4 + k))
                py = int(rh * (0.75 - 0.75 * q))
                cv2.circle(out, (px, py), max(1, int((2.6 - 1.8 * q) * u)), (255, int(210 - 120 * q), 60), -1, cv2.LINE_AA)
        return out

    if kind in ("tree", "grass"):
        cell, px = (48, 8.0) if kind == "tree" else (22, 7.0)
        gust = 0.65 + 0.35 * math.sin(t * 0.9) * math.sin(t * 0.37 + 1)
        lift = np.clip(1.15 - y / rh, 0, 1)  # crown and tips move, trunk and roots hold
        n = _noise(rw, rh, cell * u, 17)
        mx = x + m * lift * px * u * amt * gust * (math.sin(t * 1.7) + 0.7 * _scroll(n, t * 55 * u, 0))
        my = y + m * lift * px * 0.4 * u * amt * gust * _scroll(n, t * 40 * u, rh // 2)
        return _remap(roi, mx.astype(np.float32), my.astype(np.float32))

    if kind == "cloth":  # flag, curtain, cape, hanging cloth
        k = x / rw
        wave = np.sin(x / (38 * u) - t * 5.0)
        my = y + m * k * wave * 9 * u * amt
        mx = x + m * np.sin(y / (50 * u) - t * 3.1) * 4 * u * amt
        out = _remap(roi, mx.astype(np.float32), my.astype(np.float32))
        return np.clip(out * (1 + (m * k * np.cos(x / (38 * u) - t * 5.0) * 0.07 * amt))[..., None], 0, 255).astype(np.uint8)

    if kind in ("breathe", "sway", "ripple", "swing", "lunge"):
        mx, my = x.copy(), y.copy()
        if kind == "breathe":
            my += m * math.sin(t * 2 * math.pi / 3.4) * 5.0 * u * amt
        elif kind == "sway":
            mx += m * (y / rh) * 9.0 * u * amt * np.sin(t * 1.9 + y / (60.0 * u))
        elif kind == "swing":
            mx -= m * (y / rh) * 16.0 * u * amt * math.sin(t * 2 * math.pi / 3.6)
        elif kind == "lunge":
            k = 0.05 * amt * max(0.0, math.sin(t * 2 * math.pi / 2.8)) ** 3
            mx -= m * (x - rw / 2) * k
            my -= m * (y - rh / 2) * k
        else:
            mx += m * 4.0 * u * amt * np.sin(t * 3.0 + y / (14.0 * u))
            my += m * 2.0 * u * amt * np.sin(t * 2.3 + x / (40.0 * u))
        return _remap(roi, mx.astype(np.float32), my.astype(np.float32))

    if kind == "glow":
        k = amt * (0.20 + 0.10 * math.sin(t * 9.1) * math.sin(t * 3.7) + 0.08 * math.sin(t * 2.2))
        return np.clip(roi * (1 + (m * k)[..., None]), 0, 255).astype(np.uint8)
    if kind == "eyes":
        return _add(roi, m ** 1.5, mo.get("color", [255, 40, 30]), 0.6 * amt * (0.55 + 0.45 * math.sin(t * 2.6)))
    if kind == "flicker":
        bad = (math.sin(t * 1.7) + math.sin(t * 0.9 + 1)) > 0.7 and (int(t * 14) * 7919) % 5 < 3
        return np.clip(roi * (1 - m[..., None] * ((0.45 if bad else 0.03 * math.sin(t * 31)) * amt)), 0, 255).astype(np.uint8)
    if kind == "headlight":  # car and motorbike lamps: breathing bloom with a lens streak
        cy, cx = (rh - 1) / 2, (rw - 1) / 2
        core = np.exp(-(((x - cx) / (rw * 0.17)) ** 2 + ((y - cy) / (rh * 0.17)) ** 2))
        streak = np.exp(-(((x - cx) / (rw * 0.40)) ** 2 + ((y - cy) / (rh * 0.025 + 1)) ** 2))
        k = amt * (0.75 + 0.18 * math.sin(t * 3.3) + 0.07 * math.sin(t * 27))
        return _add(roi, (core + 0.7 * streak + 0.3 * m ** 2) * m ** 0.3, mo.get("color", [255, 240, 200]), 0.55 * k)
    if kind == "beacon":  # police or ambulance lights
        red = (t * 2.2) % 1.0 < 0.5
        side = np.clip(1 - x / rw if red else x / rw, 0, 1)
        return _add(roi, m * (0.35 + side), (255, 30, 30) if red else (40, 80, 255), 0.55 * amt * abs(math.sin(t * 2.2 * 2 * math.pi)))
    if kind == "twinkle":  # stars, city lights, glints
        n = _scroll(_noise(rw, rh, 14 * u, 21), t * 23 * u, t * 11 * u)
        bright = np.clip((roi.mean(axis=2) - 110) / 90.0, 0, 1)
        return _add(roi, m * bright * np.clip(n * 2, -1, 1), (110, 110, 120), amt)

    layer = roi.copy()
    if kind == "drip":
        for k in range(int(14 * amt)):
            seed = (k * 2654435761) % 997 / 997.0
            q = (t * (0.55 + 0.5 * seed) + seed * 7.3) % 1.0
            px, py = int((0.05 + 0.9 * ((k * 0.618) % 1.0)) * rw), int(q * q * rh)
            cv2.line(layer, (px, max(0, py - int((6 + 22 * q) * u))), (px, py), (200, 225, 225), max(1, int(2 * u)), cv2.LINE_AA)
        return cv2.addWeighted(layer, 0.6, roi, 0.4, 0)
    # leaves
    color = tuple(mo.get("color", [120, 105, 45]))
    for k in range(int(16 * amt)):
        a, b = (k * 0.618) % 1.0, (k * 0.377) % 1.0
        q = (t * (0.16 + 0.14 * b) + a * 3) % 1.0
        px = int((a * 1.2 - 0.1) * rw + 36 * u * math.sin(t * 2.1 + k) + 0.15 * rw * q)
        py = int(q * rh * 1.1 - 0.05 * rh)
        size = (int((7 + 5 * b) * u) + 1, int((3 + 2 * abs(math.sin(t * 4 + k))) * u) + 1)
        cv2.ellipse(layer, (px, py), size, (t * 90 + k * 47) % 360, 0, 360, color, -1, cv2.LINE_AA)
    return _mix(roi, layer, np.minimum(m * 2, 1.0))


def move(canvas, motions, t):
    h, w = canvas.shape[:2]
    u = h / 1080.0
    for mo in motions:
        if mo["type"] == "flashlight":
            _flashlight(canvas, mo, t * float(mo.get("speed", 1.0)), u)
            continue
        if mo.get("polygon"):
            (x0, y0, x1, y1), m = _poly_mask(tuple(map(tuple, mo["polygon"])), w, h)
        else:
            x0, y0, x1, y1 = _rect(mo["area"], w, h)
            m = None
        if x1 - x0 < 4 or y1 - y0 < 4:
            continue
        if m is None:
            m = _mask(x1 - x0, y1 - y0)
        canvas[y0:y1, x0:x1] = _apply(canvas[y0:y1, x0:x1].copy(), m, mo, t, u)
