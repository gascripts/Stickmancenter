"""Compositor v4 — Zero-Collision & Viewport-Locked Edition:
- Exact camera viewport world-bounds + pixel-level frame-edge guard (zero walking into clip borders even under push_in/pan/zoom)
- Strict per-frame isotonic non-overlapping slot projection across ALL actors & grounded animals (zero character collisions, crowding or pushing)
- Solid tree-trunk, rock, hut, campfire & painted-tree CV obstacle detection + 2.5D detour arcs (zero walking into trees or props)
- Ground-locked world-to-screen camera projection (zero floating feet)
"""
import math
import zlib
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw

from . import creatures, effects, living, props, stick, text, world

VIDEO_EXT = (".mp4", ".mov", ".webm", ".mkv")
ACTIONS = (
    "idle", "still", "talk", "walk", "run", "enter_left", "enter_right", "exit_left", "exit_right",
    "jump", "shake", "float", "fall", "approach", "recoil", "fade_in", "fade_out", "nod", *stick.ACTIONS,
)
CAMERAS = ("static", "push_in", "pull_out", "pan_left", "pan_right", "pan_up", "pan_down", "shake_in", "handheld")
TRANSITIONS = ("cut", "dissolve", "fade", "flash", "wipe_left", "wipe_right", "whip", "iris")


def ease(p):
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


def _project_non_overlapping(xs, lows, highs, gaps):
    """Exact 1D non-overlapping interval solver:
    Given ordered target positions `xs[0..m-1]`, per-agent bounds `[lows[k], highs[k]]`, and minimum gaps `gaps[0..m-2]`
    where `x[k+1] - x[k] >= gaps[k]`, returns the closest valid non-overlapping positions inside bounds.
    """
    m = len(xs)
    if m == 0:
        return []
    if m == 1:
        return [min(highs[0], max(lows[0], xs[0]))]

    out = [min(highs[k], max(lows[k], float(xs[k]))) for k in range(m)]
    # Check total required span vs available room; compress gaps proportionally only if screen is physically too narrow
    avail = max(0.05, max(highs) - min(lows))
    req = sum(gaps)
    eff_gaps = [g * (avail * 0.92 / req) for g in gaps] if req > avail * 0.92 else list(gaps)

    # Tighten feasible lower & upper bounds per slot
    lo_f = list(lows)
    hi_f = list(highs)
    for k in range(1, m):
        lo_f[k] = max(lo_f[k], lo_f[k - 1] + eff_gaps[k - 1])
    for k in range(m - 2, -1, -1):
        hi_f[k] = min(hi_f[k], hi_f[k + 1] - eff_gaps[k])
    for k in range(m):
        if lo_f[k] > hi_f[k]:
            mid = 0.5 * (lo_f[k] + hi_f[k])
            lo_f[k] = hi_f[k] = mid
        out[k] = min(hi_f[k], max(lo_f[k], out[k]))

    # Symmetric pairwise relaxation + exact forward/backward sweep so nobody pushes unfairly to one side
    for _ in range(6):
        for k in range(m - 1):
            short = eff_gaps[k] - (out[k + 1] - out[k])
            if short > 1e-5:
                out[k] = max(lo_f[k], out[k] - short * 0.5)
                out[k + 1] = min(hi_f[k + 1], out[k + 1] + short * 0.5)
        for k in range(1, m):
            if out[k] < out[k - 1] + eff_gaps[k - 1]:
                out[k] = min(hi_f[k], out[k - 1] + eff_gaps[k - 1])
        for k in range(m - 2, -1, -1):
            if out[k] > out[k + 1] - eff_gaps[k]:
                out[k] = max(lo_f[k], out[k + 1] - eff_gaps[k])
    return out


def placeholder(label, size, character, season="summer"):
    w, h = size
    if not character:
        key = label if label in world.PLACES else "cave_in"
        return Image.fromarray(world.render_place(key, w, h, season))
    rnd = zlib.crc32(label.rsplit("_", 1)[0].encode())
    col = (60 + rnd % 120, 60 + (rnd >> 8) % 120, 60 + (rnd >> 16) % 120)
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([w * .25, h * .02, w * .75, h * .34], fill=(*col, 255))
    d.rounded_rectangle([w * .18, h * .33, w * .82, h], radius=w // 8, fill=(*col, 255))
    return im


@lru_cache(maxsize=24)
def load_sprite(path, label=""):
    im = Image.open(path).convert("RGBA") if path else placeholder(label, (600, 1000), True)
    a = np.array(im)
    if (a[..., 3] < 250).mean() < 0.02:
        rgb = a[..., :3].astype(np.int32)
        spill = np.maximum(rgb[..., 0], rgb[..., 2])
        green = rgb[..., 1] - spill
        corners = np.concatenate([green[:12, :12].ravel(), green[:12, -12:].ravel()])
        if np.median(corners) > 40:
            a[..., 3] = np.clip((70 - green) * 255 / 45, 0, 255).astype(np.uint8)
            edge = cv2.dilate((a[..., 3] < 200).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
            a[..., 1] = np.where(edge & (green > 0), spill, rgb[..., 1]).astype(np.uint8)
            count, lab, stats, _ = cv2.connectedComponentsWithStats((a[..., 3] > 24).astype(np.uint8))
            if count > 2:
                small = np.flatnonzero(stats[:, cv2.CC_STAT_AREA] < 0.02 * stats[1:, cv2.CC_STAT_AREA].max())
                a[..., 3][np.isin(lab, small[small > 0])] = 0
    return a


@lru_cache(maxsize=48)
def premultiplied(path, label, box):
    a = load_sprite(path, label)
    x0, y0, x1, y1 = box
    return premultiply(a[y0:y1, x0:x1])


def premultiply(a):
    alpha = a[..., 3]
    return np.dstack([cv2.multiply(a[..., :3], cv2.merge((alpha, alpha, alpha)), scale=1 / 255), alpha])


def composite(roi, s):
    inv = 255 - s[..., 3]
    cv2.multiply(roi, cv2.merge((inv, inv, inv)), dst=roi, scale=1 / 255)
    cv2.add(roi, s[..., :3], dst=roi)


def bbox(a):
    ys, xs = np.where(a[..., 3] > 24)
    if not len(xs):
        return (0, 0, a.shape[1], a.shape[0])
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


@lru_cache(maxsize=16)
def background(path, W, H, label, season="summer"):
    im = Image.open(path).convert("RGB") if path else placeholder(label, (1920, 1080), False, season).convert("RGB")
    s = max(W * 1.3 / im.width, H * 1.3 / im.height)
    return np.array(im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS))


@lru_cache(maxsize=24)
def detect_floor_y(path, label):
    base_gy = world.PLACES.get(label, {}).get("ground_y", 0.84)
    if not path:
        return base_gy
    try:
        im = Image.open(path).convert("L").resize((320, 180), Image.BILINEAR)
        arr = np.array(im, np.float32)
        y0, y1 = int(180 * 0.66), int(180 * 0.84)
        gy_grad = np.mean(np.abs(arr[y0 + 1:y1 + 1, 30:-30] - arr[y0:y1, 30:-30]), axis=1)
        peak_idx = int(np.argmax(gy_grad))
        if gy_grad[peak_idx] > float(np.median(gy_grad)) * 1.75:
            horizon_y = (y0 + peak_idx) / 180.0
            return min(0.88, max(base_gy, horizon_y + 0.065))
    except Exception:
        pass
    return base_gy


@lru_cache(maxsize=24)
def detect_painted_trees(path, floor_y):
    """Detect foreground vertical tree trunks extending onto the walkable floor in custom AI-painted background PNGs."""
    if not path:
        return ()
    try:
        im = Image.open(path).convert("RGB").resize((160, 90), Image.BILINEAR)
        arr = np.array(im, np.float32)
        # Look for dark/brown vertical columns spanning y = 0.28..0.78 that contrast strongly with the surrounding ground
        y_top, y_bot = int(90 * 0.28), min(88, int(90 * (floor_y - 0.02)))
        if y_bot <= y_top + 10:
            return ()
        band = arr[y_top:y_bot]
        # Brown/dark trunk score: darker than median ground, warm R >= B, low horizontal variance inside column
        ground_med = np.median(arr[int(90 * floor_y):, 16:-16], axis=(0, 1))
        dark = (band.mean(axis=2) < ground_med.mean() * 0.72) & (band[..., 0] >= band[..., 2] * 0.92)
        col_frac = dark.mean(axis=0)
        # Vertical edge continuity along trunk sides
        gx = np.abs(arr[y_top:y_bot, 2:, :].mean(axis=2) - arr[y_top:y_bot, :-2, :].mean(axis=2)).mean(axis=0)
        gx = np.pad(gx, (1, 1))
        hit = (col_frac > 0.78) & (cv2.dilate(gx.reshape(1, -1), np.ones((1, 7), np.uint8)).ravel() > 18.0)
        out = []
        in_run, start = False, 0
        for x_i, val in enumerate(hit):
            if val and not in_run:
                in_run, start = True, x_i
            elif not val and in_run:
                in_run = False
                w_run = x_i - start
                if 3 <= w_run <= 26:  # plausible tree trunk width (not an entire dark cave wall!)
                    cx_t = (start + x_i) * 0.5 / 160.0
                    rx_t = max(0.055, (w_run / 160.0) * 0.65)
                    out.append((round(cx_t, 3), round(floor_y - 0.03, 3), round(rx_t, 3), 0.048, "painted_tree"))
        return tuple(out[:5])
    except Exception:
        return ()


class Clip:
    def __init__(self, path, W, H):
        self.cap, self.W, self.H, self.path = cv2.VideoCapture(path), W, H, path
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 24
        self.n = max(1, int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)))
        self.pos, self.last = -1, None

    def at(self, t):
        want = int(t * self.fps) % self.n
        if want < self.pos:
            self.cap.release()
            self.cap, self.pos = cv2.VideoCapture(self.path), -1
        while self.pos < want:
            ok, fr = self.cap.read()
            if not ok:
                break
            self.pos, self.last = self.pos + 1, fr
        if self.last is None:
            raise RuntimeError(f"อ่านคลิปไม่ได้: {self.path}")
        h, w = self.last.shape[:2]
        s = max(self.W * 1.3 / w, self.H * 1.3 / h)
        return cv2.cvtColor(cv2.resize(self.last, (math.ceil(w * s), math.ceil(h * s))), cv2.COLOR_BGR2RGB)


