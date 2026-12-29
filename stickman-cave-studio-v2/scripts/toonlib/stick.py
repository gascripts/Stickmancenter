"""Code-drawn cave stickman engine (v4 — 'ไอ้ทุย' Complete Prehistoric World Edition):
- Protagonist 'ไอ้ทุย' (thui): spiky hair, red headband, light mustache, spotted ochre hide
- Family cast (wife, mom, dad, son, daughter, baby, grandpa/elder, grandma) & Rival/Other Tribes
  (chief, shaman, rival_chief, rival_warrior, forest_tribe, ice_tribe, trader) with warpaint, feathers & crowns
- Zero walk-in-place: legs ONLY cycle when `moving=True` (never moonwalks when stopped)
- 60+ actions: daily life, cooking, building houses, planting/farming, riding animals/carts, playing,
  jumping, combat (fight, punch, kick, block, duel, dodge, ko/dizzy), crawl, crouch, climb, swim, head/body turns
- 37 distinct prehistoric tools (hoe, seed_pouch, wheat, ladle, stone_axe, club, spear, bow, rod, brush, etc.)
"""
import math

import cv2
import numpy as np

ACTIONS = (
    # All 33 reference-sheet actions + aliases
    "eat", "drink", "sleep", "cook", "sit", "yawn",
    "stretch", "wash", "gather", "carry", "firemake", "sew",
    "chop", "throw", "throw_spear", "stab", "fish", "fish_catch", "dig", "knap", "craft",
    "paint", "paint_wall", "drum", "shoot", "shoot_bow", "cut", "point", "wave",
    "cheer", "jump", "panic", "think", "dance", "facepalm",
    "laugh", "cry", "cry_wipe", "hide",
    # Locomotion, terrain & head/body articulation
    "lie_down", "wake_up", "warm_hands", "swing_club", "hunt", "pull", "push",
    "crawl", "crouch", "sneak", "climb_mountain", "climb_tree", "swim",
    "shake_head", "turn_head", "look_back", "look_front", "turn_around",
    # Building, Farming, Cooking, Riding, Play & Combat
    "build", "hammer_house", "plant", "sow", "water_plant", "harvest", "hoe",
    "stir_pot", "grill", "ride", "drive", "play_toy", "swing_play", "seesaw_play", "slide_play",
    "fight", "punch", "kick", "block", "duel", "dodge", "ko", "dizzy",
    # 22 Expressive Natural Everyday & Cinematic Story Poses
    "hands_on_hips", "proud_pose", "arms_crossed", "hug", "comfort", "shiver", "cold",
    "shrug", "clap", "applaud", "bow", "wai", "trip", "fall",
    "paddle", "row", "wave_torch", "scare_beast", "lift", "carry_child", "carry_person", "piggyback",
    "reach", "wipe_sweat", "rub_eyes", "tiptoe", "peek", "present", "show_off",
    "whisper", "beg", "pray", "point_up", "look_up",
)

MOODS = (
    "flat", "happy", "smile", "excited", "laugh", "shock", "scared",
    "sad", "cry", "angry", "stress", "tired", "confused", "love", "disgust",
    "proud", "determined",
)

HAIRS = ("spiky", "long", "bun", "tuft", "bald", "messy")
MUSTACHES = ("none", "light", "stubble", "thin", "bushy")

HOLDS = (
    "club", "axe", "stone_axe", "hand_axe", "spear", "harpoon",
    "knife", "stone_knife", "stick", "branch", "wood", "hammer", "stone_hammer",
    "torch", "rod", "fishing_rod", "bow", "brush", "paint_brush",
    "basket", "bowl", "meat", "fish", "rock", "flint",
    "log", "firewood", "waterskin", "berries", "fruit",
    "shield", "bone", "glowing_stone", "horn",
    "hoe", "seed_pouch", "wheat", "ladle",
)
CUSTOM_HOLD_SPRITES = {}

INK = (35, 23, 16)
SKIN = (253, 251, 246)
BONE_COL = (241, 226, 192)
WOOD_COL = (138, 86, 44)
WOOD_DARK = (96, 58, 28)
STONE_COL = (146, 144, 138)
STONE_LIGHT = (182, 180, 174)
ROPE_COL = (196, 154, 96)
RED_BAND = (214, 46, 36)

PRESETS = {
    # Main Protagonist & Family (ครอบครัวไอ้ทุย)
    "thui": {"name": "ไอ้ทุย", "hair": "spiky", "headband": [214, 46, 36], "mustache": "light", "hide": [218, 136, 48]},
    "hero": {"name": "ไอ้ทุย", "hair": "spiky", "headband": [214, 46, 36], "mustache": "light", "hide": [218, 136, 48]},
    "woman": {"name": "เมียไอ้ทุย", "hair": "long", "hide": [224, 174, 82], "bone": True},
    "wife": {"name": "เมียไอ้ทุย", "hair": "long", "hide": [224, 174, 82], "bone": True},
    "man": {"name": "พรานหนุ่ม", "hair": "tuft", "mustache": "stubble", "hide": [132, 92, 58]},
    "dad": {"name": "พ่อไอ้ทุย", "hair": "messy", "mustache": "bushy", "hide": [116, 78, 48]},
    "mom": {"name": "แม่ไอ้ทุย", "hair": "bun", "bone": True, "hide": [196, 136, 86]},
    "elder": {"name": "ปู่ผู้เฒ่า", "hair": "bald", "beard": True, "mustache": "bushy", "hide": [138, 90, 54]},
    "grandpa": {"name": "ปู่ไอ้ทุย", "hair": "bald", "beard": True, "mustache": "bushy", "hide": [138, 90, 54]},
    "grandma": {"name": "ย่าไอ้ทุย", "hair": "bun", "hair_color": [212, 208, 202], "hide": [168, 128, 92]},
    "boy": {"name": "ลูกชายไอ้ทุย", "hair": "tuft", "hide": [126, 158, 108]},
    "son": {"name": "ลูกชายไอ้ทุย", "hair": "spiky", "headband": [214, 46, 36], "hide": [212, 146, 62]},
    "girl": {"name": "ลูกสาวไอ้ทุย", "hair": "bun", "hide": [216, 112, 98], "bone": True},
    "daughter": {"name": "ลูกสาวไอ้ทุย", "hair": "bun", "hide": [222, 126, 108], "bone": True},
    "baby": {"name": "เบบี้ไอ้ทุย", "hair": "tuft", "hide": [244, 224, 176]},
    # Other Prehistoric Tribes & Roles (ชนเผ่าอื่นๆ)
    "chief": {"name": "หัวหน้าเผ่า", "hair": "bun", "headband": [168, 42, 32], "feathers": True, "beard": True, "mustache": "thin", "necklace": True, "hide": [148, 54, 38]},
    "shaman": {"name": "หมอผีเผ่า", "hair": "messy", "horn_hat": True, "warpaint": [235, 230, 215], "beard": True, "necklace": True, "hide": [112, 68, 118]},
    "rival_chief": {"name": "หัวหน้าเผ่าคู่แข่ง", "hair": "spiky", "feathers": True, "warpaint": [52, 128, 196], "mustache": "thin", "necklace": True, "hide": [72, 104, 138]},
    "rival_warrior": {"name": "นักรบต่างเผ่า", "hair": "tuft", "headband": [46, 106, 168], "warpaint": [52, 128, 196], "hide": [84, 112, 132]},
    "forest_tribe": {"name": "ชนเผ่าป่า", "hair": "long", "leaf_crown": True, "warpaint": [76, 156, 64], "hide": [88, 146, 68]},
    "ice_tribe": {"name": "ชนเผ่าหิมะ", "hair": "messy", "headband": [186, 222, 242], "mustache": "bushy", "hide": [192, 206, 218]},
    "trader": {"name": "พ่อค้าต่างเผ่า", "hair": "bun", "headband": [214, 154, 42], "mustache": "thin", "necklace": True, "hide": [174, 112, 64]},
}

# Drawing space: x -700..700, y -1120 (top) .. +240 (below seat for dangling seated legs!); ground/seat anchor is y = 0.0
UW, UH, FOOT_Y = 1400, 1360, 1120
BODY = 880.0


def describe_rig(rig, char_id="thui"):
    """Exact visual prompt matching the code-drawn rig so still/insert illustrations match animated shots 1:1."""
    base = {**PRESETS.get(rig.get("preset", char_id), PRESETS["thui"]), **rig}
    hair_map = {
        "spiky": "messy spiky dark-brown caveman hair with 6 pointed spikes",
        "messy": "tousled wild dark-brown caveman hair",
        "long": "shoulder-length brown hair with parted bangs",
        "bun": "brown hair tied in a top bun",
        "tuft": "short dark hair tuft sticking up on top",
        "bald": "bald top head with fluffy white side hair tufts",
    }
    band = base.get("headband")
    band_txt = ", bright red cloth headband tied around forehead with trailing ribbon knot at back" if band else ""
    must = base.get("mustache", "none")
    if must is True:
        must = "light"
    must_txt = {
        "light": ", small neat dark-brown caveman mustache with light stubble above upper lip",
        "stubble": ", dotted dark stubble around upper lip",
        "thin": ", distinct curved dark mustache",
        "bushy": ", thick bushy white-grey mustache",
        "none": "",
    }.get(str(must), "")
    beard_txt = ", long full white-grey pointed caveman beard" if base.get("beard") else ""
    bone_txt = ", small white bone hairpin worn on top of hair" if base.get("bone") else ""
    neck_txt = ", cord necklace with three small white fang teeth at neck" if base.get("necklace") else ""
    h = base.get("hide", [218, 136, 48])
    tone = (
        "warm golden-orange" if h[0] > 200 and h[1] > 120 else
        "soft yellow-amber" if h[0] > 210 else
        "olive-green" if h[1] > h[0] else
        "coral-reddish" if h[0] > 190 and h[1] < 120 else
        "medium earth-brown"
    )
    nm = base.get("name", char_id)
    return (
        f"{nm} (prehistoric stickman character: large pure-white perfectly round head with thick black outline, "
        f"{hair_map.get(base.get('hair', 'spiky'), 'spiky dark hair')}{band_txt}{bone_txt}{must_txt}{beard_txt}, "
        f"thin solid-black stick arms and stick legs, ragged {tone} animal-hide tunic RGB({h[0]},{h[1]},{h[2]}) "
        f"with dark brown leopard spots and jagged bottom hem{neck_txt})"
    )


class _Pen:
    def __init__(self, w, h, k, squash_x=1.0):
        self.a = np.zeros((h, w, 4), np.uint8)
        self.k = k
        self.sx = squash_x

    def _tx(self, x, y):
        return ((x * self.sx + UW / 2.0) * self.k, (y + FOOT_Y) * self.k)

    def p(self, pts):
        return (np.array([self._tx(x, y) for x, y in pts], np.float64) * 16.0).astype(np.int32)

    def line(self, pts, width, color=INK, alpha=255):
        if len(pts) < 2:
            return
        c = tuple(int(v * alpha / 255) for v in color) + (int(alpha),)
        cv2.polylines(self.a, [self.p(pts)], False, c, max(1, int(width * self.k)), cv2.LINE_AA, 4)

    def poly(self, pts, fill, edge=9, edge_color=INK, alpha=255):
        if len(pts) < 3:
            return
        q = self.p(pts)
        fc = tuple(int(v * alpha / 255) for v in fill) + (int(alpha),)
        cv2.fillPoly(self.a, [q], fc, cv2.LINE_AA, 4)
        if edge:
            ec = tuple(int(v * alpha / 255) for v in edge_color) + (int(alpha),)
            cv2.polylines(self.a, [q], True, ec, max(1, int(edge * self.k)), cv2.LINE_AA, 4)

    def oval(self, x, y, rx, ry, fill, edge=9, start=0, end=360, alpha=255):
        step = 10 if max(rx, ry) < 40 else 7
        pts = [(x + rx * math.cos(math.radians(d)), y + ry * math.sin(math.radians(d))) for d in range(start, end + 1, step)]
        self.poly(pts, fill, edge, alpha=alpha)

    def arc(self, x, y, rx, ry, start, end, width=10, color=INK, alpha=255):
        pts = [(x + rx * math.cos(math.radians(d)), y + ry * math.sin(math.radians(d))) for d in range(start, end + 1, 8)]
        self.line(pts, width, color, alpha=alpha)


def _joint(x, y, a1, a2, l1, l2):
    """Two-bone limb. Angles in degrees from straight down (+y), positive = toward +x."""
    kx, ky = x + l1 * math.sin(math.radians(a1)), y + l1 * math.cos(math.radians(a1))
    return [(x, y), (kx, ky), (kx + l2 * math.sin(math.radians(a2)), ky + l2 * math.cos(math.radians(a2)))]


def _rot(pts, cx, cy, deg):
    if abs(deg) < 1e-3:
        return pts
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def _heart(pen, cx, cy, sz, fill=(228, 48, 56), edge=6):
    pts = []
    for d in range(0, 360, 12):
        r = math.radians(d)
        hx = 16 * (math.sin(r) ** 3)
        hy = -(13 * math.cos(r) - 5 * math.cos(2 * r) - 2 * math.cos(3 * r) - math.cos(4 * r))
        pts.append((cx + hx * sz / 16.0, cy + hy * sz / 16.0))
    pen.poly(pts, fill, edge)


def _sparkle(pen, cx, cy, sz, fill=(255, 224, 92)):
    pts = [
        (cx, cy - sz), (cx + sz * 0.28, cy - sz * 0.28),
        (cx + sz, cy), (cx + sz * 0.28, cy + sz * 0.28),
        (cx, cy + sz), (cx - sz * 0.28, cy + sz * 0.28),
        (cx - sz, cy), (cx - sz * 0.28, cy - sz * 0.28),
    ]
    pen.poly(pts, fill, 6)


def _draw_headband_tails(pen, hx, hyc, look_sign, band_col, t, head_tilt):
    """Trailing red headband knot & twin ribbons fluttering behind the head."""
    fl = math.sin(t * 6.5) * 10
    kx, ky = hx - look_sign * 158, hyc - 78
    tail1 = _rot([(kx, ky), (kx - look_sign * 56, ky + 16 + fl), (kx - look_sign * 42, ky + 42 + fl), (kx, ky + 18)], hx, hyc, head_tilt)
    tail2 = _rot([(kx, ky + 6), (kx - look_sign * 34, ky + 58 - fl * 0.6), (kx - look_sign * 16, ky + 64 - fl * 0.6), (kx + look_sign * 4, ky + 20)], hx, hyc, head_tilt)
    pen.poly(tail1, band_col, 7)
    pen.poly(tail2, band_col, 7)


def _draw_headband_front(pen, hx, hyc, band_col, head_tilt):
    """Curved red cloth headband across upper forehead right under the spiky hair."""
    pts = [
        (hx - 156, hyc - 64), (hx - 95, hyc - 98), (hx, hyc - 108),
        (hx + 95, hyc - 98), (hx + 156, hyc - 64),
        (hx + 148, hyc - 96), (hx, hyc - 138), (hx - 148, hyc - 96),
    ]
    pen.poly(_rot(pts, hx, hyc, head_tilt), band_col, 8)