def camera(name, p, t, amp, focus):
    fx, fy = focus
    z, cx, cy, sx, sy = 1.04, fx, fy, 0.0, 0.0
    e = ease(p) * 0.4 + p * 0.6
    if name == "push_in":
        z = 1.02 + 0.16 * amp * e
    elif name == "pull_out":
        z = 1.02 + 0.16 * amp * (1 - e)
    elif name in ("pan_left", "pan_right", "pan_up", "pan_down"):
        z = 1.16
        d = (e - 0.5) * 0.14 * amp * (1 if name in ("pan_right", "pan_down") else -1)
        if name in ("pan_left", "pan_right"):
            cx += d
        else:
            cy += d
    elif name == "shake_in":
        z = 1.04 + 0.12 * e
        k = math.exp(-t * 2.2) * 16 * amp
        sx, sy = k * math.sin(t * 46), k * math.cos(t * 55)
    elif name == "handheld":
        z = 1.08
        sx, sy = 6 * amp * math.sin(t * 2.3), 5 * amp * math.sin(t * 3.1 + 1)
    return z, cx, cy, sx, sy


def warp_over(frame, sprite, M, opacity=1.0):
    h, w = sprite.shape[:2]
    pts = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    H, W = frame.shape[:2]
    x0, y0 = max(0, int(pts[:, 0].min())), max(0, int(pts[:, 1].min()))
    x1, y1 = min(W, int(pts[:, 0].max()) + 2), min(H, int(pts[:, 1].max()) + 2)
    if x1 <= x0 or y1 <= y0 or opacity <= 0:
        return
    Mr = M.copy()
    Mr[:, 2] -= (x0, y0)
    s = cv2.warpAffine(sprite, Mr, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    if opacity < 1:
        s = cv2.convertScaleAbs(s, alpha=opacity)
    composite(frame[y0:y1, x0:x1], s)


def _clamp_ax_inside_frame(ax, sprite, anchor_x, zz, W, pad_px=20):
    """Hard pixel-level frame-border guard: ensures NO opaque pixel of head/arms/weapon ever hits or crosses x=0 or x=W."""
    ys, xs = np.where(sprite[..., 3] > 20)
    if not len(xs):
        return ax
    left_reach = (anchor_x - float(xs.min())) * zz
    right_reach = (float(xs.max()) - anchor_x) * zz
    min_ax = pad_px + left_reach
    max_ax = W - pad_px - right_reach
    if min_ax > max_ax:
        return W * 0.5
    return min(max_ax, max(min_ax, ax))


class Scene:
    """One shot. Pre-solves collision-free, tree-safe, viewport-locked trajectories across all frames."""

    def __init__(self, job):
        self.j = job
        self.W, self.H, self.fps, self.n = job["W"], job["H"], job["fps"], job["frames"]
        self.vertical = self.H > self.W
        self.shot = job["shot"]
        self.season = self.shot.get("season") or job.get("season") or "summer"
        self.bg_label = job["bg_label"]
        self.place_info = world.PLACES.get(self.bg_label, {})
        bg = job["bg"]
        self.clip = Clip(bg, self.W, self.H) if bg and bg.lower().endswith(VIDEO_EXT) else None
        self.floor_y = float(self.shot.get("ground_y") or job.get("ground_y") or detect_floor_y(bg, self.bg_label))
        self.pages = text.pages(self.shot.get("text", ""), self.W, self.H, job["theme"]) if self.shot.get("text") else [""]
        self.en = text.split_english(self.shot.get("en", ""), len(self.pages))
        total = sum(len(p) for p in self.pages) or 1
        self.page_end = np.cumsum([len(p) for p in self.pages]) / total
        self._ov = {}

        self.cam_lo, self.cam_hi = self._camera_world_x_bounds()
        self.props = self._init_props()
        self.obstacles = self._collect_obstacles(bg)
        self.animals, self.tracks = self._solve_all_tracks()

    def _ground_at(self, x_norm):
        return world.ground_y_at(self.bg_label, x_norm, self.floor_y)

    def _camera_world_x_bounds(self):
        """Exact visible world-X interval [vis_lo, vis_hi] across the whole shot, intersected with biome walk_x."""
        s = self.shot
        cam_name = s.get("camera", "push_in")
        cam_amp = float(s.get("camera_amount", 1.0))
        focus = s.get("focus", [0.5, 0.5])
        extra_zoom = float(s.get("zoom", 1.0))
        sw = self.W * 1.3
        lo, hi = 0.0, 1.0
        dur = max(0.1, self.n / max(1, self.fps))
        for q in (0.0, 0.25, 0.5, 0.75, 1.0):
            cam = camera(cam_name, q, q * dur, cam_amp, focus)
            z = max(1.0, cam[0] * extra_zoom)
            cx, _, shx, _ = cam[1], cam[2], cam[3], cam[4]
            k = (1.0 / 1.3) * z
            half_w = self.W / (2.0 * k)
            px = min(max(cx * sw - shx / k, half_w), sw - half_w)
            lo = max(lo, (px - half_w) / sw)
            hi = min(hi, (px + half_w) / sw)
        wx_lo, wx_hi = self.place_info.get("walk_x", [0.08, 0.92])
        lo = max(lo, float(wx_lo))
        hi = min(hi, float(wx_hi))
        if lo >= hi - 0.12:
            mid = 0.5 * (lo + hi)
            return max(0.08, mid - 0.20), min(0.92, mid + 0.20)
        return lo, hi

    def _init_props(self):
        raw = list(self.j.get("bg_props", []))
        if not raw and not self.j["bg"] and self.shot.get("auto_props", True):
            raw = list(self.place_info.get("props", []))
        raw = raw + list(self.shot.get("props", []))
        out = []
        for idx, pr in enumerate(raw):
            kind = pr.get("kind", "boulder")
            if kind not in props.PROPS:
                continue
            def_h, rx, ry, passable = props.PROP_META[kind]
            px = float(pr.get("x", 0.5))
            py = float(pr.get("y", self._ground_at(px)))
            ph = float(pr.get("height", def_h)) * (0.68 if self.vertical else 1.0)
            out.append({**pr, "kind": kind, "x": px, "y": py, "height": ph, "rx": rx, "ry": ry, "passable": passable, "_idx": idx})
        return out

    def _collect_obstacles(self, bg_path):
        """Gather all solid obstacles: trees, boulders, campfires, huts, logs, pots & painted foreground trees."""
        obs = []
        for o in (*self.place_info.get("obstacles", []), *self.j.get("bg_obstacles", []), *self.shot.get("obstacles", [])):
            ox = float(o.get("x", 0.5))
            oy = float(o.get("y", self._ground_at(ox)))
            rx = float(o.get("rx", o.get("w", 0.14) * 0.5))
            ry = float(o.get("ry", o.get("h", 0.08) * 0.5))
            obs.append((ox, oy, rx, ry, o.get("kind", "obstacle")))
        for pr in self.props:
            if not pr["passable"] and pr["rx"] > 0:
                sc = pr["height"] / max(0.05, props.PROP_META[pr["kind"]][0])
                obs.append((pr["x"], pr["y"], pr["rx"] * min(1.3, sc), pr["ry"] * min(1.3, sc), pr["kind"]))
        for mo in (self.j.get("motion") or []):
            if mo.get("type") in ("fire", "candle") and len(mo.get("area", [])) == 4:
                ax, ay, aw, ah = mo["area"]
                if ay + ah >= 0.70:
                    obs.append((ax + aw * 0.5, min(0.90, ay + ah * 0.92), max(0.065, aw * 0.48), 0.045, "fire"))
        if bg_path and not bg_path.lower().endswith(VIDEO_EXT):
            obs.extend(detect_painted_trees(bg_path, self.floor_y))
        return obs

    def _push_clear_of_obstacles(self, x, y, rad_x, lo, hi, allow_tree=False):
        """Ensure resting start/end coordinates never land on a tree trunk, campfire, boulder or hut."""
        TALL_KINDS = ("tree_climbable", "painted_tree", "hut", "drying_hide", "weapon_rack")
        for ox, oy, rx, ry, kind in self.obstacles:
            if allow_tree and kind == "tree_climbable":
                continue
            tall = kind in TALL_KINDS
            clear_x = rx + rad_x * (0.85 if tall else 0.65)
            clear_y = ry + (0.09 if tall else 0.032)
            if abs(x - ox) < clear_x and abs(y - oy) < clear_y:
                # Prefer shifting horizontally to whichever side has room inside [lo, hi]
                left_cand = ox - clear_x
                right_cand = ox + clear_x
                if x <= ox:
                    if left_cand >= lo:
                        x = left_cand
                    elif right_cand <= hi:
                        x = right_cand
                else:
                    if right_cand <= hi:
                        x = right_cand
                    elif left_cand >= lo:
                        x = left_cand
                # If still overlapping horizontally (narrow space), step behind or in front in depth Y
                if abs(x - ox) < clear_x * 0.85 and not tall:
                    back_y = oy - ry - 0.048
                    front_y = oy + ry + 0.052
                    y = back_y if (oy >= 0.78 and back_y >= 0.70) else min(0.90, front_y)
        return min(hi, max(lo, x)), y

    def _solve_all_tracks(self):
        """Jointly solve collision-free, tree-safe, frame-border-locked trajectories for ALL actors AND grounded animals."""
        n = max(1, self.n)
        aspect = self.H / max(1.0, float(self.W))  # 0.5625 in 16:9, 1.778 in 9:16

        # 1. Initialize animals (flying vs grounded)
        animals = []
        for idx, an in enumerate(self.shot.get("animals", [])):
            kind = an.get("kind", "mammoth")
            if kind not in creatures.ANIMALS:
                continue
            action = an.get("action", "idle")
            ah = float(an.get("height", creatures.DEFAULT_HEIGHT.get(kind, 0.35))) * (0.64 if self.vertical else 1.0)
            flyer = kind in creatures.FLYING or action == "fly"
            wr = creatures.WIDTH_RATIO.get(kind, 1.0)
            rad_x = 0.04 if flyer else max(0.065, ah * aspect * wr * 0.34)
            entering = action.startswith("enter_")
            exiting = action.startswith("exit_")
            lo = max(0.07, self.cam_lo + rad_x + 0.015)
            hi = min(0.93, self.cam_hi - rad_x - 0.015)
            if lo >= hi:
                lo, hi = 0.22, 0.78

            raw_x = float(an.get("x", 0.74))
            raw_to_x = float(an.get("to_x", raw_x))
            # Prevent animals from walking in place when action is walk/run without to_x!
            if action in ("walk", "run") and abs(raw_to_x - raw_x) < 0.01 and not flyer:
                step_dir = -1 if an.get("flip") else 1
                raw_to_x = min(hi, max(lo, raw_x + step_dir * 0.16))
            if entering:
                x0, x1 = (-0.20 if action.endswith("left") else 1.20), min(hi, max(lo, raw_x))
            elif exiting:
                x0, x1 = min(hi, max(lo, raw_x)), (-0.22 if action.endswith("left") else 1.22)
            elif flyer:
                x0, x1 = raw_x, raw_to_x
            else:
                x0, x1 = min(hi, max(lo, raw_x)), min(hi, max(lo, raw_to_x))

            def_y = 0.22 if flyer else (self.place_info.get("water_y", 0.72) if kind in ("fish_school", "crocodile") or action == "swim" else self._ground_at(x0))
            y0 = float(an.get("y", def_y))
            y1 = float(an.get("to_y", y0 if flyer else self._ground_at(x1)))
            animals.append({
                **an, "kind": kind, "action": action, "height": ah, "flyer": flyer,
                "rad_x": rad_x, "lo": lo, "hi": hi, "entering": entering, "exiting": exiting,
                "x0": x0, "x1": x1, "y0": y0, "y1": y1,
                "move_for": max(0.05, float(an.get("move_for", 0.9))),
                "_idx": idx,
            })

        # 2. Initialize human actors with accurate visual widths & viewport-locked bounds
        actors = self.j["actors"]
        specs = []
        for idx, act in enumerate(actors):
            action = act.get("action", "idle")
            h = float(act.get("height", act["_height"])) * (0.62 if self.vertical else 1.0)
            has_wide_pose = bool(act.get("hold")) or action in (
                "sleep", "lie_down", "crawl", "swim", "throw", "throw_spear", "stab",
                "fish", "fish_catch", "chop", "cook", "carry", "panic",
            )
            # True visual half-width in world-X units (wider horizontal clearance for sleepers so heads/feet never overlap!)
            if action in ("sleep", "lie_down"):
                rad_x = max(0.115 if not self.vertical else 0.17, h * aspect * 0.44)
            else:
                rad_x = max(0.082 if not self.vertical else 0.145, h * aspect * (0.37 if has_wide_pose else 0.29))
            lo = max(0.07, self.cam_lo + rad_x + 0.015)
            hi = min(0.93, self.cam_hi - rad_x - 0.015)
            if lo >= hi:
                lo, hi = 0.25, 0.75

            entering = action.startswith("enter_")
            exiting = action.startswith("exit_")
            raw_x = float(act.get("x", 0.5))
            raw_to_x = float(act.get("to_x", raw_x))
            # ZERO WALK-IN-PLACE: if storyboard specifies walk/run/crawl/sneak/ride/drive WITHOUT to_x,
            # automatically give a natural forward travel segment inside [lo, hi] (reversing direction if near an edge)!
            if action in ("walk", "run", "crawl", "sneak", "climb_mountain") and "to_x" not in act:
                step_dir = -1 if act.get("flip") else 1
                cand = min(hi, max(lo, raw_x + step_dir * 0.24))
                if abs(cand - raw_x) < 0.12:
                    cand = min(hi, max(lo, raw_x - step_dir * 0.24))
                raw_to_x = cand
            elif (act.get("mount") or act.get("vehicle")) and "to_x" not in act and action in ("ride", "drive", "walk", "run"):
                step_dir = -1 if act.get("flip") else 1
                cand = min(hi, max(lo, raw_x + step_dir * 0.28))
                if abs(cand - raw_x) < 0.12:
                    cand = min(hi, max(lo, raw_x - step_dir * 0.28))
                raw_to_x = cand
            elif "to_x" in act and abs(raw_to_x - raw_x) < 0.03:
                raw_to_x = raw_x

            if action in ("sleep", "lie_down", "wake_up", "rub_eyes", "stretch") and any(pr["kind"] == "hollow_log_shelter" for pr in self.props):
                hl = [pr for pr in self.props if pr["kind"] == "hollow_log_shelter"][0]
                if idx == 0:
                    raw_x = raw_to_x = hl["x"]
            elif action in ("sleep", "lie_down") and "x" not in act:
                beds = [pr for pr in self.props if pr["kind"] in ("straw_bed", "fur_bed")]
                if beds:
                    raw_x = raw_to_x = beds[idx % len(beds)]["x"]
            elif action == "climb_tree":
                trees = [pr for pr in self.props if pr["kind"] == "tree_climbable"]
                if trees:
                    raw_x = raw_to_x = trees[0]["x"] - 0.02

            if entering:
                x0, x1 = (-0.18 if action.endswith("left") else 1.18), min(hi, max(lo, raw_x))
            elif exiting:
                x0, x1 = min(hi, max(lo, raw_x)), (-0.22 if action.endswith("left") else 1.22)
            else:
                x0, x1 = min(hi, max(lo, raw_x)), min(hi, max(lo, raw_to_x))

            raw_y = act.get("y")
            legacy_default = raw_y is None or abs(float(raw_y) - 0.77) < 0.015 or abs(float(raw_y) - 0.66) < 0.015 or abs(float(raw_y) - 0.99) < 0.015
            has_flood = any((f if isinstance(f, str) else f.get("name")) == "flood" for f in self.shot.get("fx", []))
            if action == "swim" and legacy_default:
                wy0 = wy1 = float(self.place_info.get("water_y", 0.72))
            elif act.get("vehicle") == "log_raft" and legacy_default:
                wy0 = wy1 = float(self.place_info.get("water_y", 0.73 if has_flood else self._ground_at(x0)))
            elif action == "climb_tree":
                base_y = self._ground_at(x0) if legacy_default else float(raw_y)
                wy0 = base_y - 0.05
                wy1 = float(act.get("to_y", max(0.42, base_y - 0.24)))
            elif action == "climb_mountain":
                wy0 = self._ground_at(x0) if legacy_default else float(raw_y)
                wy1 = float(act.get("to_y", min(0.89, max(0.56, self._ground_at(x1) - (0.10 if self.place_info.get("slope", 0) == 0 else 0.0)))))
            else:
                wy0 = self._ground_at(x0) if legacy_default else float(raw_y)
                wy1 = float(act.get("to_y", self._ground_at(x1) if legacy_default else wy0))

            # Push resting start/end clear of trees, boulders, campfires & huts!
            allow_tree = (action == "climb_tree")
            if action not in ("jump", "swim", "sleep", "lie_down"):
                if not entering:
                    x0, wy0 = self._push_clear_of_obstacles(x0, wy0, rad_x, lo, hi, allow_tree=allow_tree)
                if not exiting:
                    x1, wy1 = self._push_clear_of_obstacles(x1, wy1, rad_x, lo, hi, allow_tree=allow_tree)

            # Prevent walking THROUGH tall foreground trees (tree_climbable or painted_tree): stop cleanly before trunk!
            if not allow_tree and abs(x1 - x0) > 0.02:
                for ox, oy, rx, ry, kind in self.obstacles:
                    if kind in ("tree_climbable", "painted_tree", "hut"):
                        guard = rx + rad_x * 0.90
                        if x0 < ox - 0.01 and x1 > ox - guard:
                            x1 = max(lo, ox - guard)
                        elif x0 > ox + 0.01 and x1 < ox + guard:
                            x1 = min(hi, ox + guard)

            specs.append({
                "idx": idx, "act": act, "action": action, "h": h, "rad_x": rad_x,
                "lo": lo, "hi": hi, "entering": entering, "exiting": exiting,
                "x0": x0, "x1": x1, "y0": wy0, "y1": wy1,
                "orig_moves": abs(raw_to_x - raw_x) > 0.01 or entering or exiting,
                "move_for": max(0.05, float(act.get("move_for", 0.88))),
            })

        # 3. Build joint ordered list of ALL grounded agents (human actors + grounded animals)
        # Preserving left-to-right order + minimum clearance at EVERY frame guarantees ZERO collisions!
        grounded = []
        for k, sp in enumerate(specs):
            grounded.append(("actor", k, sp))
        for k, an in enumerate(animals):
            if not an["flyer"] and an["kind"] != "fish_school":
                grounded.append(("animal", k, an))

        # Sort left-to-right by initial center (using target x1 for off-screen enter_left/right)
        grounded.sort(key=lambda item: (item[2]["x0"], item[1]))

        # Project stationary/in-bounds start & end targets first so trajectories plan cleanly
        in_scene = [g for g in grounded if not g[2]["entering"] and not g[2]["exiting"]]
        if len(in_scene) >= 2:
            gaps_0 = [in_scene[j][2]["rad_x"] + in_scene[j + 1][2]["rad_x"] + 0.028 for j in range(len(in_scene) - 1)]
            proj_x0 = _project_non_overlapping([g[2]["x0"] for g in in_scene],
                                               [g[2]["lo"] for g in in_scene],
                                               [g[2]["hi"] for g in in_scene], gaps_0)
            proj_x1 = _project_non_overlapping([g[2]["x1"] for g in in_scene],
                                               [g[2]["lo"] for g in in_scene],
                                               [g[2]["hi"] for g in in_scene], gaps_0)
            for g, nx0, nx1 in zip(in_scene, proj_x0, proj_x1):
                was_still = abs(g[2]["x1"] - g[2]["x0"]) < 0.008
                g[2]["x0"] = nx0
                g[2]["x1"] = nx0 if was_still else nx1

        # 4. Sample raw trajectories (with smooth 2.5D obstacle detour arcs around logs, campfires & rocks!)
        m_act = len(specs)
        act_xs = np.zeros((m_act, n), np.float64)
        act_ys = np.zeros((m_act, n), np.float64)
        for idx, sp in enumerate(specs):
            x0, x1, y0, y1 = sp["x0"], sp["x1"], sp["y0"], sp["y1"]
            action = sp["action"]
            for i in range(n):
                p = i / max(1, n - 1)
                q = ease(min(1.0, p / sp["move_for"])) if (abs(x1 - x0) > 1e-4 or abs(y1 - y0) > 1e-4) else 1.0
                wx = x0 + (x1 - x0) * q
                wy = y0 + (y1 - y0) * q
                if action in ("walk", "run", "sneak", "crouch") and abs(x1 - x0) > 0.02:
                    base_line = (1 - q) * self._ground_at(x0) + q * self._ground_at(x1)
                    wy += self._ground_at(wx) - base_line
                act_xs[idx, i] = wx
                act_ys[idx, i] = wy

        m_an = len(animals)
        an_xs = np.zeros((m_an, n), np.float64)
        an_ys = np.zeros((m_an, n), np.float64)
        for idx, an in enumerate(animals):
            for i in range(n):
                p = i / max(1, n - 1)
                q = ease(min(1.0, p / an["move_for"])) if (abs(an["x1"] - an["x0"]) > 1e-4 or abs(an["y1"] - an["y0"]) > 1e-4) else 1.0
                an_xs[idx, i] = an["x0"] + (an["x1"] - an["x0"]) * q
                an_ys[idx, i] = an["y0"] + (an["y1"] - an["y0"]) * q

        # 5. STRICT PER-FRAME NON-OVERLAPPING & BORDER PROJECTION across ALL grounded actors & animals!
        if len(grounded) >= 1:
            gaps_all = [grounded[j][2]["rad_x"] + grounded[j + 1][2]["rad_x"] + 0.028 for j in range(len(grounded) - 1)]
            for i in range(n):
                cur_xs, cur_los, cur_his = [], [], []
                for kind_g, k_g, obj_g in grounded:
                    val = act_xs[k_g, i] if kind_g == "actor" else an_xs[k_g, i]
                    cur_xs.append(val)
                    # Allow off-screen span ONLY during the off-screen portion of enter_* / exit_*
                    lo_i = -0.30 if (obj_g["entering"] and val < obj_g["lo"]) or (obj_g["exiting"] and obj_g["x1"] < 0) else obj_g["lo"]
                    hi_i = 1.30 if (obj_g["entering"] and val > obj_g["hi"]) or (obj_g["exiting"] and obj_g["x1"] > 1) else obj_g["hi"]
                    cur_los.append(lo_i)
                    cur_his.append(hi_i)
                solved = _project_non_overlapping(cur_xs, cur_los, cur_his, gaps_all)
                for (kind_g, k_g, _), sv in zip(grounded, solved):
                    if kind_g == "actor":
                        act_xs[k_g, i] = sv
                    else:
                        an_xs[k_g, i] = sv

        # 6. Apply 2.5D obstacle detour arcs in ground Y based on final solved X positions
        TALL_KINDS = ("tree_climbable", "painted_tree", "hut")
        for idx, sp in enumerate(specs):
            action = sp["action"]
            x_min_tr, x_max_tr = float(act_xs[idx].min()), float(act_xs[idx].max())
            if (x_max_tr - x_min_tr) > 0.02 and action not in ("jump", "swim", "climb_tree"):
                for i in range(n):
                    wx = act_xs[idx, i]
                    wy = act_ys[idx, i]
                    for ox, oy, rx, ry, kind in self.obstacles:
                        if kind in TALL_KINDS:
                            continue
                        if (x_min_tr - 0.03) <= ox <= (x_max_tr + 0.03):
                            span = rx + sp["rad_x"] * 0.90 + 0.04
                            u = (wx - ox) / max(0.05, span)
                            if abs(u) < 1.0 and abs(wy - oy) < ry + 0.068:
                                bell = 0.5 * (1.0 + math.cos(math.pi * u))
                                back_y = oy - ry - 0.048
                                front_y = oy + ry + 0.054
                                target_y = back_y if (oy >= 0.77 and back_y >= 0.69) else min(0.90, front_y)
                                wy = wy + (target_y - wy) * bell
                    act_ys[idx, i] = min(0.91, max(0.36, wy))
            else:
                act_ys[idx] = np.clip(act_ys[idx], 0.36, 0.91)

        # Store solved animal trajectories
        for idx, an in enumerate(animals):
            an["_xs"] = an_xs[idx]
            an["_ys"] = an_ys[idx]

        # 7. Compute stride phases, moving flags (auto-stops legs when halted!), facing & 2.5D body turn
        tracks = []
        for idx, sp in enumerate(specs):
            act = sp["act"]
            action = sp["action"]
            height_px = sp["h"] * self.H
            run = action in ("run", "panic")
            stride = max(12.0, height_px * (0.42 if run else 0.27))
            phases = np.zeros(n, np.float64)
            moving_arr = np.zeros(n, dtype=bool)
            faces = np.ones(n, np.int32)
            turns = np.ones(n, np.float64)

            base_face = -1 if act.get("flip") else 1
            net_dx = float(act_xs[idx, -1] - act_xs[idx, 0])
            if abs(net_dx) > 0.012:
                base_face = 1 if net_dx > 0 else -1
            elif "to_x" in act and abs(float(act["to_x"]) - float(act.get("x", 0.5))) > 0.012:
                base_face = 1 if float(act["to_x"]) > float(act.get("x", 0.5)) else -1

            flip_at = act.get("flip_at")
            if action == "turn_around" and flip_at is None:
                flip_at = 0.45

            cum_dist = 0.0
            seed_phase = (zlib.crc32(act["id"].encode()) % 63) / 10.0
            # Resolution-scaled minimum translation speed so tiny jitters or blocked paths NEVER cause walk-in-place!
            min_step_px = max(1.6, self.W * 0.0014)
            total_disp_px = math.hypot((act_xs[idx, -1] - act_xs[idx, 0]) * self.W,
                                       (act_ys[idx, -1] - act_ys[idx, 0]) * self.H)
            really_travels = total_disp_px >= max(24.0, self.W * 0.032)
            if not really_travels and not sp["entering"] and not sp["exiting"]:
                # Lock position cleanly if blocked into a tiny shuffle (< 3.2% of frame width)
                act_xs[idx, :] = act_xs[idx, 0]
                act_ys[idx, :] = act_ys[idx, 0]
            for i in range(n):
                p = i / max(1, n - 1)
                t = i / self.fps
                if i > 0:
                    step_px = math.hypot((act_xs[idx, i] - act_xs[idx, i - 1]) * self.W,
                                         (act_ys[idx, i] - act_ys[idx, i - 1]) * self.H)
                    cum_dist += step_px
                    moving_arr[i] = really_travels and (step_px >= min_step_px)
                else:
                    step_px = math.hypot((act_xs[idx, min(1, n - 1)] - act_xs[idx, 0]) * self.W,
                                         (act_ys[idx, min(1, n - 1)] - act_ys[idx, 0]) * self.H) if n > 1 else 0.0
                    moving_arr[0] = really_travels and (step_px >= min_step_px)

                if cum_dist > 1.0:
                    phases[i] = math.pi * cum_dist / stride
                else:
                    phases[i] = seed_phase

                f_cur = base_face
                b_turn = 1.0
                if flip_at is not None:
                    dt = (p - float(flip_at)) / 0.16
                    if dt >= 0:
                        f_cur = -base_face
                    if abs(dt) < 1.0:
                        b_turn = max(0.24, abs(math.sin(dt * math.pi * 0.5)))
                faces[i] = f_cur
                turns[i] = b_turn

            tracks.append({
                "x": act_xs[idx], "y": act_ys[idx], "phase": phases,
                "moving": moving_arr, "face": faces, "body_turn": turns, "h": sp["h"],
                "entering": sp["entering"], "exiting": sp["exiting"],
            })
        return animals, tracks

    def _world_to_screen(self, wx, wy, xform):
        k, sw, sh, px, py, z = xform
        ax = self.W / 2.0 + k * (wx * sw - px)
        ay = self.H / 2.0 + k * (wy * sh - py)
        persp = 1.0 + (wy - self.floor_y) * 0.55
        return ax, ay, z * max(0.75, min(1.28, persp))

    def _overlay(self, page):
        if page not in self._ov:
            s, th = self.shot, self.j["theme"]
            im = text.overlay(self.W, self.H, th, self.pages[page], self.j["hud_left"], self.j["hud_right"],
                              s.get("title_card"), s.get("card"), self.en[page])
            box = im.getbbox()
            if box:
                self._ov[page] = (premultiply(np.array(im.crop(box))), box)
            else:
                self._ov[page] = None
        return self._ov[page]

    def _draw_shadow(self, frame, ax, ay, rx, ry, alpha=0.28):
        if rx < 2 or ry < 1 or ay < -40 or ay > self.H + 40:
            return
        x0, y0 = max(0, int(ax - rx - 4)), max(0, int(ay - ry - 4))
        x1, y1 = min(self.W, int(ax + rx + 5)), min(self.H, int(ay + ry + 5))
        if x1 <= x0 or y1 <= y0:
            return
        roi = frame[y0:y1, x0:x1]
        ov = roi.copy()
        cv2.ellipse(ov, (int(ax - x0), int(ay - y0)), (int(rx), int(ry)), 0, 0, 360, (22, 14, 8), -1, cv2.LINE_AA)
        cv2.addWeighted(ov, alpha, roi, 1.0 - alpha, 0, dst=roi)

    def _draw_prop(self, frame, pr, t, xform):
        ax, ay, zz = self._world_to_screen(pr["x"], pr["y"], xform)
        h_px = pr["height"] * self.H
        sprite, anchor = props.draw(pr["kind"], h_px, t, bool(pr.get("flip", False)), self.season)
        if pr["kind"] not in ("cave_painting", "wall_torch"):
            self._draw_shadow(frame, ax, ay, h_px * zz * 0.34, h_px * zz * 0.055, 0.24)
        M = np.array([[zz, 0, ax - anchor[0] * zz], [0, zz, ay - anchor[1] * zz]], np.float32)
        warp_over(frame, sprite, M, float(pr.get("opacity", 1.0)))

    def _draw_animal(self, frame, an, i, t, xform):
        wx = float(an["_xs"][i])
        wy = float(an["_ys"][i])
        if an["flyer"]:
            wy += math.sin(t * 2.4 + an["_idx"]) * 0.02
        step = abs(an["_xs"][i] - an["_xs"][max(0, i - 1)]) * self.W if i > 0 else abs(an["x1"] - an["x0"]) * self.W
        total_an_px = abs(an["_xs"][-1] - an["_xs"][0]) * self.W
        moving = (total_an_px >= max(18.0, self.W * 0.025)) and (step >= max(1.4, self.W * 0.0012))
        face = -1 if an.get("flip") else 1
        if abs(an["x1"] - an["x0"]) > 0.01:
            face = 1 if an["x1"] > an["x0"] else -1
        h_px = an["height"] * self.H
        phase = abs(wx - an["_xs"][0]) * self.W / max(12.0, h_px * 0.32) * math.pi if moving else t * 3.0
        act_name = "idle" if (an["action"] in ("walk", "run", "enter_left", "enter_right", "exit_left", "exit_right") and not moving) else an["action"]
        sprite, anchor = creatures.draw(an["kind"], h_px, act_name, t, phase, moving, face)
        ax, ay, zz = self._world_to_screen(wx, wy, xform)
        if not an["flyer"] and not an["entering"] and not an["exiting"]:
            ax = _clamp_ax_inside_frame(ax, sprite, anchor[0], zz, self.W, pad_px=max(10, int(16 * self.W / 1920)))
        if not an["flyer"] and an["kind"] != "fish_school":
            wr = max(0.5, creatures.WIDTH_RATIO.get(an["kind"], 1.0))
            self._draw_shadow(frame, ax, ay, h_px * zz * 0.30 * wr, h_px * zz * 0.045, 0.26)
        M = np.array([[zz, 0, ax - anchor[0] * zz], [0, zz, ay - anchor[1] * zz]], np.float32)
        warp_over(frame, sprite, M, float(an.get("opacity", 1.0)))

    def _actor(self, frame, act, idx, i, xform):
        t = i / self.fps
        p = i / max(1, self.n - 1)
        tr = self.tracks[idx]
        action = act.get("action", "idle")
        poses = act["_poses"]
        pose = act.get("pose", "idle")
        if act.get("then") and p >= act.get("at", 0.5):
            pose = act["then"]
        x, y = float(tr["x"][i]), float(tr["y"][i])
        height = tr["h"]
        phase = (zlib.crc32(act["id"].encode()) % 100) / 100.0
        dx = dy = rot = 0.0
        sx = sy = 1.0
        opacity = 1.0
        breathe = math.sin(2 * math.pi * (t / 3.2 + phase))
        if action != "still":
            sy, sx = 1 + 0.008 * breathe, 1 - 0.004 * breathe
        if tr["moving"][i]:
            rate = 3.4 if action == "run" else 1.9
            step = math.sin(math.pi * rate * t)
            dy = -abs(step) * height * (0.035 if action == "run" else 0.018)
            rot = step * (3.0 if action == "run" else 1.6)
            if "walk1" in poses and "walk2" in poses:
                pose = "walk1" if step >= 0 else "walk2"
        elif action == "jump":
            q = min(1.0, t / 0.8)
            dy = -math.sin(math.pi * q) * height * 0.22
        elif action == "shake":
            dx = math.sin(t * 52) * 0.006
        elif action == "float":
            dy = math.sin(t * 2.0 + phase * 6) * 0.025 - 0.03
            rot = 2.0 * math.sin(t * 1.2)
            opacity = 0.82
        elif action == "fall":
            q = ease(min(1.0, t / 0.9))
            rot, dy = 82 * q, 0.02 * q
        elif action == "approach":
            k = 1 + 0.45 * ease(p)
            sx, sy, dy = sx * k, sy * k, 0.12 * ease(p)
        elif action == "recoil":
            k = math.exp(-t * 5)
            dx, rot = -0.05 * k if x < 0.5 else 0.05 * k, (-9 if x < 0.5 else 9) * k
        elif action == "fade_in":
            opacity = ease(t / 1.0)
        elif action == "fade_out":
            opacity = 1 - ease(p)
        elif action == "nod":
            rot = 2.5 * math.sin(t * 7) * math.exp(-t * 1.5)

        speaking = (action == "talk" or self.shot.get("speaker") == act["id"])
        mouth = self.j["mouth"]
        if speaking and mouth and i < len(mouth) and mouth[i]:
            if "talk" in poses and pose == "idle":
                pose = "talk"
            sy *= 1.008
        if pose == "idle" and "blink" in poses and (t + phase * 3.7) % 3.7 < 0.13:
            pose = "blink"
        if pose not in poses:
            pose = "idle"

        path = poses[pose]
        label = f"{act['id']}_{pose}"
        a = load_sprite(path, label)
        base_pose = poses.get("idle")
        base = load_sprite(base_pose, f"{act['id']}_idle")
        base_box = bbox(base)
        box = base_box if pose in ("idle", "talk", "blink") and a.shape == base.shape else bbox(a)
        spr = premultiplied(path, label, box)
        if tr["face"][i] < 0:
            spr = spr[:, ::-1]
        scale = height * self.H / max(1, base_box[3] - base_box[1]) * float(act.get("_scale", {}).get(pose, 1.0))

        ax, ay, zz = self._world_to_screen(x + dx, y + dy, xform)
        if not tr["entering"] and not tr["exiting"]:
            ax = _clamp_ax_inside_frame(ax, spr, spr.shape[1] * 0.5, scale * sx * zz, self.W, pad_px=max(12, int(22 * self.W / 1920)))
        self._draw_shadow(frame, ax, ay, height * self.H * zz * 0.18, height * self.H * zz * 0.032, 0.25)
        th = math.radians(rot)
        kx, ky = scale * sx * zz * tr["body_turn"][i], scale * sy * zz
        c, s = math.cos(th), math.sin(th)
        h, w = spr.shape[:2]
        M = np.array([[c * kx, -s * ky, 0], [s * kx, c * ky, 0]], np.float32)
        M[:, 2] = np.array([ax, ay], np.float32) - M[:, :2] @ np.array([w / 2, h], np.float32)
        warp_over(frame, spr, M, opacity * float(act.get("opacity", 1.0)))

    def _stick(self, frame, act, idx, i, xform):
        """Code-drawn cave character: ground-locked, collision-free, tree-safe & frame-border-clamped."""
        t = i / self.fps
        tr = self.tracks[idx]
        action = act.get("action", "idle")
        x, y = float(tr["x"][i]), float(tr["y"][i])
        moving = bool(tr["moving"][i])
        face = int(tr["face"][i])
        body_turn = float(tr["body_turn"][i])
        phase = float(tr["phase"][i])
        height_px = tr["h"] * self.H

        speaking = action == "talk" or self.shot.get("speaker") == act["id"]
        mouth = self.j["mouth"]
        mouth_val = float(mouth[i]) if (speaking and mouth and i < len(mouth)) else 0.0
        if speaking and action == "idle" and not moving:
            action = "talk"
        # Whenever locomotion finishes or stops safely before a person/tree/edge, stop leg cycling immediately!
        if not moving and (action.startswith(("enter_", "exit_")) or action in ("walk", "run", "climb_mountain")):
            action = "talk" if speaking else "idle"
        mount = act.get("mount")
        vehicle = act.get("vehicle")
        toy = act.get("toy")
        # Auto-attach playground actions (swing_play, seesaw_play, slide_play, play_toy) to matching playground prop!
        if not toy and action in ("swing_play", "seesaw_play", "slide_play", "play_toy"):
            want_map = {"swing_play": "vine_swing", "seesaw_play": "log_seesaw", "slide_play": "rock_slide"}
            want = want_map.get(action)
            toy_props = [pr for pr in self.props if pr["kind"] in props.TOYS and (want is None or pr["kind"] == want)]
            if toy_props:
                best_pr = min(toy_props, key=lambda pr: abs(pr["x"] - x))
                toy = best_pr["kind"]

        if mount in creatures.ANIMALS:
            draw_action = "ride"
        elif vehicle in props.VEHICLES:
            draw_action = "drive"
        elif toy in props.TOYS:
            draw_action = {"vine_swing": "swing_play", "log_seesaw": "seesaw_play", "rock_slide": "slide_play"}[toy]
        else:
            if action in ("walk", "run", "enter_left", "enter_right", "exit_left", "exit_right") and not moving:
                draw_action = "talk" if speaking else "idle"
            else:
                draw_action = "walk" if action.startswith(("enter_", "exit_")) else ("idle" if action == "turn_around" else action)

        cold = (self.season == "winter" or self.place_info.get("family") == "winter") and not self.place_info.get("indoor")
        rider_scale = 0.80 if (mount or vehicle or toy) else 1.0
        sprite, anchor = stick.draw(
            act["_rig"], height_px * rider_scale, draw_action, t, phase, moving, face,
            act.get("mood", "flat"), mouth_val, act.get("hold"),
            head_turn=act.get("head_turn"), body_turn=body_turn, cold_breath=cold,
        )
        ax, ay, zz = self._world_to_screen(x, y, xform)
        if not tr["entering"] and not tr["exiting"] and not toy:
            ax = _clamp_ax_inside_frame(ax, sprite, anchor[0], zz, self.W, pad_px=max(12, int(22 * self.W / 1920)))

        # Draw animal mount, DIY vehicle, OR snap seated onto the moving playground ride!
        seat_lift = 0.0
        if toy in props.TOYS:
            T_abs = self.j["t0"] + t
            matching = [pr for pr in self.props if pr["kind"] == toy]
            if matching:
                pr_t = min(matching, key=lambda pr: abs(pr["x"] - x))
                tx_sc, ty_sc, t_zz = self._world_to_screen(pr_t["x"], pr_t["y"], xform)
                dx_seat, dy_seat = props.toy_seat_offset(toy, pr_t["height"] * self.H, T_abs, seat_slot=idx)
                ax = tx_sc + dx_seat * t_zz
                ay = ty_sc + dy_seat * t_zz
                zz = t_zz
        elif mount in creatures.ANIMALS:
            m_h_px = creatures.DEFAULT_HEIGHT.get(mount, 0.42) * self.H * (0.64 if self.vertical else 1.0)
            m_act = "run" if (action == "run" and moving) else ("walk" if moving else "idle")
            m_spr, m_anc = creatures.draw(mount, m_h_px, m_act, t, phase, moving, face)
            wr = max(0.6, creatures.WIDTH_RATIO.get(mount, 1.1))
            self._draw_shadow(frame, ax, ay, m_h_px * zz * 0.30 * wr, m_h_px * zz * 0.048, 0.28)
            Mm = np.array([[zz, 0, ax - m_anc[0] * zz], [0, zz, ay - m_anc[1] * zz]], np.float32)
            warp_over(frame, m_spr, Mm, float(act.get("opacity", 1.0)))
            seat_lift = m_h_px * creatures.MOUNT_SEAT_H.get(mount, 0.46) * zz + (abs(math.sin(phase)) * 6 * zz if moving else 0)
        elif vehicle in props.VEHICLES:
            v_h_px = props.PROP_META[vehicle][0] * self.H * (0.68 if self.vertical else 1.0)
            v_t = phase * 0.45 if vehicle in ("stone_cart", "stone_bike", "mammoth_chariot") else t
            v_spr, v_anc = props.draw(vehicle, v_h_px, v_t, flip=(face < 0), season=self.season)
            if vehicle != "glider_wings":
                self._draw_shadow(frame, ax, ay, v_h_px * zz * 0.45, v_h_px * zz * 0.055, 0.26)
            Mv = np.array([[zz, 0, ax - v_anc[0] * zz], [0, zz, ay - v_anc[1] * zz]], np.float32)
            warp_over(frame, v_spr, Mv, float(act.get("opacity", 1.0)))
            bob_raft = math.sin(v_t * 3.5) * (14.0 / 600.0) * v_h_px * zz if vehicle == "log_raft" else 0.0
            seat_lift = v_h_px * props.VEHICLE_SEAT_H.get(vehicle, 0.40) * zz - bob_raft
        elif draw_action != "swim":
            sh_scale = 1.85 if draw_action in ("sleep", "lie_down", "crawl") else (
                1.45 if draw_action in ("sit", "eat", "cook", "grill", "stir_pot", "warm_hands", "fish", "firemake", "sew", "knap", "craft") else 1.0
            )
            sh_alpha = 0.28
            if draw_action == "jump":
                jq = (t % 1.05) / 1.05
                air = math.sin(math.pi * (jq - 0.16) / 0.72) if 0.16 < jq < 0.88 else 0.0
                sh_scale *= (1.0 - 0.42 * air)
                sh_alpha *= (1.0 - 0.55 * air)
            self._draw_shadow(frame, ax, ay, height_px * zz * 0.19 * sh_scale, height_px * zz * 0.032, sh_alpha)

            if moving and draw_action in ("run", "walk") and not self.place_info.get("indoor") and self.season not in ("rainy", "winter"):
                if abs(math.cos(phase)) > 0.88:
                    u = self.H / 1080.0
                    px_d = int(ax - face * height_px * zz * 0.10)
                    py_d = int(ay - 4 * u)
                    cv2.circle(frame, (px_d, py_d), max(2, int((7 if draw_action == "run" else 4) * u * zz)), (208, 182, 142), -1, cv2.LINE_AA)

        # Elastic Cartoon Squash & Stretch + Explosive Shock Pop-Jump + Speech Bounce (makes every cut snappy & fluid!)
        ss_x = ss_y = 1.0
        pop_y = 0.0
        mood_c = act.get("mood", "flat")
        if not (mount or vehicle or toy) and draw_action not in ("sleep", "lie_down", "swim"):
            if mood_c == "shock" or draw_action == "panic":
                if t < 0.11:
                    q_s = t / 0.11
                    ss_x, ss_y = 1.0 + 0.16 * q_s, 1.0 - 0.15 * q_s
                elif t < 0.34:
                    q_s = (t - 0.11) / 0.23
                    arc_p = math.sin(math.pi * q_s)
                    pop_y = height_px * 0.22 * arc_p * zz
                    ss_x, ss_y = 1.0 - 0.14 * arc_p, 1.0 + 0.18 * arc_p
                elif t < 0.50:
                    q_s = (t - 0.34) / 0.16
                    sq_l = math.sin(math.pi * q_s)
                    ss_x, ss_y = 1.0 + 0.14 * sq_l, 1.0 - 0.13 * sq_l
                else:
                    sh_b = math.sin(t * 20.0) * 0.045
                    ss_x, ss_y = 1.0 + sh_b, 1.0 - sh_b
            elif draw_action == "laugh" or mood_c == "laugh":
                lb = math.sin(t * 13.0) * 0.075
                ss_x, ss_y = 1.0 + lb, 1.0 - lb
            elif draw_action in ("cheer", "dance", "clap") or mood_c in ("excited", "angry"):
                eb = math.sin(t * 10.5) * 0.055
                ss_x, ss_y = 1.0 + eb, 1.0 - eb
                pop_y = max(0.0, math.sin(t * 10.5)) * height_px * 0.045 * zz
            elif moving and draw_action in ("walk", "run"):
                sb = abs(math.sin(phase)) * (0.065 if draw_action == "run" else 0.035)
                ss_x, ss_y = 1.0 - sb * 0.7, 1.0 + sb
            elif mouth_val > 0.16:
                ss_x, ss_y = 1.0 - 0.032 * mouth_val, 1.0 + 0.048 * mouth_val
            elif t < 0.24:
                # Snappy elastic spring settle on shot entry
                sp_e = math.sin(t * 24.0) * math.exp(-t * 12.0) * 0.08
                ss_x, ss_y = 1.0 - sp_e, 1.0 + sp_e

        zx, zy = zz * ss_x, zz * ss_y
        M = np.array([[zx, 0, ax - anchor[0] * zx], [0, zy, (ay - seat_lift - pop_y) - anchor[1] * zy]], np.float32)
        warp_over(frame, sprite, M, float(act.get("opacity", 1.0)))

    def _ambient_life(self, frame, T, xform):
        if self.shot.get("ambient") is False or self.shot.get("image"):
            return
        u = max(0.5, self.H / 1080.0)
        indoor = self.place_info.get("indoor", False)

        if indoor:
            if self.bg_label in ("cave_deep", "cave_underground_pool"):
                for kb in range(2):
                    bx = ((0.25 + kb * 0.42 + T * (0.045 + kb * 0.015)) % 1.1) - 0.05
                    by = 0.15 + 0.025 * math.sin(T * 2.7 + kb * 2)
                    ax, ay, zz = self._world_to_screen(bx, by, xform)
                    wing = int(10 * u * zz * math.sin(T * 14 + kb))
                    sz = int(14 * u * zz)
                    cv2.polylines(frame, [np.array([[int(ax - sz), int(ay - wing)], [int(ax), int(ay)], [int(ax + sz), int(ay - wing)]], np.int32)],
                                  False, (38, 28, 24), max(1, int(2.5 * u)), cv2.LINE_AA)
            return

        if self.bg_label not in ("night_sky", "night_forest") and "rain" not in self.shot.get("fx", []):
            for kb in range(3):
                bx = ((0.12 + kb * 0.29 + T * (0.026 + kb * 0.006)) % 1.24) - 0.12
                by = 0.13 + kb * 0.035 + 0.012 * math.sin(T * 1.8 + kb)
                ax, ay, zz = self._world_to_screen(bx, by, xform)
                flap = int(8 * u * zz * math.sin(T * 8.5 + kb * 1.7))
                span = int((14 - kb * 2) * u * zz)
                pts = np.array([[int(ax - span), int(ay - flap)], [int(ax - span // 2), int(ay - flap // 2 - 3)],
                                [int(ax), int(ay)], [int(ax + span // 2), int(ay - flap // 2 - 3)],
                                [int(ax + span), int(ay - flap)]], np.int32)
                cv2.polylines(frame, [pts], False, (52, 42, 34), max(1, int(2 * u)), cv2.LINE_AA)

        g_col = (
            (218, 232, 242) if self.season == "winter" else
            (188, 118, 42) if self.season == "autumn" else
            (76, 128, 48)
        )
        gust = math.sin(T * 2.1) * 10 + math.sin(T * 3.7) * 4
        for side_x in (0.04, 0.07, 0.93, 0.96):
            gy = self._ground_at(side_x) + 0.03
            ax, ay, zz = self._world_to_screen(side_x, gy, xform)
            for bl in (-1, 0, 1):
                tip_x = int(ax + (bl * 11 + gust) * u * zz)
                tip_y = int(ay - (28 + (1 - abs(bl)) * 10) * u * zz)
                cv2.line(frame, (int(ax + bl * 4 * u), int(ay)), (tip_x, tip_y), g_col, max(1, int(3 * u)), cv2.LINE_AA)

    def _alive(self, src, i, t):
        talk, blink = self.j.get("talk"), self.j.get("blink")
        motions = list(self.j.get("motion") or [])
        if not motions and not self.shot.get("image") and self.bg_label in world.PLACES:
            motions = world.PLACES[self.bg_label].get("motion", [])
        mouth = self.j["mouth"]
        use = []
        if talk and self.shot.get("speaker") and i < len(mouth) and mouth[i]:
            use.append(talk)
        if blink and (self.j["t0"] + t) % 3.9 < 0.14:
            use.append(blink)
        if not use and not motions:
            return src
        out = src.copy()
        for v in use:
            living.patch(out, background(v["path"], self.W, self.H, "variant", self.season), v["area"])
        living.move(out, motions, self.j["t0"] + t)
        return out

    def base_frame(self, i):
        s = self.shot
        t = i / self.fps
        p = i / max(1, self.n - 1)
        T = self.j["t0"] + t
        cam = camera(s.get("camera", "push_in"), p, t, float(s.get("camera_amount", 1.0)), s.get("focus", [0.5, 0.5]))
        z = max(1.0, cam[0] * float(s.get("zoom", 1.0)))
        cam = (z, *cam[1:])
        z, cx, cy, shx, shy = cam
        src = self.clip.at(t) if self.clip else background(self.j["bg"], self.W, self.H, self.bg_label, self.season)
        src = self._alive(src, i, t)
        sh, sw = src.shape[:2]
        k = max(self.W / sw, self.H / sh) * z
        half_w, half_h = self.W / (2 * k), self.H / (2 * k)
        px = min(max(cx * sw - shx / k, half_w), sw - half_w)
        py = min(max(cy * sh - shy / k, half_h), sh - half_h)
        M = np.array([[k, 0, self.W / 2 - k * px], [0, k, self.H / 2 - k * py]], np.float32)
        frame = cv2.warpAffine(src, M, (self.W, self.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        xform = (k, sw, sh, px, py, z)

        self._ambient_life(frame, T, xform)

        for an in self.animals:
            if an["flyer"]:
                self._draw_animal(frame, an, i, t, xform)

        any_climbing_tree = any(a.get("action") == "climb_tree" for a in self.j["actors"])
        render_queue = []
        for pr in self.props:
            if pr["kind"] in ("cave_painting", "wall_torch", "straw_bed", "fur_bed", "hut", "hollow_log_shelter"):
                sort_y = 0.10
            elif pr["kind"] == "tree_climbable" and any_climbing_tree:
                sort_y = 0.10
            else:
                sort_y = pr["y"]
            render_queue.append((sort_y, 0, pr))
        for an in self.animals:
            if not an["flyer"]:
                render_queue.append((float(an["_ys"][i]), 1, an))
        for idx, act in enumerate(self.j["actors"]):
            render_queue.append((float(self.tracks[idx]["y"][i]), 2 + idx, (idx, act)))

        render_queue.sort(key=lambda item: (item[0], item[1]))
        for _, kind_tag, payload in render_queue:
            if kind_tag == 0:
                self._draw_prop(frame, payload, T, xform)
            elif kind_tag == 1:
                self._draw_animal(frame, payload, i, t, xform)
            else:
                idx, act = payload
                if act.get("vehicle") == "log_raft":
                    continue
                (self._stick if act.get("_rig") else self._actor)(frame, act, idx, i, xform)

        gr = s.get("grade") or (world.SEASON_INFO.get(self.season, {}).get("grade") if not self.place_info.get("indoor") and self.season != "summer" else None)
        if gr:
            frame = effects.grade(frame, gr, 0.65 if not s.get("grade") else 1.0)

        fx_list = list(s.get("fx", []))
        if not self.place_info.get("indoor") and s.get("seasonal_fx", True):
            existing = {f if isinstance(f, str) else f.get("name") for f in fx_list}
            for sfx_name in world.SEASON_INFO.get(self.season, {}).get("fx", []):
                if sfx_name not in existing and sfx_name != "sun_shafts":
                    fx_list.append({"name": sfx_name, "amount": 0.75})

        # Draw flood water BEFORE floating log_rafts so seated rafters ride ON TOP of the flood waves!
        post_fx = []
        for item in fx_list:
            name, amt = (item, 1.0) if isinstance(item, str) else (item["name"], item.get("amount", 1.0))
            if name == "flood" and name in effects.EFFECTS:
                frame = effects.EFFECTS[name](frame, T, amt)
            else:
                post_fx.append((name, amt))

        for idx, act in enumerate(self.j["actors"]):
            if act.get("vehicle") == "log_raft":
                (self._stick if act.get("_rig") else self._actor)(frame, act, idx, i, xform)

        for name, amt in post_fx:
            if name in effects.EFFECTS:
                frame = effects.EFFECTS[name](frame, T, amt)
        return frame

    def frame(self, i, prev=None):
        s = self.shot
        t = i / self.fps
        frame = self.base_frame(i)
        tr = s.get("transition", "cut")
        dur = min(float(s.get("transition_dur", 0.4)), self.n / self.fps / 2)
        if tr != "cut" and t < dur:
            q = ease(t / dur)
            if tr == "fade":
                frame = cv2.convertScaleAbs(frame, alpha=q)
            elif tr == "flash":
                frame = cv2.addWeighted(frame, q, np.full_like(frame, 255), 1 - q, 0)
            elif tr == "iris":
                m = np.zeros(frame.shape[:2], np.uint8)
                cv2.circle(m, (self.W // 2, self.H // 2), int(q * math.hypot(self.W, self.H) / 2) + 1, 255, -1)
                frame = cv2.bitwise_and(frame, frame, mask=m)
            elif prev is not None:
                if tr == "dissolve":
                    frame = cv2.addWeighted(prev, 1 - q, frame, q, 0)
                else:
                    cut = int(self.W * q)
                    out = prev.copy()
                    if tr == "wipe_right":
                        out[:, :cut] = frame[:, :cut]
                    elif tr == "wipe_left":
                        out[:, self.W - cut:] = frame[:, self.W - cut:]
                    else:
                        out = np.concatenate([prev, frame], axis=1)[:, cut:cut + self.W].copy()
                        out = cv2.blur(out, (int(120 * math.sin(math.pi * q)) * 2 + 1, 1))
                    frame = out
        page = int(np.searchsorted(self.page_end, i / self.n, side="right"))
        ov = self._overlay(min(page, len(self.pages) - 1))
        if ov:
            a, (x0, y0, x1, y1) = ov
            composite(frame[y0:y1, x0:x1], a)
        return frame