def _draw_head_and_face(pen, rig, hx, hyc, face, mood, mouth_amt, t, phase, head_turn, head_pitch, head_tilt,
                        sleeping=False, cold_breath=False, action="idle"):
    r = 165.0
    hair = rig.get("hair", "spiky")
    hc = tuple(rig.get("hair_color", [107, 58, 28] if hair in ("long", "bun") else [43, 26, 16]))
    band = rig.get("headband")
    band_col = tuple(band) if isinstance(band, (list, tuple)) else (RED_BAND if band else None)
    ht = max(-1.0, min(1.0, head_turn))
    look_sign = 1 if (ht > 0.05 or (abs(ht) <= 0.05 and face >= 0)) else -1

    # Back headband ribbon tails (drawn behind head circle!)
    if band_col:
        _draw_headband_tails(pen, hx, hyc, look_sign, band_col, t, head_tilt)

    # Back hair layer (long hair)
    if hair == "long":
        fl = -ht * 18 + math.sin(t * 2.5) * 6
        back_pts = _rot([
            (hx - 170, hyc), (hx - 130, hyc - 180), (hx, hyc - 205), (hx + 130, hyc - 180), (hx + 170, hyc),
            (hx + 216 + fl, hyc + 152), (hx + 110, hyc + 122), (hx, hyc + 142), (hx - 110, hyc + 122),
            (hx - 216 + fl, hyc + 152),
        ], hx, hyc, head_tilt)
        pen.poly(back_pts, hc)

    # White round head
    pen.oval(hx, hyc, r, r, SKIN, 11)

    fx = hx + ht * 42.0
    fy = hyc + head_pitch * 0.9

    # Forehead gloom / blush overlays
    if mood in ("stress", "scared"):
        for gx in (-64, -32, 0, 32, 64):
            pen.line([(hx + gx, hyc - 125), (hx + gx, hyc - 64)], 6, (85, 105, 145), alpha=155)
    elif mood in ("happy", "smile", "excited", "laugh", "love", "proud"):
        for s in (-1, 1):
            pen.oval(fx + s * 88, fy + 36, 26, 15, (246, 152, 136), edge=0, alpha=165)

    # Hair styles
    h_shift = ht * 14.0
    if hair in ("spiky", "messy"):
        spikes = [
            (-156, -64), (-188, -152), (-114, -136), (-104, -232), (-42, -176), (6, -256),
            (46, -178), (114, -226), (110, -142), (184, -150), (154, -64), (72, -128), (0, -118), (-84, -130),
        ]
        if mood in ("shock", "scared"):
            spikes = [(dx * 1.05, dy * 1.10 if dy < -130 else dy) for dx, dy in spikes]
        pen.poly(_rot([(hx + dx + h_shift * 0.4, hyc + dy) for dx, dy in spikes], hx, hyc, head_tilt), hc)
    elif hair == "long":
        bangs = [
            (hx - 160, hyc - 48), (hx - 120, hyc - 140), (hx, hyc - 176), (hx + 120, hyc - 140), (hx + 160, hyc - 48),
            (hx + 72 + h_shift * 0.4, hyc - 108), (hx + 12 + h_shift * 0.4, hyc - 134), (hx - 80 + h_shift * 0.4, hyc - 96),
        ]
        pen.poly(_rot(bangs, hx, hyc, head_tilt), hc)
    elif hair == "bun":
        pen.oval(hx - h_shift * 0.5, hyc - 196, 62, 52, hc)
        pen.oval(hx, hyc - 60, 166, 112, hc, 9, 195, 345)
    elif hair == "tuft":
        tuft = [(-42, -154), (-10, -252), (4, -184), (52, -236), (42, -150)]
        pen.poly(_rot([(hx + dx + h_shift * 0.5, hyc + dy) for dx, dy in tuft], hx, hyc, head_tilt), hc)
    else:  # bald elder
        for s in (-1, 1):
            if s < 0:
                pen.arc(hx + s * 140, hyc - 6, 34, 64, 90, 270, 34, (217, 212, 204))
            else:
                pen.arc(hx + s * 140, hyc - 6, 34, 64, -90, 90, 34, (217, 212, 204))

    # Front headband band across forehead (drawn snugly along hairline!)
    if band_col:
        _draw_headband_front(pen, hx, hyc, band_col, head_tilt)

    # Tribal headwear: feathers, shaman horns, forest leaf crown, tribal warpaint stripes!
    if rig.get("feathers"):
        for f_ang, f_col in ((-24, (226, 62, 46)), (0, (246, 198, 56)), (24, (242, 240, 232))):
            rad = math.radians(f_ang - 90)
            fx0, fy0 = hx + 165 * math.cos(rad), hyc + 165 * math.sin(rad)
            fx1, fy1 = hx + 275 * math.cos(rad), hyc + 275 * math.sin(rad)
            pen.line([(fx0, fy0), (fx1, fy1)], 28, INK)
            pen.line([(fx0, fy0), (fx1, fy1)], 18, f_col)
    if rig.get("horn_hat"):
        for s_h in (-1, 1):
            pts_h = [(hx + s_h * 115, hyc - 115), (hx + s_h * 195, hyc - 175), (hx + s_h * 175, hyc - 265), (hx + s_h * 145, hyc - 185), (hx + s_h * 90, hyc - 135)]
            pen.poly(pts_h, BONE_COL, 8)
    if rig.get("leaf_crown"):
        for lx_c in (-110, -55, 0, 55, 110):
            pen.oval(hx + lx_c, hyc - 140 + abs(lx_c) * 0.25, 32, 16, (84, 164, 62), 6)
    if rig.get("warpaint"):
        wp = tuple(rig["warpaint"])
        for s_w in (-1, 1):
            pen.line([(fx + s_w * 72, fy + 26), (fx + s_w * 118, fy + 22)], 9, wp)
            pen.line([(fx + s_w * 76, fy + 44), (fx + s_w * 114, fy + 40)], 8, wp)

    if rig.get("bone"):
        bx, by = hx + 90 - h_shift * 0.3, hyc - 172
        pen.line([(bx - 56, by + 26), (bx + 56, by - 26)], 30, BONE_COL)
        for dx, dy in ((-62, 18), (-52, 40), (52, -40), (62, -18)):
            pen.oval(bx + dx, by + dy, 17, 17, BONE_COL, 5)

    # ---- Eyes & Eyebrows ----
    ey = fy - 6.0
    blink = sleeping or ((t + phase * 0.07) % 3.4 < 0.13 and mood not in ("shock", "scared", "love"))
    eye_sep = 58.0 * (1.0 - 0.12 * abs(ht))

    for s in (-1, 1):
        persp = 0.85 if (s * ht < -0.35) else 1.0
        ex = fx + s * eye_sep
        if sleeping or action == "yawn":
            pen.arc(ex, ey + 4, 28 * persp, 16, 20, 160, 12)
        elif mood == "love":
            # Heart eyes!
            sc_h = 1.0 + 0.12 * math.sin(t * 7.0)
            _heart(pen, ex, ey + 2, 34 * persp * sc_h, (228, 44, 56), 6)
        elif mood == "laugh":
            if s < 0:
                pen.line([(ex - 26 * persp, ey - 14), (ex + 18 * persp, ey + 2), (ex - 26 * persp, ey + 18)], 13)
            else:
                pen.line([(ex + 26 * persp, ey - 14), (ex - 18 * persp, ey + 2), (ex + 26 * persp, ey + 18)], 13)
            pen.oval(ex + s * 32, ey + 14, 8, 12, (125, 206, 248), 4)
        elif mood in ("happy", "excited", "proud") and not blink:
            pen.arc(ex, ey + 12, 32 * persp, 28, 200, 340, 14)
        elif action == "dance" and not blink:
            pen.arc(ex, ey + 10, 28 * persp, 22, 200, 340, 13)
        elif blink:
            pen.line([(ex - 28 * persp, ey + 2), (ex + 28 * persp, ey + 2)], 12)
        elif mood in ("shock", "scared"):
            jit_x = math.sin(t * 43 + s) * 2.5
            jit_y = math.cos(t * 39 + s) * 2.5
            rx_e, ry_e = (46, 50) if mood == "shock" else (38, 40)
            pen.oval(ex, ey - 2, rx_e * persp, ry_e, (255, 255, 255), 10)
            pen.oval(ex + ht * 6 + jit_x, ey - 2 + jit_y, 9, 10, INK, 0)
        elif mood == "cry":
            # Squinted crying eyes + waterfall blue tear streams + flying droplets!
            pen.arc(ex, ey + 8, 28 * persp, 20, 200, 340, 13)
            pen.poly([
                (ex - 18 * persp, ey + 10), (ex + 18 * persp, ey + 10),
                (ex + 26 * persp, ey + 115), (ex - 26 * persp, ey + 115),
            ], (115, 202, 250), 5, alpha=215)
            td = (t * 2.6 + (0.5 if s > 0 else 0.0)) % 1.0
            pen.oval(ex + s * (42 + td * 45), ey + 22 + td * 85, 11, 15, (115, 202, 250), 5)
        elif mood == "sad":
            pen.oval(ex + ht * 5, ey + 10, 15 * persp, 17, INK, 0)
            pen.oval(ex + s * 6, ey + 25, 14 * persp, 7, (130, 205, 250), 0)
        elif mood in ("tired", "disgust"):
            # Flat half-lidded eyes
            pen.line([(ex - 28 * persp, ey), (ex + 28 * persp, ey)], 12)
            pen.oval(ex + ht * 4, ey + 10, 12 * persp, 10, INK, 0)
        elif mood == "stress":
            pen.oval(ex + ht * 5, ey + 8, 15 * persp, 15, INK, 0)
            pen.line([(ex - 28 * persp, ey - 2), (ex + 28 * persp, ey - 2)], 11)
            pen.arc(ex, ey + 18, 26 * persp, 14, 20, 160, 7, (110, 96, 92))
        else:
            pen.oval(ex + ht * 7, ey + 6, 15 * persp, 17, INK, 0)
            pen.oval(ex + ht * 7 - 4, ey, 4.5, 4.5, (255, 255, 255), 0)

        # Eyebrows
        if not sleeping:
            if mood == "angry":
                pen.line([(ex - s * 34 * persp, ey - 20), (ex + s * 36 * persp, ey - 54)], 16)
            elif mood == "determined":
                pen.line([(ex - s * 32 * persp, ey - 24), (ex + s * 34 * persp, ey - 46)], 15)
            elif mood in ("sad", "cry", "scared"):
                pen.line([(ex - s * 32 * persp, ey - 52), (ex + s * 36 * persp, ey - 22)], 13)
            elif mood == "shock":
                pen.arc(ex, ey - 50, 40 * persp, 30, 220, 320, 12)
            elif mood in ("happy", "smile", "excited", "laugh", "love", "proud"):
                pen.arc(ex, ey - 24, 34 * persp, 22, 215, 325, 11)
            elif mood == "confused":
                if s < 0:
                    pen.arc(ex, ey - 44, 34 * persp, 26, 210, 330, 13)
                else:
                    pen.line([(ex - 30 * persp, ey - 22), (ex + 30 * persp, ey - 32)], 13)
            elif mood in ("tired", "disgust", "flat"):
                pen.line([(ex - 34 * persp, ey - 26), (ex + 34 * persp, ey - 26)], 12)
            elif mood == "stress":
                pen.line([(ex - s * 32 * persp, ey - 42), (ex, ey - 30), (ex + s * 32 * persp, ey - 38)], 12)

    my = fy + 76.0
    must = rig.get("mustache", "none")
    if must is True:
        must = "light"
    must_col = (210, 205, 196) if rig.get("beard") else hc

    if rig.get("beard"):
        low = int(28 * mouth_amt)
        pen.poly([
            (hx - 158, hyc + 30), (hx - 130, hyc + 170), (hx - 56, hyc + 215 + low), (hx, hyc + 275 + low),
            (hx + 56, hyc + 215 + low), (hx + 130, hyc + 170), (hx + 158, hyc + 30), (fx + 70, fy + 82),
            (fx + 40, my + 34 + low), (fx - 40, my + 34 + low), (fx - 70, fy + 82),
        ], (217, 212, 204))

    # ---- Mood-Aware Mouth & Syllable Lip-Sync ----
    m_open = float(mouth_amt) if not sleeping else 0.0
    if action in ("ko", "dizzy"):
        # Spinning golden stars orbiting above knocked-out / dizzy head!
        for ks in range(3):
            ang_s = t * 5.2 + ks * (2 * math.pi / 3.0)
            sx_s = hx + 145 * math.cos(ang_s)
            sy_s = hyc - 215 + 34 * math.sin(ang_s)
            _sparkle(pen, sx_s, sy_s, 26, (255, 224, 68))

    if sleeping:
        br_r = 10 + 4 * math.sin(t * 2.2)
        pen.oval(fx, my + 4, br_r, br_r * 0.8, (92, 42, 36), 8)
    elif action == "yawn":
        pen.oval(fx, my + 6, 36, 46, (96, 32, 28), 10)
    elif mood == "disgust":
        # Sticking out pink tongue!
        pen.line([(fx - 34, my), (fx + 34, my - 4)], 12)
        pen.poly([(fx - 14, my - 2), (fx + 18, my - 2), (fx + 20, my + 32), (fx + 2, my + 42), (fx - 14, my + 30)], (236, 126, 134), 8)
        pen.line([(fx + 3, my), (fx + 3, my + 26)], 6)
    elif mood in ("laugh", "excited"):
        oh = 42 + 12 * abs(math.sin(t * 13)) + 10 * m_open
        pen.poly([
            (fx - 66, my - 22), (fx + 66, my - 22),
            (fx + 52, my + oh * 0.65), (fx, my + oh), (fx - 52, my + oh * 0.65),
        ], (122, 34, 28), 10)
        pen.poly([(fx - 54, my - 20), (fx + 54, my - 20), (fx + 46, my - 5), (fx - 46, my - 5)], (252, 250, 245), 5)
        pen.oval(fx, my + oh * 0.62, 30, 14, (218, 92, 84), 0)
    elif mood in ("happy", "love"):
        if m_open > 0.12 or mood == "happy":
            oh = 32 + 24 * m_open
            pen.poly([(fx - 58, my - 18), (fx + 58, my - 18), (fx + 40, my + oh * 0.68), (fx, my + oh), (fx - 40, my + oh * 0.68)], (122, 42, 32), 10)
            pen.poly([(fx - 46, my - 16), (fx + 46, my - 16), (fx + 40, my - 4), (fx - 40, my - 4)], (252, 250, 245), 4)
        else:
            pen.arc(fx, my - 10, 44, 34, 20, 160, 12)
    elif mood in ("smile", "proud"):
        if m_open > 0.12:
            pen.oval(fx, my + 4, 28 + 10 * m_open, 14 + 22 * m_open, (116, 36, 28), 9)
        else:
            pen.arc(fx, my - 10, 46, 34, 22, 158, 12)
    elif mood == "shock":
        oh = 48 + 16 * m_open
        pen.oval(fx, my + 8, 32 + 6 * m_open, oh, (74, 26, 24), 10)
    elif mood in ("scared", "stress"):
        if m_open > 0.15:
            pen.oval(fx, my + 6, 28 + 8 * m_open, 16 + 24 * m_open, (96, 32, 28), 9)
        else:
            # Quivering wavy mouth ~~~
            pen.line([(fx - 44, my + 10), (fx - 22, my), (fx, my + 12), (fx + 22, my), (fx + 44, my + 10)], 12)
    elif mood in ("sad", "cry"):
        if m_open > 0.12 or mood == "cry":
            oh = (22 if mood == "cry" else 10) + 26 * m_open
            pen.poly([
                (fx - 46, my + 24), (fx - 24, my - 8), (fx + 24, my - 8), (fx + 46, my + 24),
                (fx + 26, my + 14 + oh * 0.45), (fx, my + 8 + oh * 0.3), (fx - 26, my + 14 + oh * 0.45),
            ], (102, 32, 28), 10)
        else:
            pen.arc(fx, my + 36, 44, 32, 205, 335, 13)
    elif mood == "angry":
        if m_open > 0.18:
            oh = 18 + 26 * m_open
            pen.poly([(fx - 46, my - 10), (fx + 46, my - 10), (fx + 52, my + oh), (fx - 52, my + oh)], (108, 28, 24), 10)
            pen.poly([(fx - 44, my - 8), (fx + 44, my - 8), (fx + 44, my + 5), (fx - 44, my + 5)], (250, 248, 242), 4)
        else:
            pen.poly([(fx - 46, my - 8), (fx + 46, my - 8), (fx + 44, my + 16), (fx - 44, my + 16)], (250, 248, 242), 9)
            pen.line([(fx - 45, my + 4), (fx + 45, my + 4)], 6)
            for gx in (-22, 0, 22):
                pen.line([(fx + gx, my - 7), (fx + gx, my + 15)], 6)
    elif mood == "tired":
        pen.oval(fx + look_sign * 10, my + 8, 16, 16, (92, 34, 28), 9)
    else:
        if m_open > 0.10:
            ow, oh = 26 + 14 * m_open, 10 + 30 * m_open
            pen.oval(fx, my + 4, ow, oh, (112, 34, 26), 9)
            if m_open > 0.45:
                pen.oval(fx, my + 4 + oh * 0.45, ow * 0.55, oh * 0.32, (206, 86, 78), 0)
        elif mood == "determined":
            pen.line([(fx - 36, my + 6), (fx + 14, my + 4), (fx + 38, my - 6)], 13)
        elif mood == "confused":
            pen.line([(fx - 26, my + 12), (fx + 24, my + 4)], 12)
        else:
            pen.line([(fx - 34, my + 6), (fx + 34, my + 6)], 12)

    # Mustache (หนวดเล็กน้อยของไอ้ถุย)
    my_top = my - (24 if mood in ("happy", "laugh", "excited") else 14) - m_open * 4
    if must == "light":
        pen.line([(fx - 6, my_top - 4), (fx - 22, my_top - 2), (fx - 38, my_top + 6)], 9, must_col)
        pen.line([(fx + 6, my_top - 4), (fx + 22, my_top - 2), (fx + 38, my_top + 6)], 9, must_col)
        for dx, dy in ((-28, -7), (-14, -8), (14, -8), (28, -7)):
            pen.oval(fx + dx, my_top + dy, 3.0, 3.0, must_col, 0)
    elif must == "stubble":
        for dx, dy in ((-34, 2), (-20, -4), (-7, -6), (7, -6), (20, -4), (34, 2)):
            pen.oval(fx + dx, my_top + dy, 3.6, 3.6, must_col, 0)
    elif must == "thin":
        pen.line([(fx - 50, my_top + 10), (fx - 20, my_top - 5), (fx, my_top - 2), (fx + 20, my_top - 5), (fx + 50, my_top + 10)], 12, must_col)
    elif must == "bushy":
        pen.poly([
            (fx - 64, my_top + 12), (fx - 36, my_top - 12), (fx, my_top - 6),
            (fx + 36, my_top - 12), (fx + 64, my_top + 12), (fx + 30, my_top + 16),
            (fx, my_top + 8), (fx - 30, my_top + 16),
        ], must_col, 8)

    # ---- Signature Comic Emotion VFX Icons (from Image 6!) ----
    if mood == "happy":
        # Twinkling golden sparkles beside head!
        sc1 = 0.8 + 0.25 * math.sin(t * 7.0)
        _sparkle(pen, hx - 185, hyc - 185, 32 * sc1)
        _sparkle(pen, hx + 185, hyc - 145, 22 * (1.8 - sc1))
    elif mood == "shock":
        # EXPLOSIVE VIRAL COMIC SHOCK: golden/white jagged lightning burst + 8 radial manga lines + flying sweat drops + twin giant '!!'
        pulse_s = 1.0 + 0.14 * math.sin(t * 24.0)
        for ang in (-172, -152, -130, -110, -70, -50, -28, -8):
            ra = math.radians(ang)
            r0 = 195.0
            r1 = (285.0 if ang % 20 == 0 else 252.0) * pulse_s
            col_l = (255, 224, 62) if ang in (-152, -110, -70, -28) else INK
            pen.line([(hx + r0 * math.cos(ra), hyc + r0 * math.sin(ra)),
                      (hx + r1 * math.cos(ra), hyc + r1 * math.sin(ra))], 13 if col_l == INK else 11, col_l)
        # Flying blue shock sweat drops shooting outward!
        for sd_ang, ph_s in ((-158, 0.0), (-22, 0.5)):
            dq = (t * 2.8 + ph_s) % 1.0
            ra = math.radians(sd_ang)
            pen.oval(hx + (210 + dq * 95) * math.cos(ra), hyc + (210 + dq * 95) * math.sin(ra) + dq * 25,
                     13, 21, (125, 208, 250), 6, alpha=int(255 * (1 - dq * 0.5)))
        for ex_x in (-32, 32):
            by_e = hyc - 285 + 12 * math.sin(t * 22.0)
            pen.poly([(hx + ex_x - 15, by_e - 98), (hx + ex_x + 15, by_e - 98),
                      (hx + ex_x + 10, by_e - 12), (hx + ex_x - 10, by_e - 12)], (255, 216, 42), 9)
            pen.oval(hx + ex_x, by_e + 16, 12, 12, (255, 216, 42), 8)
    elif mood == "scared":
        # 3 flying blue sweat droplets + cute cartoon "soul leaving body" ghost wisp (วิญญาณหลุด!)
        for sd_x, sd_y, ph_s in ((-198, -110, 0.0), (-212, -35, 0.35), (196, -75, 0.7)):
            d = (t * 2.2 + ph_s) % 1.0
            pen.oval(hx + sd_x, hyc + sd_y + d * 46, 13, 20, (125, 204, 248), 6)
        sq_g = (t * 0.75) % 1.0
        gx_w = fx + look_sign * (85 + sq_g * 75) + math.sin(t * 7.0) * 14
        gy_w = my - 40 - sq_g * 165
        al_g = int(205 * math.sin(math.pi * sq_g))
        if al_g > 18:
            pen.oval(gx_w, gy_w, 34, 42, (238, 248, 255), 6, alpha=al_g)
            pen.oval(gx_w - 10, gy_w - 6, 5, 7, INK, 0, alpha=al_g)
            pen.oval(gx_w + 10, gy_w - 6, 5, 7, INK, 0, alpha=al_g)
    elif mood == "laugh":
        # Sparkling blue tears of joy shooting from both squinted laughing eyes!
        for side_l in (-1, 1):
            lq = (t * 2.6 + (0.4 if side_l > 0 else 0.0)) % 1.0
            pen.oval(fx + side_l * (118 + lq * 78), fy - 10 + lq * 58, 12, 17, (118, 202, 250), 5, alpha=int(245 * (1 - lq * 0.6)))
    elif mood == "sad":
        # Personal dark grey mini-raincloud floating above head with blue rain streaks!
        cy_cl = hyc - 295 + 6 * math.sin(t * 2.5)
        for ox_c, oy_c, rx_c, ry_c in ((-52, 8, 44, 30), (48, 10, 42, 28), (0, -8, 58, 40)):
            pen.oval(hx + ox_c, cy_cl + oy_c, rx_c, ry_c, (132, 140, 152), 0)
        for rx_i in (-45, -15, 15, 45):
            rq = (t * 2.5 + rx_i * 0.03) % 1.0
            ry_0 = cy_cl + 32 + rq * 48
            pen.line([(hx + rx_i, ry_0), (hx + rx_i - 8, ry_0 + 22)], 7, (112, 188, 242))
    elif mood == "angry":
        # Red pulsing anger vein (💢) + white steam puffs blasting out of both sides/ears!
        vx, vy = hx + look_sign * 108, hyc - 125
        sc = 1.0 + 0.16 * math.sin(t * 14)
        for sx_v, sy_v in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            pen.line([
                (vx + sx_v * 10 * sc, vy + sy_v * 28 * sc),
                (vx + sx_v * 10 * sc, vy + sy_v * 10 * sc),
                (vx + sx_v * 28 * sc, vy + sy_v * 10 * sc),
            ], 11, (226, 42, 36))
        st_q = (t * 2.2) % 1.0
        for side_s in (-1, 1):
            sx_e = hx + side_s * (195 + st_q * 48)
            pen.line([(hx + side_s * 165, hyc - 18), (sx_e - side_s * 22, hyc - 22)], 9)
            pen.oval(sx_e, hyc - 24, 28 + st_q * 10, 20 + st_q * 8, (248, 248, 246), 7)
    elif mood == "tired":
        # Drifting white sigh puff bubble from mouth
        tq = (t * 0.9) % 1.0
        pen.oval(fx + look_sign * (85 + tq * 75), my + 12 + tq * 10, 24 + tq * 10, 16 + tq * 6, (248, 248, 246), 7)
    elif mood == "confused":
        # Bold outlined floating '?' mark above head!
        qx, qy = hx + look_sign * 145, hyc - 255 + 10 * math.sin(t * 4)
        for w_q, col_q in ((26, INK), (14, (255, 252, 244))):
            pen.arc(qx, qy - 26, 30, 26, 185, 45, w_q, col_q)
            pen.line([(qx + 20, qy - 8), (qx, qy + 14), (qx, qy + 30)], w_q, col_q)
        pen.oval(qx, qy + 54, 11, 11, (255, 252, 244), 7)
    elif mood == "love":
        # 3 floating red hearts drifting upward around head!
        for kh, (ox_h, oy_h) in enumerate(((-155, -185), (15, -245), (175, -165))):
            bob_h = math.sin(t * 3.5 + kh * 2.0) * 16
            _heart(pen, hx + ox_h, hyc + oy_h + bob_h, 28 if kh != 1 else 24)
    elif mood == "stress":
        d = (t * 1.2) % 1.0
        pen.oval(hx - look_sign * 182, hyc - 75 + d * 75, 15, 24, (130, 204, 246), 5)

    if action in ("ko", "dizzy"):
        # Spinning golden stars orbiting above knocked-out / dizzy head!
        for ks in range(3):
            ang_s = t * 5.2 + ks * (2 * math.pi / 3.0)
            sx_s = hx + 145 * math.cos(ang_s)
            sy_s = hyc - 215 + 34 * math.sin(ang_s)
            _sparkle(pen, sx_s, sy_s, 26, (255, 224, 68))

    if sleeping:
        for kz in range(3):
            zq = (t * 0.45 + kz * 0.33) % 1.0
            zx = hx + look_sign * (135 + zq * 120) + math.sin(t * 2.5 + kz) * 16
            zy = hyc - 140 - zq * 185
            zs = 20 + zq * 22
            al = int(255 * math.sin(math.pi * zq))
            pen.line([(zx - zs, zy - zs), (zx + zs, zy - zs), (zx - zs, zy + zs), (zx + zs, zy + zs)], 12, (250, 250, 246), alpha=al)

    if cold_breath and not sleeping:
        bq = (t * 0.75 + phase * 0.2) % 1.0
        if bq < 0.72:
            p_al = int(135 * math.sin(math.pi * bq / 0.72))
            pen.oval(fx + look_sign * (48 + bq * 115), my - bq * 42, 26 + bq * 44, 18 + bq * 26, (235, 246, 255), edge=0, alpha=p_al)


def _draw_horizontal_pose(pen, rig, action, face, mood, mouth_amt, hold, t, phase, head_turn, cold_breath):
    """Special horizontal / quadruped / aquatic body layouts: sleep (under fur blanket!), lie_down, crawl, swim."""
    hide = tuple(rig.get("hide", [218, 136, 48]))
    s = 1 if face >= 0 else -1

    if action in ("sleep", "lie_down"):
        sleeping = (action == "sleep")
        br = math.sin(t * 2.0) * 10.0
        # Soft prehistoric fur/straw pillow under the head!
        pen.oval(-s * 188, -44, 112, 42, (226, 198, 134), 9)
        pen.oval(-s * 188, -50, 92, 24, (242, 222, 166), 0)
        # Relaxed feet peeking slightly out the foot end of the blanket
        pen.line([(s * 165, -48), (s * 222, -46), (s * 226, -86)], 24)
        pen.line([(s * 155, -24), (s * 212, -22), (s * 218, -56)], 24)
        # Cozy rounded fur blanket starting cleanly at the SHOULDER (never covering the face!)
        blanket_col = (164, 102, 52) if sleeping else hide
        trim_col = (224, 184, 128)
        b_pts = [
            (-s * 72, -14), (-s * 64, -124 + br * 0.6), (s * 12, -158 + br),
            (s * 108, -144 + br * 0.8), (s * 182, -96 + br * 0.3), (s * 192, -14),
        ]
        pen.poly(b_pts, blanket_col, 10)
        # Soft folded fur trim at shoulder edge of blanket
        pen.line([(-s * 68, -24), (-s * 60, -120 + br * 0.6)], 24, trim_col)
        pen.line([(-s * 68, -24), (-s * 60, -120 + br * 0.6)], 8, INK)
        for sx_p, sy_p in ((18, -96), (76, -82), (124, -64), (48, -48), (-16, -54)):
            pen.oval(s * sx_p, sy_p + br * 0.5, 13, 9, (64, 38, 20), 0)
        # Head resting peacefully on the pillow (completely visible!)
        hx, hyc = -s * 176, -138 + br * 0.2
        _draw_head_and_face(pen, rig, hx, hyc, s, "flat" if sleeping else mood, mouth_amt, t, phase,
                            head_turn if head_turn is not None else s * 0.25, 0.0, -s * 16, sleeping=sleeping, cold_breath=cold_breath)
        # Cozy arm tucked near cheek / resting on blanket edge
        pen.line([(-s * 66, -78 + br * 0.4), (-s * 102, -42), (-s * 134, -66)], 24)
        return

    if action == "crawl":
        cyc = phase if phase else t * 5.5
        bob = abs(math.sin(cyc)) * 10
        hip_x, hip_y = -s * 135, -145 - bob
        sh_x, sh_y = s * 95, -175 - bob * 0.8
        k_far = hip_x + s * (35 + 45 * math.sin(cyc + math.pi))
        pen.line([(hip_x, hip_y), (k_far, -16), (k_far - s * 85, -14)], 28)
        h_far = sh_x + s * (40 + 55 * math.sin(cyc))
        pen.line([(sh_x, sh_y), (h_far - s * 15, -88), (h_far, -14)], 26)
        pen.poly([
            (sh_x + s * 20, sh_y - 52), (sh_x + s * 25, sh_y + 42),
            (hip_x - s * 30, hip_y + 48), (hip_x - s * 10, hip_y - 56),
        ], hide)
        for dx, dy in ((-35, -15), (15, -5), (45, 12), (-10, 18)):
            pen.oval((hip_x + sh_x) / 2 + dx, (hip_y + sh_y) / 2 + dy, 12, 9, (58, 36, 20), 0)
        k_near = hip_x + s * (35 + 45 * math.sin(cyc))
        pen.line([(hip_x, hip_y + 8), (k_near, -14), (k_near - s * 85, -12)], 30)
        h_near = sh_x + s * (40 + 55 * math.sin(cyc + math.pi))
        pen.line([(sh_x, sh_y + 8), (h_near - s * 15, -85), (h_near, -12)], 28)
        hx, hyc = sh_x + s * 135, sh_y - 95
        _draw_head_and_face(pen, rig, hx, hyc, s, mood, mouth_amt, t, phase,
                            head_turn if head_turn is not None else s * 0.85, 0.0, s * 8, cold_breath=cold_breath)
        return

    if action == "swim":
        cyc = t * 5.2
        bob = math.sin(cyc) * 16
        hip_x, hip_y = -s * 150, -55 + bob * 0.6
        sh_x, sh_y = s * 85, -95 + bob
        for side, off in ((0, 0.0), (1, math.pi)):
            kick = math.sin(cyc * 2.0 + off) * 36
            pen.line([(hip_x, hip_y), (hip_x - s * 120, hip_y + 10 + kick * 0.5), (hip_x - s * 235, hip_y + 20 + kick)], 28)
        af = cyc + math.pi
        pen.line([(sh_x, sh_y), (sh_x + s * 95 * math.cos(af), sh_y - 65 * math.sin(af) + 10),
                  (sh_x + s * 175 * math.cos(af), sh_y - 85 * math.sin(af) + 25)], 26)
        pen.poly([
            (sh_x + s * 24, sh_y - 44), (sh_x + s * 20, sh_y + 42),
            (hip_x - s * 26, hip_y + 44), (hip_x - s * 14, hip_y - 44),
        ], hide)
        hx, hyc = sh_x + s * 125, sh_y - 115
        _draw_head_and_face(pen, rig, hx, hyc, s, mood, mouth_amt, t, phase,
                            head_turn if head_turn is not None else s * 0.85, -6.0, 0.0, cold_breath=cold_breath)
        an = cyc
        pen.line([(sh_x, sh_y + 8), (sh_x + s * 95 * math.cos(an), sh_y - 72 * math.sin(an) + 12),
                  (sh_x + s * 180 * math.cos(an), sh_y - 95 * math.sin(an) + 28)], 28)
        wave_pts = [(wx, -22 + 12 * math.sin(wx / 42.0 - t * 6.5)) for wx in range(-380, 381, 28)]
        pen.line(wave_pts, 14, (115, 195, 238), alpha=220)
        wave_pts2 = [(wx, -6 + 9 * math.sin(wx / 34.0 + t * 5.2)) for wx in range(-340, 341, 28)]
        pen.line(wave_pts2, 10, (215, 245, 255), alpha=200)
        for kd in range(4):
            dq = (t * 2.3 + kd * 0.25) % 1.0
            dx = -s * 220 + s * (kd % 2) * 390 + s * (1 - 2 * (kd % 2)) * dq * 65
            dy = -32 - math.sin(math.pi * dq) * 62
            pen.oval(dx, dy, 9, 12, (205, 242, 255), 4, alpha=int(230 * (1 - dq)))
        return


def draw(rig, height_px, action="idle", t=0.0, phase=0.0, moving=False, face=1, mood="flat",
         mouth=0.0, hold=None, head_turn=None, body_turn=1.0, cold_breath=False):
    """Render premultiplied RGBA sprite whose ground anchor (anchor_x, anchor_y) sits right on y=0 under the feet."""
    k = height_px / BODY
    ss = 2
    squash_x = max(0.24, min(1.0, abs(float(body_turn))))
    pen = _Pen(max(8, int(UW * k * ss)), max(8, int(UH * k * ss)), k * ss, squash_x=squash_x)
    mouth_amt = 0.78 if mouth is True else (0.0 if mouth is False or mouth is None else max(0.0, min(1.0, float(mouth))))

    # Automatic expressive mood pairing when mood=="flat" on inherently emotional actions!
    if mood == "flat":
        auto_moods = {
            "laugh": "laugh",
            "cry": "cry",
            "cry_wipe": "cry",
            "cheer": "happy",
            "dance": "happy",
            "panic": "scared",
            "facepalm": "tired",
            "yawn": "tired",
            "stretch": "smile",
        }
        mood = auto_moods.get(action, "flat")

    # Default held tools for specific actions when user didn't specify 'hold'
    if not hold:
        default_holds = {
            "eat": "meat",
            "drink": "bowl",
            "carry": "log",
            "chop": "axe",
            "swing_club": "club",
            "throw": "spear",
            "throw_spear": "spear",
            "stab": "spear",
            "hunt": "spear",
            "fish": "rod",
            "fish_catch": "rod",
            "shoot": "bow",
            "shoot_bow": "bow",
            "cut": "knife",
            "cook": "meat",
            "dig": "stick",
            "gather": "berries",
            "knap": "hammer",
            "craft": "hammer",
            "paint": "brush",
            "paint_wall": "brush",
            "sew": "knife",
            "firemake": "stick",
            "drum": "stick",
            "build": "hammer",
            "hammer_house": "hammer",
            "plant": "seed_pouch",
            "sow": "seed_pouch",
            "water_plant": "waterskin",
            "harvest": "wheat",
            "hoe": "hoe",
            "stir_pot": "ladle",
            "grill": "fish",
            "block": "shield",
            "duel": "club",
        }
        hold = default_holds.get(action)

    head_pitch = 0.0
    head_tilt = 0.0
    if head_turn is None:
        if action == "shake_head":
            head_turn = 0.88 * math.sin(t * 9.5)
        elif action in ("turn_head", "look_back"):
            q = 0.5 - 0.5 * math.cos(min(1.0, t / 0.55) * math.pi)
            head_turn = face * (0.85 - 1.70 * q)
        elif action == "look_front":
            head_turn = 0.0
        elif action == "climb_tree":
            head_turn = face * 0.25
            head_pitch = -14.0
        elif action == "disgust" or mood == "disgust":
            head_turn = -face * 0.45
        else:
            head_turn = face * 0.82
    if action == "nod":
        head_pitch = 20.0 * math.sin(t * 8.5)
    elif action in ("yawn", "stretch"):
        head_pitch = -14.0

    # Mood posture modifiers
    mood_lean = 0.0
    mood_drop = 0.0
    if mood in ("happy", "excited"):
        mood_drop = -abs(math.sin(t * 5.5)) * (16.0 if mood == "excited" else 10.0)
        head_pitch -= 6.0
    elif mood == "laugh" or action == "laugh":
        mood = "laugh"
        mood_lean = -face * 16.0
        mood_drop = math.sin(t * 13.0) * 10.0
        head_pitch -= 12.0
        head_tilt = -face * 8.0
    elif mood in ("shock", "scared"):
        mood_lean = -face * (14.0 if mood == "shock" else 22.0)
        mood_drop = 14.0
        head_tilt = -face * 5.0
    elif mood in ("sad", "cry") or action in ("cry", "cry_wipe"):
        mood_lean = face * 24.0
        mood_drop = 22.0
        head_pitch += 16.0
        head_tilt = face * 10.0
    elif mood == "angry":
        mood_lean = face * 20.0
        mood_drop = 8.0
        head_pitch += 6.0
    elif mood in ("stress", "tired"):
        mood_lean = face * 24.0
        mood_drop = 20.0
        head_pitch += 14.0
    elif mood == "disgust":
        mood_lean = -face * 22.0

    if action in ("sleep", "lie_down", "crawl", "swim"):
        _draw_horizontal_pose(pen, rig, action, face, mood, mouth_amt, hold, t, phase, head_turn, cold_breath)
        a = cv2.resize(pen.a, (max(4, pen.a.shape[1] // ss), max(4, pen.a.shape[0] // ss)), interpolation=cv2.INTER_AREA)
        return a, (a.shape[1] / 2.0, FOOT_Y * k)

    run = (action == "run" or (action == "panic" and moving)) and moving
    sneaking = action in ("crouch", "sneak", "hide")
    climbing_mt = action == "climb_mountain" and moving
    climbing_tr = action == "climb_tree"
    # Ground-seated actions: character's BUTT sits directly ON the ground (y = 0), NEVER floating on an invisible chair!
    ground_sit = action in ("sit", "eat", "cook", "grill", "stir_pot", "warm_hands", "fish", "firemake", "sew", "knap", "craft") and not moving
    seated_anchor = action in ("ride", "drive", "play_toy", "swing_play", "seesaw_play", "slide_play")
    # ZERO WALK-IN-PLACE: walking leg cycle ONLY runs when the character is ACTUALLY translating (`moving=True`)!
    walking = (bool(moving) and not seated_anchor and not ground_sit) or (climbing_tr and moving)
    breathe = math.sin(t * 2.2) * 5.0

    # ---- Legs ----
    legs = []
    for side in (0, 1):
        c = phase + side * math.pi
        if climbing_tr:
            lift = (32 * math.sin(c)) if moving else 0.0
            a1 = (-42 if side == 0 else 42) + lift * 0.4
            a2 = (18 if side == 0 else -18) - lift * 0.3
        elif climbing_mt:
            a1 = face * (22 + 34 * math.sin(c))
            a2 = a1 - face * (58 * max(0.0, math.cos(c)) + 16)
        elif action == "hide":
            a1 = face * (48 if side == 1 else 36)
            a2 = -face * (44 if side == 1 else 52)
        elif sneaking:
            sw = 20 * math.sin(c) if walking else 0.0
            a1 = face * (54 + sw) if side == 1 else face * (32 - sw)
            a2 = face * (-44 + sw * 0.5) if side == 1 else face * (-52 - sw * 0.5)
        elif walking:
            amp, bend = (46, 78) if run else (28, 46)
            a1 = face * amp * math.sin(c)
            a2 = a1 - face * bend * max(0.0, math.cos(c)) - face * 4
        elif ground_sit:
            # Placeholder angles; ground_sit draws exact grounded seated legs below (butt on y = 0!)
            a1, a2 = 0.0, 0.0
        elif action == "ride":
            # Straddling legs dangling down the animal's flank (butt sits directly on y = 0!)
            sw_r = 8 * math.sin(phase) if moving else 0
            a1 = face * (42 + sw_r if side == 1 else 26 - sw_r)
            a2 = -face * (18 if side == 1 else 28)
        elif action == "drive":
            # Seated inside cart / on bike saddle (pedaling when moving!)
            ped = 26 * math.sin(phase + side * math.pi) if moving else 0
            a1 = face * (72 + ped * 0.5)
            a2 = face * (12 + ped * 0.3)
        elif action in ("play_toy", "swing_play", "seesaw_play", "slide_play"):
            # Seated happily on swing / seesaw / slide with legs kicking forward!
            kick_p = 18 * math.sin(t * 6.5 + side * math.pi) if action != "slide_play" else 0
            a1 = face * (78 + kick_p * 0.4)
            a2 = face * (24 + kick_p * 0.6)
        elif action == "kick":
            k_ext = 0.5 + 0.5 * math.sin(t * 9.0)
            if side == (1 if face > 0 else 0):
                a1, a2 = face * (78 * k_ext + 20), face * (86 * k_ext + 10)
            else:
                a1, a2 = -face * 18, -face * 12
        elif action in ("fight", "punch", "duel", "block"):
            a1 = (-30 if side == 0 else 32) * face
            a2 = (-18 if side == 0 else 16) * face
        elif action in ("ko", "dizzy"):
            sw_k = 14 * math.sin(t * 4.5)
            a1 = (-18 if side == 0 else 18) + sw_k
            a2 = a1 * 0.4
        elif action in ("stab", "throw", "throw_spear", "dig", "chop", "cook", "grill", "plant", "sow", "fish_catch"):
            # Grounded athletic stance
            a1 = (-26 if side == 0 else 28) * face
            a2 = (-18 if side == 0 else 14) * face
        elif action == "gather":
            a1 = face * (28 if side == 1 else 16)
            a2 = -face * (18 if side == 1 else 24)
        elif action == "wake_up":
            q = min(1.0, t / 0.9)
            a1, a2 = face * (84 * (1 - q) + (-10 if side == 0 else 10) * q), face * -4 * (1 - q)
        elif action == "dance":
            d_sw = math.sin(t * 7.5 + side * math.pi)
            a1 = (-20 if side == 0 else 20) + 28 * d_sw
            a2 = a1 - 38 * max(0.0, d_sw * (1 if side else -1))
        elif action in ("trip", "fall"):
            # Dynamic stumble-and-pitch-forward fall!
            fl_q = min(1.0, t / 0.55)
            a1 = face * (-48 * fl_q if side == 0 else 36 * fl_q)
            a2 = face * (-72 * fl_q if side == 0 else -18 * fl_q)
        elif action in ("shiver", "cold"):
            shv = 6 * math.sin(t * 42.0 + side)
            a1 = face * (20 + shv if side == 1 else 14 - shv)
            a2 = -face * (22 if side == 1 else 18)
        elif action in ("tiptoe", "peek"):
            tt = 14 * math.sin(t * 4.5 + side * math.pi) if moving else 0
            a1 = face * (18 + tt if side == 1 else -14 + tt)
            a2 = face * (-24 if side == 1 else -28)
        elif action in ("hands_on_hips", "proud_pose", "present", "show_off", "arms_crossed"):
            # Confident wide natural stance
            a1 = (-18 if side == 0 else 20)
            a2 = a1 * 0.55
        elif mood == "scared":
            # Knock-kneed trembling legs
            a1 = (24 if side == 0 else 34) * face
            a2 = (-28 if side == 0 else -20) * face
        elif mood in ("shock", "angry", "excited"):
            a1 = (-24 if side == 0 else 24)
            a2 = a1 * 0.75
        else:
            # Organic slightly-asymmetric relaxed weight-shifted stance (never robotic symmetry!)
            sw_idle = math.sin(t * 1.7) * 3.5
            a1 = (-15 + sw_idle if side == 0 else 11 + sw_idle)
            a2 = (-8 + sw_idle * 0.5 if side == 0 else 6 + sw_idle * 0.5)
        legs.append((a1, a2))

    drop = [145.0 * math.cos(math.radians(a1)) + 145.0 * math.cos(math.radians(a2)) for a1, a2 in legs]
    flight = max(0.0, abs(math.sin(phase)) - 0.65) * 30.0 if run else 0.0
    # For seated_anchor (riding animal, driving cart/bike, sitting on swing/seesaw/slide) AND ground_sit (sitting on ground):
    # Anchor the HIP/BUTT directly on the seat/ground surface so the character NEVER floats on an invisible chair!
    if seated_anchor:
        hip_y = -18.0
    elif ground_sit:
        hip_y = -28.0
    else:
        hip_y = -12.0 - max(drop) - flight
    if action == "jump":
        q = (t % 1.05) / 1.05
        if q < 0.16:
            hip_y += math.sin(q / 0.16 * math.pi) * 35.0
        elif q < 0.88:
            air_q = (q - 0.16) / 0.72
            hip_y -= math.sin(math.pi * air_q) * 175.0
            legs = [(-36, 18), (36, -18)]
        else:
            hip_y += math.sin((q - 0.88) / 0.12 * math.pi) * 24.0

    lean = mood_lean + face * (
        96 if action in ("trip", "fall") else
        58 if run else
        52 if action in ("hide", "peek") else
        44 if sneaking else
        38 if action in ("gather", "firemake", "wash", "bow", "wai", "reach") else
        32 if climbing_mt else
        26 if action in ("dig", "stab", "push", "sew", "knap", "craft", "paddle", "row", "wave_torch", "scare_beast", "wipe_sweat", "carry_person", "piggyback") else
        -22 if action in ("pull", "throw", "throw_spear", "hands_on_hips", "proud_pose", "look_up", "point_up") else
        14 if walking else 0
    )
    # Speech-driven micro-emphasis & natural weight shift so characters feel alive!
    speech_bob = -mouth_amt * 7.5 if (mouth_amt > 0.10 and not walking) else 0.0
    hip_sway = math.sin(t * 1.7) * 6.5 if (not walking and not ground_sit and not seated_anchor) else 0.0
    if action in ("look_up", "point_up"):
        head_pitch -= 22.0
    elif action in ("bow", "wai", "beg", "pray"):
        head_pitch += 18.0
    elif mouth_amt > 0.12:
        head_tilt += face * math.sin(t * 6.5) * 4.5 * mouth_amt
    torso_h = 218.0 if (sneaking or ground_sit) else 250.0
    jitter = math.sin(t * 48.0) * (5.5 if action in ("shiver", "cold") else 3.5) if (mood in ("shock", "scared") or action in ("shiver", "cold")) else 0.0
    neck = (lean + hip_sway + jitter, hip_y - torso_h + breathe + mood_drop + speech_bob)

    if ground_sit:
        # True sitting ON THE GROUND (y = 0): butt rests flat on ground, one leg folded along ground, one knee bent up with foot planted on ground!
        back_side = 0 if face > 0 else 1
        front_side = 1 - back_side
        for i in (back_side, front_side):
            hip = (-30 + jitter if i == 0 else 30 + jitter, hip_y)
            if i == back_side:
                # Back leg folded comfortably flat along the ground (cross-legged / tucked)
                knee = (hip[0] + face * 102, -16.0)
                foot = (hip[0] + face * 18, -10.0)
                pen.line([hip, knee, foot], 30)
            else:
                # Front leg with knee bent up and foot planted firmly on the ground (y = -10)
                knee = (hip[0] + face * 108, -96.0)
                foot = (hip[0] + face * 168, -10.0)
                pen.line([hip, knee, foot], 30)
                pen.line([foot, (foot[0] + face * 42, -10.0)], 28)
    else:
        for i, (a1, a2) in enumerate(legs):
            hip = (-34 + jitter if i == 0 else 34 + jitter, hip_y)
            pts = _joint(*hip, a1, a2, 145, 145)
            pen.line(pts, 30)
            fx_l, fy_l = pts[-1]
            pen.line([(fx_l, fy_l), (fx_l + face * 46, fy_l)], 28)

    # ---- Arms (organic breathing sway + fluid follow-through elbow lag!) ----
    idle_sw = math.sin(t * 2.1) * 5.0
    arms = [(-26 - idle_sw, -10 - idle_sw * 0.6), (28 + idle_sw, 16 + idle_sw * 0.6)]
    lead = 1 if face > 0 else 0
    back = 1 - lead
    sign = 1 if lead else -1

    if climbing_tr:
        arms[0] = (-145 + 24 * math.sin(phase), -168 + 16 * math.sin(phase - 0.35))
        arms[1] = (145 + 24 * math.sin(phase + math.pi), 168 + 16 * math.sin(phase + math.pi - 0.35))
    elif climbing_mt:
        for i in (0, 1):
            a = face * (45 + 42 * math.sin(phase + (i + 1) * math.pi))
            arms[i] = (a, a + face * (52 + 12 * math.sin(phase - 0.4 + i * math.pi)))
    elif walking and action not in ("panic", "carry"):
        amp = 70 if run else (24 if sneaking else 34)
        for i in (0, 1):
            a = -face * amp * math.sin(phase + i * math.pi)
            lag = -face * (amp * 0.35) * math.sin(phase - 0.42 + i * math.pi)
            arms[i] = (a, a + lag + face * (68 if run else 28))

    # Action-specific arm choreography (including 22 new natural poses!)
    if action == "talk":
        # Expressive two-hand conversational gesturing synced to speech!
        emp = 0.65 + 0.55 * mouth_amt
        arms[lead] = (sign * (52 + 24 * emp * math.sin(t * 5.1)), sign * (122 + 34 * emp * math.sin(t * 5.1 - 0.55)))
        arms[back] = (sign * (22 + 14 * emp * math.sin(t * 3.7 + 1.1)), sign * (68 + 20 * emp * math.sin(t * 3.7 + 0.5)))
    elif action in ("hands_on_hips", "proud_pose"):
        # Confident hands-on-hips elbows akimbo!
        arms = [(-62, 18), (62, -18)]
    elif action == "arms_crossed":
        # Arms folded firmly across chest!
        arms = [(-38, 72), (38, -72)]
    elif action in ("hug", "comfort"):
        # Warm reaching embrace arms!
        hg = 8 * math.sin(t * 3.2)
        arms[lead] = (sign * (74 + hg), sign * (108 + hg))
        arms[back] = (sign * (58 - hg), sign * (96 - hg))
    elif action in ("shiver", "cold"):
        # Hugging self tightly while shivering!
        shv = 10 * math.sin(t * 38.0)
        arms = [(-34 + shv * 0.4, 88 + shv), (34 - shv * 0.4, -88 - shv)]
        cold_breath = True
    elif action == "shrug":
        # Classic "I don't know" palms-up shoulder shrug!
        arms = [(-74, -124), (74, 124)]
    elif action in ("clap", "applaud"):
        # Rhythmic happy hand clapping in front of chest!
        cl = abs(math.sin(t * 11.0)) * 28
        arms[lead] = (sign * (46 + cl * 0.4), sign * (112 - cl))
        arms[back] = (sign * (42 + cl * 0.4), sign * (106 - cl))
    elif action in ("bow", "wai", "beg", "pray"):
        # Respectful Thai wai / palms pressed together at chest/chin!
        arms[lead] = (sign * 44, sign * 136)
        arms[back] = (sign * 36, sign * 130)
    elif action in ("trip", "fall"):
        # Flailing arms forward while tumbling!
        fl = 24 * math.sin(t * 18.0)
        arms[lead] = (sign * (118 + fl), sign * (132 + fl))
        arms[back] = (sign * (86 - fl), sign * (104 - fl))
    elif action in ("paddle", "row"):
        # Vigorous rowing / paddling strokes!
        st = 36 * math.sin(t * 6.8)
        arms[lead] = (sign * (62 + st), sign * (96 + st * 0.7))
        arms[back] = (sign * (48 + st * 0.8), sign * (82 + st * 0.5))
    elif action in ("wave_torch", "scare_beast"):
        # Wide dramatic circular torch-waving to scare predators!
        wt = 44 * math.sin(t * 9.5)
        arms[lead] = (sign * (112 + wt), sign * (148 + wt * 0.8))
        arms[back] = (-sign * 48, -sign * 84)
    elif action in ("lift", "carry_child"):
        # Cradling / lifting arms in front of chest!
        arms[lead] = (sign * 66, sign * 112)
        arms[back] = (sign * 54, sign * 102)
    elif action in ("carry_person", "piggyback"):
        # Reaching back to support the person riding piggyback!
        arms = [(-sign * 34, -sign * 72), (-sign * 26, -sign * 64)]
    elif action == "reach":
        # Extending both hands out to pull someone up!
        rc = 10 * math.sin(t * 4.5)
        arms[lead] = (sign * (98 + rc), sign * (106 + rc))
        arms[back] = (sign * (82 + rc), sign * (92 + rc))
    elif action == "wipe_sweat":
        # Wiping brow with lead hand, back hand resting on knee/hip!
        ws = 16 * math.sin(t * 6.5)
        arms[lead] = (sign * 78, sign * (164 + ws))
        arms[back] = (-sign * 42, sign * 16)
    elif action == "rub_eyes":
        # Sleepy morning eye-rubbing!
        rb = 12 * math.sin(t * 7.5)
        arms[lead] = (sign * 56, sign * (158 + rb))
        arms[back] = (sign * 44, sign * (150 - rb))
    elif action in ("tiptoe", "peek"):
        arms[lead] = (sign * 48, sign * 124)
        arms[back] = (-sign * 34, -sign * 68)
    elif action in ("present", "show_off"):
        # Proudly holding up catch / presenting with open arms!
        pr_b = 10 * math.sin(t * 4.5)
        arms[lead] = (sign * (108 + pr_b), sign * (146 + pr_b))
        arms[back] = (-sign * 54, -sign * 92)
    elif action == "whisper":
        arms[lead] = (sign * 52, sign * 144)
        arms[back] = (-sign * 22, -sign * 10)
    elif action in ("point_up", "look_up"):
        arms[lead] = (sign * 136, sign * 158)
        arms[back] = (-sign * 32, -sign * 18)
    elif action == "point":
        arms[lead] = (sign * 92, sign * (95 + 4 * math.sin(t * 4)))
        arms[back] = (-sign * 42, sign * 12)
    elif action == "wave":
        arms[lead] = (sign * 116, sign * (156 + 32 * math.sin(t * 10 - 0.3)))
        arms[back] = (-sign * 36, -sign * 16)
    elif action in ("cheer", "jump"):
        w = 15 * math.sin(t * 11)
        arms = [(-115 - w, -158 - w), (115 + w, 158 + w)]
    elif action in ("stretch", "wake_up"):
        w = 12 * math.sin(t * 3.5)
        arms = [(-135 - w, -168), (135 + w, 168)]
    elif action == "yawn":
        arms[lead] = (sign * 65, sign * 158)
        arms[back] = (-sign * 24, -sign * 14)
    elif action == "wash":
        rub = 16 * math.sin(t * 9.0)
        arms[lead] = (sign * 56, sign * (148 + rub))
        arms[back] = (sign * 42, sign * (142 - rub))
    elif action == "facepalm":
        arms[lead] = (sign * 72, sign * 164)
    elif action == "hide":
        arms[lead] = (sign * 68, sign * 148)
        arms[back] = (sign * 52, sign * 136)
    elif action == "panic":
        arms = [(-106 + 20 * math.sin(t * 17), -150 + 32 * math.sin(t * 21)),
                (106 + 20 * math.sin(t * 19 + 2), 150 + 32 * math.sin(t * 23 + 1))]
    elif action == "think":
        arms[lead] = (sign * 42, sign * (-166 + 4 * math.sin(t * 3)))
    elif action == "laugh" or mood == "laugh":
        b = 14 * math.sin(t * 13)
        arms[lead] = (sign * (36 + b), sign * (-58 + b))
        arms[back] = (-sign * (36 + b), sign * (52 + b))
    elif action in ("cry", "cry_wipe") or mood == "cry":
        w = 10 * math.sin(t * 8)
        arms[lead] = (sign * 56, sign * (158 + w))
    elif action == "carry":
        arms = [(-82, -158), (82, 158)]
    elif action == "eat":
        ec = 0.5 + 0.5 * math.sin(t * 4.4)
        arms[lead] = (sign * (48 + 28 * ec), sign * (102 + 64 * ec))
        mouth_amt = max(mouth_amt, 0.85 * ec if ec > 0.65 else 0.45 * abs(math.sin(t * 15)))
    elif action == "drink":
        dc = min(1.0, 0.65 + 0.35 * math.sin(t * 2.4))
        arms[lead] = (sign * (52 + 20 * dc), sign * (115 + 52 * dc))
        head_pitch -= 12.0 * dc
        mouth_amt = max(mouth_amt, 0.45 * dc)
    elif action in ("chop", "swing_club"):
        sw = math.sin(t * 6.5)
        ang1 = 142 - 75 * max(0.0, sw) if sw < 0 else 142 - 108 * sw
        arms[lead] = (sign * ang1, sign * (ang1 + 30))
        arms[back] = (sign * (ang1 - 18), sign * (ang1 + 18))
    elif action in ("throw", "throw_spear", "hunt"):
        aim = 10 * math.sin(t * 3.5)
        arms[lead] = (sign * (125 + aim), sign * (162 + aim))
        arms[back] = (sign * 78, sign * 92)
    elif action == "stab":
        jab = 16 * max(0.0, math.sin(t * 6.0))
        arms[lead] = (sign * (74 + jab), sign * (92 + jab * 0.5))
        arms[back] = (sign * (52 + jab), sign * (86 + jab * 0.5))
    elif action in ("fish", "fish_catch"):
        bob_r = 8 * math.sin(t * 2.8)
        arms[lead] = (sign * (68 + bob_r), sign * (96 + bob_r))
        arms[back] = (sign * 52, sign * 84)
    elif action in ("shoot", "shoot_bow"):
        arms[lead] = (sign * 88, sign * 90)
        pull = 12 * math.sin(t * 3.0)
        arms[back] = (sign * (55 - pull), sign * (145 + pull))
    elif action == "cook":
        st = 8 * math.sin(t * 3.5)
        arms[lead] = (sign * (68 + st), sign * (88 + st))
        arms[back] = (sign * 46, sign * 78)
    elif action == "firemake":
        rub = 12 * math.sin(t * 14.0)
        arms[lead] = (sign * (58 + rub * 0.4), sign * (74 + rub))
        arms[back] = (sign * (52 - rub * 0.4), sign * (70 - rub))
    elif action == "sew":
        st = 22 * math.sin(t * 7.5)
        arms[lead] = (sign * (54 + st * 0.5), sign * (112 + st))
        arms[back] = (sign * 48, sign * 84)
    elif action == "cut":
        sl = 24 * math.sin(t * 8.0)
        arms[lead] = (sign * (54 + sl * 0.5), sign * (84 + sl))
        arms[back] = (sign * 34, sign * 62)
    elif action == "drum":
        bt = 28 * math.sin(t * 11.0)
        arms[lead] = (sign * (58 + bt * 0.5), sign * (88 + bt))
        arms[back] = (sign * (54 - bt * 0.5), sign * (84 - bt))
    elif action == "warm_hands":
        rub = 12 * math.sin(t * 7.0)
        arms[lead] = (sign * 64, sign * (98 + rub))
        arms[back] = (sign * 56, sign * (92 - rub))
    elif action in ("knap", "craft"):
        hit = abs(math.sin(t * 9.0)) * 38
        arms[lead] = (sign * (62 + hit * 0.5), sign * (126 - hit))
        arms[back] = (sign * 46, sign * 82)
    elif action in ("paint", "paint_wall"):
        br_y = 24 * math.sin(t * 5.2)
        arms[lead] = (sign * (74 + br_y * 0.4), sign * (98 + br_y))
    elif action == "dig":
        dg = 18 * math.sin(t * 5.5)
        arms[lead] = (sign * (48 + dg), sign * (72 + dg))
        arms[back] = (sign * (36 + dg), sign * (64 + dg))
    elif action == "gather":
        dg = 18 * math.sin(t * 4.5)
        arms[lead] = (sign * (26 + dg), sign * (38 + dg))
    elif action == "dance":
        dw = 35 * math.sin(t * 7.5)
        arms = [(-98 + dw, -142 + dw), (98 + dw, 142 + dw)]
    elif action == "push":
        arms = [(sign * 78, sign * 92), (sign * 72, sign * 86)]
    elif action == "pull":
        arms = [(sign * 58, sign * 38), (sign * 50, sign * 30)]
    elif action in ("build", "hammer_house", "hoe"):
        sw_b = math.sin(t * 8.0)
        a_b = 128 - 82 * max(0.0, sw_b)
        arms[lead] = (sign * a_b, sign * (a_b + 36))
        arms[back] = (sign * 42, sign * 76)
    elif action in ("plant", "sow", "water_plant"):
        sc_p = 18 * math.sin(t * 5.5)
        arms[lead] = (sign * (54 + sc_p), sign * (68 + sc_p))
        arms[back] = (sign * 34, sign * 62)
    elif action in ("harvest", "stir_pot", "grill"):
        st_p = 20 * math.sin(t * 5.0)
        arms[lead] = (sign * (62 + st_p), sign * (92 + st_p))
        arms[back] = (sign * 46, sign * 78)
    elif action in ("ride", "drive"):
        bob_r = 10 * math.sin(t * 7.5)
        arms[lead] = (sign * (66 + bob_r), sign * (96 + bob_r))
        arms[back] = (sign * (52 - bob_r * 0.5), sign * (82 - bob_r * 0.5))
    elif action == "swing_play":
        # Both hands reaching up gripping the vine swing ropes!
        arms = [(-112, -162), (112, 162)]
    elif action == "seesaw_play":
        # Leaning forward gripping the seesaw log!
        arms = [(sign * 56, sign * 72), (sign * 46, sign * 62)]
    elif action in ("play_toy", "slide_play"):
        w_p = 18 * math.sin(t * 8.0)
        arms = [(-112 - w_p, -152 - w_p), (112 + w_p, 152 + w_p)]
    elif action in ("fight", "punch"):
        # Alternating rapid cartoon punches!
        p1 = 0.5 + 0.5 * math.sin(t * 14.0)
        p2 = 0.5 + 0.5 * math.sin(t * 14.0 + math.pi)
        arms[lead] = (sign * (48 + 46 * p1), sign * (128 - 34 * p1))
        arms[back] = (sign * (42 + 44 * p2), sign * (124 - 34 * p2))
    elif action == "kick":
        arms = [(-62, -110), (62, 110)]
    elif action == "block":
        arms[lead] = (sign * 78, sign * 135)
        arms[back] = (-sign * 38, -sign * 72)
    elif action == "duel":
        du = 42 * math.sin(t * 10.0)
        arms[lead] = (sign * (95 + du), sign * (132 + du))
        arms[back] = (-sign * 46, -sign * 88)
    elif action == "dodge":
        arms = [(-74, -125), (74, 125)]
    elif action in ("ko", "dizzy"):
        sw_a = 18 * math.sin(t * 4.5)
        arms = [(-38 + sw_a, -18 + sw_a), (38 + sw_a, 18 + sw_a)]
    elif mood == "confused":
        # Scratching top of head!
        arms[lead] = (sign * 75, sign * 165)
    elif mood == "love":
        arms = [(sign * 34, sign * 115), (sign * 26, sign * 105)]
    elif mood == "disgust":
        arms = [(sign * 68, sign * 92), (sign * 54, sign * 80)]
    elif mood == "excited":
        arms[lead] = (sign * 118, sign * 162)
    elif mood == "sad":
        arms[lead] = (sign * 38, sign * 155)
        arms[back] = (-sign * 12, -sign * 4)
    elif mood == "shock" and not walking:
        arms = [(-86, -104), (86, 104)]
    elif mood == "scared" and not walking:
        arms = [(sign * 38, sign * 128), (sign * 28, sign * 118)]
    elif mood == "angry" and not walking:
        arms = [(sign * 58, sign * 92), (sign * 42, sign * 78)]
    elif mood == "happy" and not walking and not hold:
        arms = [(-58, -72), (58, 72)]

    if hold and action in ("idle", "walk", "run", "talk", "sneak", "crouch", "climb_mountain"):
        arms[lead] = (sign * (58 + 7 * math.sin(phase)), sign * 106)

    sh_drop = 14.0 if mood in ("sad", "cry", "tired", "stress") else (-10.0 if mood in ("shock", "scared") else 0.0)
    hands = []
    for i, (a1, a2) in enumerate(arms):
        sh = (neck[0] + (-52 if i == 0 else 52), neck[1] + 40 + sh_drop)
        hands.append(_joint(*sh, a1, a2, 118, 112))

    # Back arm
    pen.line(hands[back], 27)

    # ---- Animal-Hide Tunic ----
    hide = tuple(rig.get("hide", [218, 136, 48]))
    nx, ny = neck
    hy = hip_y + 34
    sway = face * 10 * math.sin(phase * 2) if walking else 0
    pen.poly([
        (nx - 66, ny + 8), (nx + 50, ny), (104 + sway, hy), (62 + sway, hy - 22), (34 + sway, hy + 22),
        (0 + sway, hy - 14), (-36 + sway, hy + 24), (-62 + sway, hy - 14), (-102 + sway, hy + 4),
    ], hide)
    for sx_p, sy_p in ((-30, .25), (26, .38), (-12, .60), (40, .72), (-48, .76), (8, .15)):
        pen.oval(nx * (1 - sy_p) + sx_p, ny + (hy - ny) * sy_p, 12, 8.5, (58, 36, 20), 0)
    if rig.get("necklace"):
        pen.arc(nx - 4, ny + 6, 48, 22, 15, 165, 7, WOOD_DARK)
        for tx_off, ty_off in ((-24, 24), (0, 29), (24, 24)):
            pen.poly([(nx + tx_off - 6, ny + ty_off), (nx + tx_off + 6, ny + ty_off), (nx + tx_off, ny + ty_off + 20)], BONE_COL, 4)

    # ---- Head & Expressive Face ----
    hx, hyc = nx + face * 6, neck[1] - 135
    _draw_head_and_face(pen, rig, hx, hyc, face, mood, mouth_amt, t, phase, head_turn, head_pitch, head_tilt,
                        cold_breath=cold_breath, action=action)

    # ---- Front Arm & Held Tool/Prop ----
    prop_hand = hands[lead][-1]
    if action in ("throw", "throw_spear", "hunt") and hold in ("spear", "harpoon"):
        # Horizontal spear aimed forward over shoulder!
        sx_p, sy_p = prop_hand
        pen.line([(sx_p - sign * 190, sy_p + 18), (sx_p + sign * 255, sy_p - 24)], 20, WOOD_COL)
        pen.poly([(sx_p + sign * 245, sy_p - 44), (sx_p + sign * 325, sy_p - 28), (sx_p + sign * 245, sy_p - 6)], STONE_LIGHT, 8)
        pen.line(hands[lead], 27)
    elif action == "stab" and hold in ("spear", "harpoon"):
        sx_p, sy_p = prop_hand
        pen.line([(sx_p - sign * 220, sy_p - 18), (sx_p + sign * 260, sy_p + 22)], 20, WOOD_COL)
        pen.poly([(sx_p + sign * 250, sy_p + 2), (sx_p + sign * 335, sy_p + 26), (sx_p + sign * 250, sy_p + 44)], STONE_LIGHT, 8)
        pen.line(hands[lead], 27)
    elif action == "cook":
        # Long wooden skewer stick roasting meat forward over fire!
        sx_p, sy_p = prop_hand
        pen.line([(sx_p - sign * 30, sy_p - 12), (sx_p + sign * 235, sy_p + 48)], 14, WOOD_COL)
        pen.oval(sx_p + sign * 215, sy_p + 44, 52, 34, (176, 78, 40), 9)
        pen.line(hands[lead], 27)
    elif action == "firemake":
        sx_p, sy_p = prop_hand
        pen.line([(sx_p + sign * 18, sy_p - 95), (sx_p + sign * 18, -8)], 18, WOOD_COL)
        # Smoke & ember glow at base of fire-drill!
        sq = (t * 1.6) % 1.0
        pen.oval(sx_p + sign * 18, -14, 18, 8, (242, 118, 38), 0)
        pen.oval(sx_p + sign * 18 + math.sin(t * 6) * 14, -45 - sq * 85, 16 + sq * 18, 12 + sq * 14, (210, 210, 210), 0, alpha=int(160 * (1 - sq)))
        pen.line(hands[lead], 27)
    elif action == "wash":
        pen.line(hands[lead], 27)
        for kw in range(3):
            wq = (t * 2.5 + kw * 0.33) % 1.0
            pen.oval(hx + sign * (45 + kw * 22), hyc + 65 + wq * 95, 7, 11, (125, 206, 250), 4)
    elif action == "carry":
        pen.line(hands[lead], 27)
        _prop(pen, hold or "log", (hx, hyc - 188), sign, t)
    elif action in ("carry_child", "lift"):
        # Draw a cute mini prehistoric child cradled right in the carrier's arms!
        bx_c, by_c = prop_hand[0] - sign * 18, prop_hand[1] - 10
        pen.poly([(bx_c - sign * 58, by_c + 24), (bx_c + sign * 36, by_c + 12),
                  (bx_c + sign * 28, by_c + 64), (bx_c - sign * 52, by_c + 66)], (232, 146, 128), 8)
        pen.oval(bx_c + sign * 26, by_c - 18, 64, 64, SKIN, 9)
        pen.poly([(bx_c + sign * 14, by_c - 78), (bx_c + sign * 30, by_c - 114), (bx_c + sign * 44, by_c - 76)], (52, 32, 20), 6)
        pen.arc(bx_c + sign * 10, by_c - 22, 12, 10, 195, 345, 7)
        pen.arc(bx_c + sign * 46, by_c - 22, 12, 10, 195, 345, 7)
        pen.arc(bx_c + sign * 28, by_c + 2, 18, 12, 15, 165, 7)
        pen.line(hands[lead], 27)
    elif action in ("carry_person", "piggyback"):
        # Draw a companion piggybacking on the carrier's back!
        px_b, py_b = neck[0] - sign * 88, neck[1] + 24
        pen.poly([(px_b - 48, py_b + 20), (px_b + 48, py_b + 20), (px_b + 62, py_b + 148), (px_b - 58, py_b + 148)], (152, 118, 86), 9)
        pen.oval(px_b - sign * 6, py_b - 58, 96, 96, SKIN, 10)
        pen.line([(px_b + sign * 36, py_b + 42), (neck[0] + sign * 12, neck[1] + 54)], 22)
        pen.line([(px_b + sign * 16, py_b + 140), (neck[0] + sign * 38, hip_y - 24)], 24)
        pen.oval(px_b + sign * 18, py_b - 64, 10, 10, INK, 0)
        pen.oval(px_b + sign * 52, py_b - 64, 10, 10, INK, 0)
        pen.arc(px_b + sign * 34, py_b - 34, 22, 14, 15, 165, 8)
        pen.line(hands[lead], 27)
    elif action in ("knap", "craft"):
        _prop(pen, "flint", hands[back][-1], sign, t)
        _prop(pen, hold or "hammer", prop_hand, sign, t)
        pen.line(hands[lead], 27)
        if abs(math.sin(t * 9.0)) < 0.28:
            sx_c, sy_c = (prop_hand[0] + hands[back][-1][0]) / 2, (prop_hand[1] + hands[back][-1][1]) / 2
            for ang in (-40, -90, -140, 20):
                ra = math.radians(ang)
                pen.line([(sx_c, sy_c), (sx_c + 34 * math.cos(ra), sy_c + 34 * math.sin(ra))], 7, (255, 220, 75))
    elif action == "drum":
        _prop(pen, "drumstick", hands[back][-1], sign, t)
        _prop(pen, "drumstick", prop_hand, sign, t)
        pen.line(hands[lead], 27)
    else:
        # Dynamic cartoon motion-smear arc on fast energetic swings (makes animation look fluid & punchy!)
        if action in ("chop", "swing_club", "fight", "punch", "duel", "wave_torch", "kick", "trip"):
            sh_lead = hands[lead][0]
            if abs(math.sin(t * 9.0)) > 0.55:
                pen.arc(sh_lead[0] + sign * 32, sh_lead[1] - 18, 175, 165, -75 if sign > 0 else 105, 45 if sign > 0 else 255, 22, (255, 250, 218), alpha=150)
        if hold:
            bias = -45 if (action in ("chop", "swing_club") and math.sin(t * 6.5) > 0.3) else 0
            _prop(pen, hold, prop_hand, sign, t, angle_bias=bias)
        pen.line(hands[lead], 27)

    a = cv2.resize(pen.a, (max(4, pen.a.shape[1] // ss), max(4, pen.a.shape[0] // ss)), interpolation=cv2.INTER_AREA)
    return a, (a.shape[1] / 2.0, FOOT_Y * k)


def _prop(pen, name, at, s, t, angle_bias=0):
    """Draw 37+ distinct prehistoric tools, weapons, food, daily items & custom learned PNG held items."""
    x, y = at
    if name in CUSTOM_HOLD_SPRITES:
        from . import learn
        img_path, sc_f = CUSTOM_HOLD_SPRITES[name]
        h_px = max(12, int(230 * sc_f * pen.k))
        spr, _ = learn.load_custom_png(img_path, h_px, flip=(s < 0))
        if angle_bias:
            sh_s, sw_s = spr.shape[:2]
            rot_m = cv2.getRotationMatrix2D((sw_s / 2.0, sh_s / 2.0), -s * angle_bias, 1.0)
            spr = cv2.warpAffine(spr, rot_m, (sw_s, sh_s), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        px_c, py_c = pen._tx(x, y)
        sh_s, sw_s = spr.shape[:2]
        x0, y0 = int(px_c - sw_s * 0.35), int(py_c - sh_s * 0.72)
        H_p, W_p = pen.a.shape[:2]
        sx0, sy0 = max(0, -x0), max(0, -y0)
        dx0, dy0 = max(0, x0), max(0, y0)
        cw = min(sw_s - sx0, W_p - dx0)
        ch = min(sh_s - sy0, H_p - dy0)
        if cw > 0 and ch > 0:
            src_roi = spr[sy0:sy0 + ch, sx0:sx0 + cw].astype(np.float32)
            dst_roi = pen.a[dy0:dy0 + ch, dx0:dx0 + cw].astype(np.float32)
            a_inv = 1.0 - src_roi[:, :, 3:4] / 255.0
            pen.a[dy0:dy0 + ch, dx0:dx0 + cw] = np.clip(src_roi + dst_roi * a_inv, 0, 255).astype(np.uint8)
        return

    def rp(pts):
        return _rot(pts, x, y, s * angle_bias) if angle_bias else pts

    if name in ("axe", "stone_axe"):
        pen.line(rp([(x - s * 16, y + 66), (x + s * 38, y - 168)]), 22, WOOD_COL)
        hx_a, hy_a = x + s * 32, y - 142
        blade = [
            (hx_a - s * 18, hy_a - 22), (hx_a + s * 98, hy_a - 44),
            (hx_a + s * 112, hy_a - 8), (hx_a + s * 96, hy_a + 36), (hx_a - s * 16, hy_a + 16),
        ]
        pen.poly(rp(blade), STONE_COL, 9)
        pen.poly(rp([(hx_a + s * 82, hy_a - 38), (hx_a + s * 108, hy_a - 8), (hx_a + s * 80, hy_a + 28)]), STONE_LIGHT, 5)
        pen.line(rp([(hx_a - s * 12, hy_a - 20), (hx_a + s * 18, hy_a + 16)]), 10, ROPE_COL)
        pen.line(rp([(hx_a - s * 10, hy_a + 16), (hx_a + s * 18, hy_a - 20)]), 10, ROPE_COL)

    elif name == "hand_axe":
        pts = [(x, y - 92), (x + s * 44, y - 40), (x + s * 36, y + 22), (x, y + 36), (x - s * 36, y + 18), (x - s * 40, y - 38)]
        pen.poly(rp(pts), STONE_COL, 9)

    elif name == "club":
        pts = [
            (x - s * 10, y + 24), (x + s * 6, y - 10), (x + s * 32, y - 175),
            (x + s * 68, y - 208), (x + s * 110, y - 184), (x + s * 86, y - 20), (x + s * 18, y + 22),
        ]
        pen.poly(rp(pts), WOOD_COL, 10)
        pen.oval(*rp([(x + s * 72, y - 154)])[0], 14, 10, WOOD_DARK, 6)
        pen.oval(*rp([(x + s * 54, y - 92)])[0], 11, 8, WOOD_DARK, 5)

    elif name in ("wood", "branch", "stick"):
        pen.line(rp([(x - s * 16, y + 72), (x + s * 18, y - 55), (x + s * 44, y - 188)]), 20, WOOD_COL)
        pen.line(rp([(x + s * 22, y - 82), (x + s * 74, y - 132)]), 14, WOOD_COL)
        pen.line(rp([(x + s * 30, y - 126), (x - s * 12, y - 166)]), 12, WOOD_COL)

    elif name == "drumstick":
        pen.line([(x - s * 10, y + 10), (x + s * 115, y + 38)], 15, WOOD_COL)
        pen.oval(x + s * 120, y + 40, 16, 16, WOOD_DARK, 6)

    elif name == "log":
        # Thick round tree log with visible end-grain rings (matches Image 4 'log' & Image 5 'carry'!)
        pen.poly([(x - 165, y - 38), (x + 165, y - 38), (x + 165, y + 38), (x - 165, y + 38)], WOOD_COL, 10)
        pen.oval(x + 165, y, 22, 38, (198, 156, 102), 9)
        pen.oval(x + 165, y, 10, 18, WOOD_COL, 5)
        pen.line([(x - 110, y - 14), (x + 85, y - 14)], 6, WOOD_DARK)
        pen.line([(x - 75, y + 16), (x + 115, y + 16)], 6, WOOD_DARK)

    elif name == "firewood":
        for dy_f, dx_f in ((-26, -8), (0, 12), (-14, 24)):
            pen.poly([(x - 85 + dx_f, y + dy_f - 18), (x + 85 + dx_f, y + dy_f - 18),
                      (x + 85 + dx_f, y + dy_f + 16), (x - 85 + dx_f, y + dy_f + 16)], WOOD_COL, 8)
            pen.oval(x + 85 + dx_f, y + dy_f - 1, 12, 17, (198, 154, 98), 7)
        pen.line([(x - 8, y - 48), (x - 8, y + 22)], 12, ROPE_COL)
        pen.line([(x + 22, y - 48), (x + 22, y + 22)], 12, ROPE_COL)

    elif name == "spear":
        pen.line(rp([(x - s * 38, y + 205), (x + s * 48, y - 275)]), 20, WOOD_COL)
        pen.poly(rp([(x + s * 24, y - 262), (x + s * 64, y - 375), (x + s * 76, y - 252)]), STONE_LIGHT, 9)
        pen.line(rp([(x + s * 34, y - 256), (x + s * 58, y - 248)]), 11, ROPE_COL)
        sw = math.sin(t * 7) * 10
        pen.line(rp([(x + s * 54, y - 246), (x + s * (78 + sw), y - 210)]), 9, RED_BAND)

    elif name == "harpoon":
        pen.line(rp([(x - s * 45, y + 185), (x + s * 44, y - 255)]), 20, WOOD_COL)
        pts = [
            (x + s * 40, y - 248), (x + s * 66, y - 372), (x + s * 76, y - 318),
            (x + s * 58, y - 316), (x + s * 70, y - 278), (x + s * 50, y - 276), (x + s * 52, y - 244),
        ]
        pen.poly(rp(pts), BONE_COL, 8)

    elif name in ("hammer", "stone_hammer"):
        pen.line(rp([(x - s * 14, y + 60), (x + s * 42, y - 148)]), 22, WOOD_COL)
        hx_m, hy_m = rp([(x + s * 42, y - 148)])[0]
        pen.oval(hx_m, hy_m, 58, 40, STONE_COL, 10)

    elif name in ("knife", "stone_knife"):
        pen.line(rp([(x - s * 8, y + 26), (x + s * 14, y - 24)]), 22, WOOD_COL)
        blade = [(x + s * 4, y - 24), (x + s * 38, y - 135), (x + s * 52, y - 24)]
        pen.poly(rp(blade), STONE_LIGHT, 9)

    elif name in ("rod", "fishing_rod"):
        # Prehistoric bamboo/wood fishing rod + hanging line + red berry bobber!
        tip_x, tip_y = x + s * 185, y - 315
        pen.line([(x - s * 18, y + 36), (tip_x, tip_y)], 16, WOOD_COL)
        sw = math.sin(t * 3.2) * 14
        bob_x, bob_y = tip_x + sw, y + 38 + math.sin(t * 5.0) * 10
        pen.line([(tip_x, tip_y), (bob_x, bob_y)], 5, (230, 226, 214))
        pen.oval(bob_x, bob_y, 16, 16, RED_BAND, 7)

    elif name in ("brush", "paint_brush"):
        # Wooden handle + animal-hair bristles dipped in red-ochre cave paint!
        pen.line(rp([(x - s * 12, y + 46), (x + s * 26, y - 92)]), 18, WOOD_COL)
        bx_p, by_p = rp([(x + s * 32, y - 118)])[0]
        pen.poly([(bx_p - 16, by_p + 28), (bx_p - 22, by_p - 24), (bx_p + 18, by_p - 34), (bx_p + 20, by_p + 24)], (196, 62, 42), 8)

    elif name == "bow":
        bow_pts = [(x + s * (8 + 76 * math.sin(math.pi * k / 10)), y - 175 + 350 * k / 10) for k in range(11)]
        pen.line(bow_pts, 20, WOOD_COL)
        pen.line([bow_pts[0], (x + s * 8, y), bow_pts[-1]], 7, (226, 218, 202))

    elif name == "shield":
        pen.oval(x + s * 36, y - 30, 68, 118, (192, 134, 66), 12)
        for dx, dy in ((20, -75), (52, -20), (26, 35)):
            pen.oval(x + s * dx, y + dy, 12, 9, (64, 40, 22), 0)

    elif name == "torch":
        pen.line([(x - s * 14, y + 66), (x + s * 24, y - 118)], 24, WOOD_COL)
        f = math.sin(t * 17) * 14
        cx, cy = x + s * 26, y - 126
        pen.poly([(cx - 46, cy), (cx - 32, cy - 76), (cx + f, cy - 182), (cx + 32, cy - 80), (cx + 48, cy), (cx, cy + 24)], (242, 131, 43))
        pen.poly([(cx - 20, cy + 4), (cx + f * 0.5, cy - 96), (cx + 22, cy + 4)], (255, 214, 77), 0)

    elif name == "fish":
        wig = math.sin(t * 13) * 18
        pen.poly([(x + s * 148, y - 16), (x + s * 208, y - 64 + wig), (x + s * 208, y + 32 + wig)], (86, 146, 182))
        pen.oval(x + s * 74, y - 16, 92, 46, (112, 176, 210))
        pen.oval(x + s * 24, y - 26, 9, 9, INK, 0)

    elif name == "meat":
        pen.line([(x, y + 48), (x + s * 36, y - 118)], 24, BONE_COL)
        for bx, by in ((x - 10, y + 48), (x + 12, y + 52)):
            pen.oval(bx, by, 15, 15, BONE_COL, 6)
        pen.oval(x + s * 28, y - 78, 64, 82, (182, 82, 44), 10)
        pen.oval(x + s * 14, y - 96, 24, 38, (214, 114, 66), 0)

    elif name == "waterskin":
        # Prehistoric leather waterskin pouch with wooden stopper & cord!
        pen.line([(x + s * 10, y - 12), (x + s * 28, y + 32)], 8, ROPE_COL)
        pen.oval(x + s * 36, y + 78, 56, 68, (158, 108, 68), 10)
        pen.poly([(x + s * 22, y + 14), (x + s * 46, y + 14), (x + s * 42, y - 8), (x + s * 26, y - 8)], WOOD_DARK, 7)

    elif name == "berries":
        # Cluster of wild red-purple berries + green leaf!
        pen.oval(x + s * 18, y - 28, 22, 11, (86, 156, 62), 6)
        for bx_o, by_o in ((14, -8), (36, -6), (24, 12), (44, 14), (30, 28)):
            pen.oval(x + s * bx_o, y + by_o, 15, 15, (196, 48, 72), 6)

    elif name == "fruit":
        pen.oval(x + s * 22, y - 26, 44, 42, (224, 78, 48), 9)
        pen.line([(x + s * 22, y - 68), (x + s * 28, y - 92)], 9, WOOD_DARK)
        pen.oval(x + s * 44, y - 84, 22, 11, (96, 164, 62), 6)

    elif name == "bowl":
        pen.oval(x + s * 38, y - 10, 62, 46, (168, 106, 62), 9, 0, 180)
        pen.oval(x + s * 38, y - 10, 62, 16, (112, 168, 198), 8)

    elif name == "basket":
        pts = [(x + s * 75 - 66, y + 4), (x + s * 75 + 66, y + 4), (x + s * 75 + 50, y + 84), (x + s * 75 - 50, y + 84)]
        cx_b = x + s * 75
        pen.arc(cx_b, y + 4, 54, 62, 180, 360, 11, WOOD_COL)
        for bx in (-32, -8, 16, 36):
            pen.oval(cx_b + bx, y - 4, 17, 15, (198, 52, 68), 6)
        pen.poly(pts, (198, 152, 82), 9)
        for ly in (30, 56):
            pen.line([(cx_b - 56, y + ly), (cx_b + 56, y + ly)], 6, WOOD_DARK)

    elif name == "bone":
        pen.line(rp([(x - s * 32, y + 48), (x + s * 96, y - 115)]), 28, BONE_COL)
        for bx, by in ((-38, 38), (-24, 58), (90, -124), (106, -106)):
            pt = rp([(x + s * bx, y + by)])[0]
            pen.oval(pt[0], pt[1], 18, 18, BONE_COL, 6)

    elif name == "flint":
        pen.poly([(x - 32, y - 12), (x + 6, y - 44), (x + 42, y - 10), (x + 18, y + 24), (x - 24, y + 18)], (82, 84, 92), 8)

    elif name == "glowing_stone":
        pulse = 0.7 + 0.3 * math.sin(t * 7.0)
        pen.oval(x + s * 28, y - 34, 78, 96, (120, 225, 255), edge=0, alpha=int(115 * pulse))
        pen.poly([(x + s * 4, y - 82), (x + s * 56, y - 86), (x + s * 62, y + 16), (x + s * 8, y + 20)], (72, 92, 108), 9)
        pen.poly([(x + s * 13, y - 70), (x + s * 48, y - 73), (x + s * 52, y + 4), (x + s * 16, y + 7)], (155, 240, 255), 4)

    elif name == "horn":
        pts = [(x + s * (12 + k * 14), y + 10 - k * 15 - (k ** 2) * 1.6) for k in range(8)]
        pen.line(pts, 24, BONE_COL)

    elif name == "hoe":
        # Prehistoric farming stone-hoe lashed to curved wooden shaft!
        pen.line(rp([(x - s * 18, y + 85), (x + s * 46, y - 155)]), 20, WOOD_COL)
        hx_h, hy_h = rp([(x + s * 44, y - 142)])[0]
        pen.poly([(hx_h - s * 14, hy_h - 16), (hx_h + s * 86, hy_h + 26), (hx_h + s * 68, hy_h + 52), (hx_h - s * 14, hy_h + 12)], STONE_COL, 8)
        pen.line([(hx_h - s * 10, hy_h - 14), (hx_h + s * 16, hy_h + 16)], 9, ROPE_COL)

    elif name == "seed_pouch":
        pen.oval(x + s * 28, y + 36, 46, 52, (186, 142, 86), 9)
        pen.line([(x + s * 12, y - 10), (x + s * 44, y - 10)], 10, ROPE_COL)
        for ks in range(3):
            sq = (t * 2.2 + ks * 0.33) % 1.0
            pen.oval(x + s * (58 + ks * 18), y + 12 + sq * 95, 6, 5, (238, 198, 76), 3)

    elif name == "wheat":
        # Golden bundle of harvested prehistoric grain stalks!
        for ang_w in (-16, 0, 16):
            rad = math.radians(ang_w)
            tx_w, ty_w = x + s * (28 + 135 * math.sin(rad)), y - 135 * math.cos(rad)
            pen.line([(x, y + 48), (tx_w, ty_w)], 10, (218, 178, 62))
            pen.oval(tx_w, ty_w, 16, 36, (238, 196, 68), 6)

    elif name == "ladle":
        # Wooden soup ladle with steam!
        pen.line(rp([(x - s * 14, y + 68), (x + s * 42, y - 118)]), 16, WOOD_COL)
        lx_l, ly_l = rp([(x + s * 48, y - 128)])[0]
        pen.oval(lx_l, ly_l, 38, 24, WOOD_DARK, 8, 0, 180)

    else:  # faceted rock (matches Image 4 'rock'!)
        cx_r, cy_r = x + s * 44, y - 18
        pts = [(cx_r - 58, cy_r + 12), (cx_r - 36, cy_r - 48), (cx_r + 28, cy_r - 52),
               (cx_r + 64, cy_r - 6), (cx_r + 42, cy_r + 42), (cx_r - 34, cy_r + 42)]
        pen.poly(pts, STONE_COL, 10)
        pen.line([(cx_r - 36, cy_r - 48), (cx_r + 4, cy_r - 8), (cx_r + 64, cy_r - 6)], 6)
        pen.line([(cx_r + 4, cy_r - 8), (cx_r - 12, cy_r + 40)], 6)
