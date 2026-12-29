"""Simulated Cave Interior, Camp & Wilderness Interactive Props (toonlib/props.py — v3).
Includes log obstacle, stacked log_pile, tribal drum, pot_group, skull, laced teepee hut,
drying_hide, weapon_rack, campfire, cooking_pot, meat_rack, straw_bed, fur_bed, stone_table, etc.
"""
import math

import cv2
import numpy as np

from .stick import BONE_COL, INK, ROPE_COL, STONE_COL, STONE_LIGHT, WOOD_COL, WOOD_DARK, _Pen

PROPS = (
    "campfire", "meat_rack", "straw_bed", "fur_bed", "stone_table",
    "cooking_pot", "pot_group", "storage_basket", "food_pile", "weapon_rack", "drying_hide",
    "wall_torch", "cave_painting", "water_jar", "boulder", "rock_pile",
    "log", "log_pile", "drum", "skull",
    "bush", "fern", "tree_climbable", "hut", "hollow_log_shelter",
    # DIY Prehistoric Vehicles (รถประดิษฐ์เองยุคหิน!)
    "stone_cart", "stone_bike", "log_raft", "mammoth_chariot", "glider_wings",
    # Houses & Leaving the Cave (สร้างบ้าน / ที่อยู่อาศัย!)
    "house_frame", "wood_house", "stilt_house", "stone_house", "fence",
    # Farming & Cooking (ปลูกพืช / ทำอาหาร!)
    "crop_patch", "fruit_tree", "scarecrow", "stone_grill",
    # Prehistoric Playground Rides (เครื่องเล่นยุคหิน!)
    "vine_swing", "log_seesaw", "rock_slide",
)

VEHICLES = ("stone_cart", "stone_bike", "log_raft", "mammoth_chariot", "glider_wings")
TOYS = ("vine_swing", "log_seesaw", "rock_slide")
# Seated rider HIP/BUTT height fraction above vehicle ground anchor (ref=600)
VEHICLE_SEAT_H = {
    "stone_cart": 0.40,
    "stone_bike": 0.45,
    "log_raft": 0.14,
    "mammoth_chariot": 0.40,
    "glider_wings": 0.34,
}


def toy_seat_offset(kind, height_px, t=0.0, seat_slot=0):
    """Exact (dx_px, dy_px) from a playground prop's ground anchor to its moving seat so characters SIT ON the ride!"""
    k = height_px / 600.0
    if kind == "vine_swing":
        sw_ang = math.sin(t * 2.8) * 28.0
        rad = math.radians(sw_ang)
        dx = 340.0 * math.sin(rad) * k
        dy = (-520.0 + 340.0 * math.cos(rad) - 10.0) * k
        return dx, dy
    if kind == "log_seesaw":
        tilt = math.sin(t * 2.6) * 18.0
        rad = math.radians(tilt)
        side = -1.0 if seat_slot % 2 == 0 else 1.0
        dist = 245.0 * side
        dx = dist * math.cos(rad) * k
        dy = (-155.0 + dist * math.sin(rad) - 18.0) * k
        return dx, dy
    if kind == "rock_slide":
        q = (t * 0.52 + seat_slot * 0.37) % 1.0
        # Smooth slide down the stone ramp (-85, -365) -> (65, -185) -> exit (255, -62)
        if q < 0.5:
            u = q * 2.0
            dx = (-85.0 + (65.0 - (-85.0)) * u) * k
            dy = (-365.0 + (-185.0 - (-365.0)) * u) * k
        else:
            u = (q - 0.5) * 2.0
            dx = (65.0 + (255.0 - 65.0) * u) * k
            dy = (-185.0 + (-62.0 - (-185.0)) * u) * k
        return dx, dy
    return 0.0, 0.0

# (default_height_fraction, obstacle_half_width_norm, obstacle_half_depth_norm, passable)
PROP_META = {
    "campfire": (0.20, 0.085, 0.048, False),
    "meat_rack": (0.28, 0.095, 0.048, False),
    "cooking_pot": (0.20, 0.075, 0.045, False),
    "stone_grill": (0.20, 0.085, 0.045, False),
    "pot_group": (0.17, 0.080, 0.042, False),
    "stone_table": (0.20, 0.095, 0.048, False),
    "storage_basket": (0.18, 0.068, 0.040, False),
    "food_pile": (0.18, 0.085, 0.044, False),
    "weapon_rack": (0.34, 0.085, 0.044, False),
    "drying_hide": (0.34, 0.095, 0.045, False),
    "water_jar": (0.19, 0.068, 0.040, False),
    "boulder": (0.22, 0.095, 0.050, False),
    "rock_pile": (0.19, 0.090, 0.046, False),
    "log": (0.20, 0.115, 0.050, False),
    "log_pile": (0.16, 0.090, 0.045, False),
    "drum": (0.20, 0.065, 0.040, False),
    "bush": (0.20, 0.085, 0.044, False),
    "hut": (0.50, 0.155, 0.058, False),
    # Vehicles
    "stone_cart": (0.28, 0.125, 0.050, True),
    "stone_bike": (0.26, 0.110, 0.045, True),
    "log_raft": (0.16, 0.135, 0.048, True),
    "mammoth_chariot": (0.30, 0.130, 0.050, True),
    "glider_wings": (0.24, 0.0, 0.0, True),
    # Houses & Farming & Playground
    "house_frame": (0.52, 0.0, 0.0, True),
    "wood_house": (0.56, 0.0, 0.0, True),
    "stilt_house": (0.62, 0.0, 0.0, True),
    "stone_house": (0.54, 0.0, 0.0, True),
    "fence": (0.18, 0.0, 0.0, True),
    "crop_patch": (0.16, 0.0, 0.0, True),
    "fruit_tree": (0.62, 0.085, 0.048, False),
    "scarecrow": (0.34, 0.065, 0.040, False),
    "vine_swing": (0.52, 0.0, 0.0, True),
    "log_seesaw": (0.22, 0.0, 0.0, True),
    "rock_slide": (0.44, 0.0, 0.0, True),
    # Passable interactive / flat / wall items
    "skull": (0.10, 0.0, 0.0, True),
    "straw_bed": (0.11, 0.0, 0.0, True),
    "fur_bed": (0.12, 0.0, 0.0, True),
    "wall_torch": (0.22, 0.0, 0.0, True),
    "cave_painting": (0.28, 0.0, 0.0, True),
    "fern": (0.16, 0.0, 0.0, True),
    "tree_climbable": (0.76, 0.090, 0.048, False),
    "hollow_log_shelter": (0.42, 0.0, 0.0, True),
}
CUSTOM_SPRITES = {}


def draw(kind, height_px, t=0.0, flip=False, season="summer"):
    """Render premultiplied RGBA prop sprite anchored at ground contact y = 0."""
    if kind in CUSTOM_SPRITES:
        from . import learn
        return learn.load_custom_png(CUSTOM_SPRITES[kind], height_px, flip=flip)
    uw, uh, foot_y, ref = 1300, 1000, 880, 600.0
    k = max(0.03, height_px / ref)
    ss = 2
    pen = _Pen(max(8, int(uw * k * ss)), max(8, int(uh * k * ss)), k * ss)
    pen._tx = lambda x, y: (((-x if flip else x) + uw / 2.0) * pen.k, (y + foot_y) * pen.k)

    snow_tint = season == "winter"
    foliage = (
        (216, 118, 44) if season == "autumn" else
        (195, 218, 226) if season == "winter" else
        (108, 168, 72) if season == "spring" else
        (88, 146, 58)
    )
    foliage_hi = tuple(min(255, c + 24) for c in foliage)

    if kind == "log":
        # Fallen forest log obstacle with bark lines & spiral cut-end rings (like Image 1!)
        pen.poly([(-380, -190), (350, -190), (350, -16), (-380, -16)], (156, 104, 56), 14)
        pen.oval(350, -103, 44, 87, (206, 166, 108), 13)
        pen.oval(350, -103, 22, 44, (156, 104, 56), 8)
        pen.line([(-310, -132), (185, -132)], 10, WOOD_DARK)
        pen.line([(-220, -68), (270, -68)], 10, WOOD_DARK)
        pen.line([(-360, -100), (-85, -100)], 8, WOOD_DARK)

    elif kind == "hollow_log_shelter":
        # Giant mossy fallen hollow tree trunk with wide dark cozy opening for sleeping INSIDE!
        pen.poly([(-520, -370), (480, -370), (510, -12), (-520, -12)], (142, 92, 48), 14)
        for mx_l in (-390, -150, 120, 340):
            pen.oval(mx_l, -365, 105, 34, foliage, 9)
        pen.line([(-470, -255), (-300, -255)], 10, WOOD_DARK)
        pen.line([(-450, -145), (-310, -145)], 10, WOOD_DARK)
        pen.line([(330, -250), (460, -250)], 10, WOOD_DARK)
        # Huge dark hollow opening cut into the front-center of the trunk!
        pen.oval(0, -180, 310, 178, (198, 154, 96), 13)
        pen.oval(0, -174, 272, 152, (46, 30, 20), 11)
        # Cozy dry straw floor inside the hollow
        pen.poly([(-235, -48), (245, -48), (210, -14), (-200, -14)], (214, 178, 92), 8)

    elif kind == "log_pile":
        # Stacked pyramid of 6 cut firewood logs outside cave entrance
        rows = [(-130, -45), (-44, -45), (44, -45), (-86, -120), (0, -120), (-43, -192)]
        for ox, oy in rows:
            pen.oval(ox - 30, oy, 38, 38, WOOD_COL, 10)
            pen.oval(ox, oy, 38, 38, (204, 162, 104), 10)
            pen.oval(ox, oy, 16, 16, WOOD_COL, 6)

    elif kind == "drum":
        # Tribal animal-hide drum with zigzag lacing (like Image 3 panel 4!)
        pts = [(-135, -310), (135, -310), (105, -14), (-105, -14)]
        pen.poly(pts, (148, 98, 56), 11)
        # Zigzag rawhide cords down the drum body
        zig = [(-118, -280), (-75, -30), (-35, -280), (5, -30), (45, -280), (85, -30), (118, -280)]
        pen.line(zig, 9, (232, 222, 202))
        pen.oval(0, -310, 138, 38, (226, 208, 174), 11)

    elif kind == "pot_group":
        # Cluster of cave clay jars, gourd bottle & small drinking bowl
        pen.oval(-95, -125, 78, 110, (142, 112, 82), 11)
        pen.oval(-95, -225, 48, 18, (118, 90, 64), 10)
        pen.oval(25, -88, 66, 76, (176, 132, 78), 10)
        pen.oval(25, -162, 28, 22, (156, 114, 64), 9)
        pen.oval(135, -44, 48, 34, (132, 106, 96), 9, 0, 180)
        pen.oval(135, -44, 48, 12, (98, 158, 196), 8)

    elif kind == "skull":
        # Bleached prehistoric skull & half-buried rib bones on savanna sand
        pen.oval(-45, -75, 72, 62, (244, 238, 222), 10)
        pen.oval(-68, -72, 16, 18, INK, 0)
        pen.oval(-22, -72, 16, 18, INK, 0)
        for rx_b in (65, 115, 165):
            pen.arc(rx_b, -20, 32, 54, 195, 345, 12, (238, 230, 212))

    elif kind == "campfire":
        pen.line([(-145, -42), (145, -18)], 36, WOOD_DARK)
        pen.line([(-135, -16), (135, -46)], 36, WOOD_COL)
        f1 = math.sin(t * 13.5) * 24
        f2 = math.cos(t * 17.2) * 18
        pen.poly([
            (-125, -40), (-105, -180), (-55 + f2, -130), (-12 + f1, -355),
            (42 + f2, -195), (85 - f2, -255), (125, -40),
        ], (242, 122, 34), 10)
        pen.poly([(-65, -36), (-38, -145), (f1 * 0.6, -235), (42, -135), (65, -36)], (255, 216, 72), 0)
        for sx_r, sy_r, rx_r in ((-130, -24, 46), (-52, -12, 52), (46, -12, 50), (128, -24, 44)):
            pen.oval(sx_r, sy_r, rx_r, 28, (162, 150, 134), 9)
        for ks in range(4):
            sq = (t * 0.9 + ks * 0.25) % 1.0
            pen.oval(-45 + ks * 30 + math.sin(t * 6 + ks) * 22, -260 - sq * 220, 7, 7, (255, 205, 68), 0, alpha=int(240 * (1 - sq)))

    elif kind == "meat_rack":
        for side in (-1, 1):
            pen.line([(side * 220, -10), (side * 175, -310)], 24, WOOD_COL)
            pen.line([(side * 145, -10), (side * 185, -310)], 22, WOOD_DARK)
        pen.line([(-235, -280), (235, -280)], 20, WOOD_COL)
        for cx_c in (-85, -25, 35, 90):
            pen.oval(cx_c, -20, 38, 20, (218, 86, 36), 7)
        pen.oval(0, -278, 115, 72, (172, 78, 38), 10)
        pen.oval(-18, -296, 65, 26, (210, 112, 58), 0)
        for ks in range(3):
            sq = (t * 0.7 + ks * 0.33) % 1.0
            sx_s = -45 + ks * 45 + math.sin(t * 3 + ks) * 18
            pen.arc(sx_s, -380 - sq * 120, 20, 34, 80, 280, 8, (230, 226, 220), alpha=int(165 * (1 - sq)))

    elif kind in ("straw_bed", "fur_bed"):
        if kind == "straw_bed":
            # Woven reed sleeping mat with hide pillow roll (matches Image 3 panel 1 & 5!)
            pen.poly([(-310, -54), (310, -54), (330, -14), (-330, -14)], (204, 168, 82), 10)
            for bx in range(-250, 251, 65):
                pen.line([(bx, -52), (bx - 12, -15)], 7, (158, 122, 46))
            pen.oval(-235, -72, 72, 34, (186, 136, 68), 9)
        else:
            pen.poly([
                (-280, -35), (-230, -92), (-90, -102), (95, -96), (255, -78),
                (285, -28), (150, -14), (0, -24), (-165, -12),
            ], (178, 116, 58), 10)
            for sx_p, sy_p in ((-120, -62), (-25, -54), (80, -60), (165, -48)):
                pen.oval(sx_p, sy_p, 22, 13, (68, 42, 24), 0)

    elif kind == "stone_table":
        pen.poly([(-195, -12), (-165, -195), (-95, -195), (-75, -12)], STONE_COL, 10)
        pen.poly([(85, -12), (105, -195), (175, -195), (195, -12)], STONE_COL, 10)
        pen.poly([(-265, -185), (-240, -265), (245, -260), (268, -185)], STONE_LIGHT, 11)
        pen.oval(-85, -265, 52, 34, (168, 104, 58), 8, 0, 180)
        pen.oval(95, -278, 42, 24, (92, 94, 102), 8)

    elif kind == "cooking_pot":
        for sx_r in (-88, 0, 88):
            pen.oval(sx_r, -20, 48, 24, (132, 120, 108), 8)
        pen.oval(0, -165, 165, 145, (162, 94, 52), 11)
        pen.oval(0, -275, 145, 34, (138, 76, 40), 10)
        pen.oval(0, -272, 128, 24, (214, 162, 74), 6)
        for kb in range(3):
            bq = (t * 1.8 + kb * 0.34) % 1.0
            pen.oval(-65 + kb * 65, -274 - bq * 16, 12 + bq * 10, 8 + bq * 8, (248, 212, 118), 5)
        for ks in range(2):
            sq = (t * 0.8 + ks * 0.5) % 1.0
            pen.arc(-35 + ks * 70 + math.sin(t * 4 + ks) * 16, -355 - sq * 135, 22, 38, 85, 275, 8, (238, 238, 238), alpha=int(175 * (1 - sq)))

    elif kind == "storage_basket":
        pen.poly([(-135, -235), (135, -235), (105, -12), (-105, -12)], (192, 146, 76), 10)
        for ly in (-175, -115, -60):
            pen.line([(-120, ly), (120, ly)], 8, WOOD_DARK)
        for fx_i, col_f in ((-65, (218, 76, 48)), (0, (236, 168, 54)), (65, (198, 68, 56))):
            pen.oval(fx_i, -252, 46, 38, col_f, 8)

    elif kind == "food_pile":
        for ox, oy, col_f in ((-115, -46, (104, 166, 198)), (105, -46, (104, 166, 198)),
                              (0, -52, (116, 178, 210)), (-55, -108, (112, 172, 204)),
                              (58, -108, (108, 168, 200)), (0, -162, (124, 186, 218))):
            pen.oval(ox, oy, 95, 44, col_f, 9)
            pen.oval(ox - 48, oy - 8, 9, 9, INK, 0)

    elif kind == "weapon_rack":
        pen.line([(-175, -12), (-175, -295)], 24, WOOD_COL)
        pen.line([(175, -12), (175, -295)], 24, WOOD_COL)
        pen.line([(-195, -255), (195, -255)], 22, WOOD_DARK)
        pen.line([(-195, -115), (195, -115)], 20, WOOD_DARK)
        for sx_w in (-115, -38, 38, 115):
            pen.line([(sx_w, -14), (sx_w, -475)], 18, WOOD_COL)
            pen.poly([(sx_w - 18, -468), (sx_w, -545), (sx_w + 18, -468)], STONE_LIGHT, 8)

    elif kind == "drying_hide":
        sw = math.sin(t * 2.2) * 10
        pen.line([(-215, -12), (-215, -445)], 26, WOOD_COL)
        pen.line([(215, -12), (215, -445)], 26, WOOD_COL)
        pen.line([(-235, -425), (235, -425)], 24, WOOD_DARK)
        pen.line([(-225, -95), (225, -95)], 20, WOOD_DARK)
        # Tie ropes at 4 corners + stretched animal hide
        for cx_t, cy_t, hx_t, hy_t in ((-210, -420, -145, -375), (210, -420, 145, -375),
                                      (-210, -100, -145, -145), (210, -100, 145, -145)):
            pen.line([(cx_t, cy_t), (hx_t + sw * 0.5, hy_t)], 9, ROPE_COL)
        pen.poly([
            (-145 + sw * 0.4, -380), (-45 + sw * 0.4, -355), (45 + sw * 0.4, -355), (145 + sw * 0.4, -380),
            (115 + sw, -260), (155 + sw, -140), (35 + sw, -165), (-35 + sw, -165), (-155 + sw, -140), (-115 + sw, -260),
        ], (208, 156, 92), 10)
        for sx_p, sy_p in ((-55, -305), (45, -280), (-10, -225), (55, -195)):
            pen.oval(sx_p + sw * 0.6, sy_p, 18, 12, (88, 56, 32), 0)

    elif kind == "wall_torch":
        pen.line([(-38, -215), (38, -215)], 18, WOOD_DARK)
        pen.line([(0, -110), (0, -310)], 24, WOOD_COL)
        f = math.sin(t * 15) * 16
        pen.poly([(-46, -310), (-30, -395), (f, -495), (32, -395), (48, -310)], (244, 134, 38), 9)
        pen.poly([(-20, -310), (f * 0.5, -410), (22, -310)], (255, 222, 82), 0)

    elif kind == "cave_painting":
        al = int(195 + 30 * math.sin(t * 3.1))
        ochre = (146, 84, 48)
        pen.arc(-55, -265, 130, 95, 180, 360, 14, ochre, alpha=al)
        for lx in (-140, -85, 5, 55):
            pen.line([(lx, -255), (lx, -165)], 13, ochre, alpha=al)
        pen.arc(110, -240, 58, 48, 30, 175, 12, ochre, alpha=al)
        pen.oval(235, -285, 20, 20, ochre, 0, alpha=al)
        pen.line([(235, -265), (235, -190)], 11, ochre, alpha=al)
        pen.line([(235, -190), (212, -145)], 10, ochre, alpha=al)
        pen.line([(235, -190), (260, -145)], 10, ochre, alpha=al)
        pen.line([(160, -250), (275, -230)], 9, ochre, alpha=al)

    elif kind == "water_jar":
        pen.oval(0, -88, 175, 78, STONE_COL, 11, 0, 180)
        pen.oval(0, -88, 175, 36, (104, 168, 204), 9)
        rq = (t * 0.9) % 1.0
        if rq < 0.22:
            dy = -340 + (rq / 0.22) * 250
            pen.oval(0, dy, 9, 15, (186, 232, 252), 4)
        else:
            rp = (rq - 0.22) / 0.78
            pen.oval(0, -88, 25 + rp * 125, 6 + rp * 22, (205, 242, 255), 5, alpha=int(220 * (1 - rp)))

    elif kind in ("boulder", "rock_pile"):
        if kind == "boulder":
            # Angular faceted cartoon boulder with lighter top plane (matches Image 2 & 3!)
            pts = [(-225, -14), (-240, -135), (-145, -275), (45, -295), (205, -205), (235, -14)]
            pen.poly(pts, (154, 150, 142), 11)
            pen.line([(-145, -275), (-25, -165), (205, -205)], 7, (112, 108, 102))
            if snow_tint:
                pen.poly([(-150, -272), (45, -296), (185, -215), (45, -190), (-95, -215)], (246, 250, 255), 8)
        else:
            for ox, oy, rx_r, ry_r in ((-125, -62, 115, 62), (115, -58, 108, 58), (0, -125, 118, 74)):
                pen.oval(ox, oy, rx_r, ry_r, (148, 142, 132), 10)

    elif kind in ("bush", "fern"):
        sw = math.sin(t * 2.4) * 10
        if kind == "bush":
            # Multi-lobe outlined cartoon bush (matches Image 1!)
            for ox, oy, rx_b, ry_b in ((-145, -78, 95, 76), (145, -76, 92, 74), (0, -132, 135, 118), (-65, -58, 95, 58), (75, -58, 95, 58)):
                pen.oval(ox + sw * 0.4, oy, rx_b, ry_b, foliage, 11)
            pen.arc(-15 + sw * 0.4, -138, 65, 52, 200, 320, 8, foliage_hi)
        else:
            for ang in (-52, -26, 0, 26, 52):
                rad = math.radians(ang + sw * 0.35)
                tip = (245 * math.sin(rad), -255 * math.cos(rad))
                pen.oval(tip[0] * 0.55, tip[1] * 0.55, 34, 125, foliage, 8)
                pen.line([(0, -10), tip], 10, INK)

    elif kind == "tree_climbable":
        sw = math.sin(t * 1.8) * 10
        pen.poly([(-85, -10), (-58, -560), (58, -560), (92, -10)], WOOD_COL, 12)
        pen.line([(-18, -110), (-14, -460)], 9, WOOD_DARK)
        pen.line([(24, -180), (20, -510)], 9, WOOD_DARK)
        pen.line([(-52, -490), (-175, -595)], 28, WOOD_COL)
        pen.line([(52, -500), (185, -605)], 28, WOOD_COL)
        for ox, oy, rx_c, ry_c in ((-175, -615, 165, 125), (185, -620, 165, 125), (-95, -720, 155, 125), (105, -720, 155, 125), (0, -765, 185, 145)):
            pen.oval(ox + sw, oy, rx_c, ry_c, foliage, 12)

    elif kind == "hut":
        # Laced prehistoric hide teepee with crossed roof poles & stitch seam (matches Image 3 panel 4!)
        pen.line([(-42, -515), (48, -615)], 20, WOOD_COL)
        pen.line([(42, -515), (-48, -615)], 20, WOOD_COL)
        pen.line([(0, -515), (0, -625)], 18, WOOD_DARK)
        pen.poly([(-295, -12), (0, -540), (295, -12)], (146, 104, 64), 12)
        pen.line([(-162, -255), (162, -255)], 8, (226, 214, 192))
        for sx_l in range(-140, 141, 35):
            pen.line([(sx_l, -272), (sx_l + 10, -238)], 7, (226, 214, 192))
        pen.poly([(-72, -12), (0, -215), (72, -12)], (34, 24, 18), 10)

    # ==================== DIY PREHISTORIC VEHICLES (รถประดิษฐ์เอง!) ====================
    elif kind in ("stone_cart", "mammoth_chariot"):
        # Flintstones-style handmade wooden cart with spinning chiseled stone wheels!
        spin = t * 5.0
        # Wooden chassis & seat backrest
        pen.poly([(-255, -245), (265, -245), (235, -110), (-235, -110)], WOOD_COL, 11)
        pen.poly([(-245, -365), (-185, -365), (-165, -245), (-235, -245)], WOOD_DARK, 10)
        # Canopy poles on chariot / steering handle on cart
        if kind == "mammoth_chariot":
            pen.line([(235, -175), (385, -245)], 20, WOOD_COL)
        else:
            pen.line([(165, -245), (195, -395)], 18, WOOD_DARK)
            pen.line([(145, -395), (245, -395)], 20, WOOD_COL)
        # Spinning round chiseled stone wheels!
        for wx in (-155, 165):
            pen.oval(wx, -108, 98, 98, STONE_COL, 11)
            pen.oval(wx, -108, 30, 30, WOOD_DARK, 8)
            for k_sp in range(3):
                ang = spin + k_sp * (math.pi / 3.0)
                pen.line([(wx - 76 * math.cos(ang), -108 - 76 * math.sin(ang)),
                          (wx + 76 * math.cos(ang), -108 + 76 * math.sin(ang))], 8, (104, 100, 94))

    elif kind == "stone_bike":
        # Handmade 2-wheel prehistoric stone-wheel bicycle!
        spin = t * 6.5
        for wx in (-195, 195):
            pen.oval(wx, -108, 96, 96, STONE_COL, 11)
            pen.oval(wx, -108, 26, 26, WOOD_DARK, 8)
            for k_sp in range(2):
                ang = spin + k_sp * (math.pi * 0.5)
                pen.line([(wx - 72 * math.cos(ang), -108 - 72 * math.sin(ang)),
                          (wx + 72 * math.cos(ang), -108 + 72 * math.sin(ang))], 8, (104, 100, 94))
        # Wooden bicycle frame, seat & handlebars
        pen.line([(-195, -108), (-35, -255), (145, -245), (195, -108)], 22, WOOD_COL)
        pen.line([(-195, -108), (15, -128), (145, -245)], 18, WOOD_DARK)
        pen.line([(145, -245), (125, -345)], 20, WOOD_COL)
        pen.line([(92, -345), (165, -355)], 18, WOOD_DARK)
        pen.oval(-48, -268, 48, 20, (168, 104, 52), 8)  # leather saddle

    elif kind == "log_raft":
        # Handmade lashed-log river/flood raft bobbing on water!
        bob = math.sin(t * 3.5) * 14
        for rx_l in range(-280, 281, 80):
            pen.oval(rx_l, -55 + bob, 48, 44, WOOD_COL, 9)
            pen.oval(rx_l, -55 + bob, 20, 18, (198, 158, 102), 5)
        pen.line([(-310, -82 + bob), (310, -82 + bob)], 14, ROPE_COL)
        # Bamboo mast + hide sail!
        pen.line([(0, -85 + bob), (0, -445 + bob)], 18, WOOD_DARK)
        pen.poly([(8, -425 + bob), (215 + math.sin(t * 3) * 14, -305 + bob), (8, -165 + bob)], (224, 174, 96), 10)

    elif kind == "glider_wings":
        # Handmade giant leaf/hide prehistoric hang-glider!
        sw = math.sin(t * 4.0) * 18
        pen.poly([(-345, -210 + sw), (0, -345), (345, -210 - sw), (185, -155 - sw * 0.5), (0, -235), (-185, -155 + sw * 0.5)], (198, 146, 76), 11)
        pen.line([(-345, -210 + sw), (0, -345), (345, -210 - sw)], 16, WOOD_COL)
        pen.line([(-120, -255), (120, -255)], 14, WOOD_DARK)

    # ==================== HOUSES & LIVING OUTSIDE THE CAVE ====================
    elif kind == "house_frame":
        # Half-built wooden house frame with scaffolding & stacked lumber!
        for px_h in (-240, 0, 240):
            pen.line([(px_h, -10), (px_h, -420)], 26, WOOD_COL)
        pen.line([(-260, -410), (260, -410)], 24, WOOD_DARK)
        pen.line([(-275, -405), (0, -585), (275, -405)], 24, WOOD_COL)
        pen.line([(-240, -210), (240, -210)], 16, ROPE_COL)

    elif kind in ("wood_house", "stilt_house", "stone_house"):
        lift = 165 if kind == "stilt_house" else 0
        if lift:
            for sx_s in (-225, -75, 75, 225):
                pen.line([(sx_s, -10), (sx_s, -lift - 20)], 26, WOOD_DARK)
            # Wooden ladder up to stilt house!
            pen.line([(135, -10), (165, -lift - 10)], 14, WOOD_COL)
            pen.line([(205, -10), (235, -lift - 10)], 14, WOOD_COL)
            for ry_l in range(-35, -lift, -42):
                pen.line([(142, ry_l), (212, ry_l)], 11, WOOD_COL)
        wall_col = STONE_COL if kind == "stone_house" else (168, 114, 62)
        pen.poly([(-255, -12 - lift), (255, -12 - lift), (255, -335 - lift), (-255, -335 - lift)], wall_col, 12)
        # Door & cute round window
        pen.poly([(-65, -12 - lift), (-65, -215 - lift), (65, -215 - lift), (65, -12 - lift)], (62, 38, 22), 10)
        pen.oval(165, -185 - lift, 42, 42, (248, 212, 112), 9)
        pen.line([(165, -225 - lift), (165, -145 - lift)], 7)
        pen.line([(125, -185 - lift), (205, -185 - lift)], 7)
        # Chunky thatched straw roof (or stone roof)
        roof_col = STONE_LIGHT if kind == "stone_house" else (216, 172, 74)
        pen.poly([(-325, -325 - lift), (0, -565 - lift), (325, -325 - lift)], roof_col, 12)

    elif kind == "fence":
        pen.line([(-310, -145), (310, -145)], 18, WOOD_DARK)
        pen.line([(-310, -65), (310, -65)], 18, WOOD_DARK)
        for fx_p in range(-280, 281, 70):
            pen.poly([(fx_p - 18, -10), (fx_p - 18, -215), (fx_p, -245), (fx_p + 18, -215), (fx_p + 18, -10)], WOOD_COL, 8)

    # ==================== FARMING & COOKING ====================
    elif kind == "crop_patch":
        # Raised tilled soil bed with sprouting prehistoric crops swaying in breeze!
        sw = math.sin(t * 2.6) * 14
        pen.oval(0, -32, 335, 42, (112, 74, 42), 10)
        for cx_p in range(-240, 241, 80):
            pen.line([(cx_p, -36), (cx_p + sw, -185)], 12, (86, 158, 56))
            pen.oval(cx_p - 26 + sw * 0.6, -115, 28, 13, (108, 178, 68), 6)
            pen.oval(cx_p + 26 + sw * 0.6, -135, 28, 13, (108, 178, 68), 6)
            pen.oval(cx_p + sw, -202, 22, 36, (238, 196, 68), 7)

    elif kind == "fruit_tree":
        sw = math.sin(t * 1.9) * 10
        pen.poly([(-72, -10), (-52, -420), (52, -420), (78, -10)], WOOD_COL, 11)
        for ox, oy, rx_c, ry_c in ((-145, -455, 145, 115), (145, -460, 145, 115), (0, -545, 195, 135)):
            pen.oval(ox + sw, oy, rx_c, ry_c, foliage, 11)
        for fx_f, fy_f in ((-115, -455), (-15, -525), (95, -475), (155, -425), (-55, -395)):
            pen.oval(fx_f + sw, fy_f, 24, 24, (232, 76, 48), 7)

    elif kind == "scarecrow":
        sw = math.sin(t * 2.2) * 8
        pen.line([(0, -10), (0, -445)], 22, WOOD_COL)
        pen.line([(-175, -305), (175, -305)], 18, WOOD_COL)
        pen.poly([(-85, -315), (85, -315), (105 + sw, -135), (-105 + sw, -135)], (196, 142, 68), 9)
        pen.oval(0, -415, 68, 68, (224, 188, 102), 9)
        pen.line([(-28, -425), (-8, -405)], 8)
        pen.line([(-8, -425), (-28, -405)], 8)
        pen.line([(12, -425), (32, -405)], 8)
        pen.line([(32, -425), (12, -405)], 8)

    elif kind == "stone_grill":
        # Flat hot stone slab over campfire embers grilling fish & meat with rising smoke!
        for sx_g in (-165, 165):
            pen.poly([(sx_g - 45, -10), (sx_g - 35, -155), (sx_g + 35, -155), (sx_g + 45, -10)], STONE_COL, 9)
        for cx_c in (-65, 0, 65):
            pen.oval(cx_c, -26, 42, 22, (238, 96, 36), 6)
        pen.poly([(-235, -145), (235, -145), (225, -195), (-225, -195)], STONE_LIGHT, 10)
        pen.oval(-75, -215, 78, 34, (112, 174, 206), 8)  # grilling fish
        pen.oval(85, -218, 68, 38, (176, 82, 42), 8)    # grilling steak
        for ks in range(3):
            sq = (t * 0.9 + ks * 0.33) % 1.0
            pen.arc(-80 + ks * 80 + math.sin(t * 4 + ks) * 14, -275 - sq * 125, 18, 30, 85, 275, 7, (236, 236, 236), alpha=int(180 * (1 - sq)))

    # ==================== PREHISTORIC PLAYGROUND TOYS (เครื่องเล่นยุคหิน!) ====================
    elif kind == "vine_swing":
        # Wooden A-frame with swinging vine ropes & wooden seat!
        sw_ang = math.sin(t * 2.8) * 28.0
        pen.line([(-215, -10), (-165, -540)], 24, WOOD_COL)
        pen.line([(215, -10), (165, -540)], 24, WOOD_COL)
        pen.line([(-210, -525), (210, -525)], 26, WOOD_DARK)
        rad = math.radians(sw_ang)
        dx_s, dy_s = 340 * math.sin(rad), 340 * math.cos(rad)
        pen.line([(-55, -520), (-55 + dx_s, -520 + dy_s)], 10, (78, 138, 54))
        pen.line([(55, -520), (55 + dx_s, -520 + dy_s)], 10, (78, 138, 54))
        pen.poly([(-85 + dx_s, -520 + dy_s - 14), (85 + dx_s, -520 + dy_s - 14),
                  (85 + dx_s, -520 + dy_s + 18), (-85 + dx_s, -520 + dy_s + 18)], WOOD_COL, 9)

    elif kind == "log_seesaw":
        # Prehistoric balancing log seesaw rocking up and down over a pivot boulder!
        tilt = math.sin(t * 2.6) * 18.0
        pen.poly([(-95, -10), (0, -155), (95, -10)], STONE_COL, 10)
        rad = math.radians(tilt)
        c, s_t = math.cos(rad), math.sin(rad)
        pts_s = [(-330, -24), (330, -24), (330, 24), (-330, 24)]
        rot_s = [(x_s * c - y_s * s_t, -155 + x_s * s_t + y_s * c) for x_s, y_s in pts_s]
        pen.poly(rot_s, WOOD_COL, 11)

    elif kind == "rock_slide":
        # Smooth curved prehistoric rock slide with wooden ladder!
        pen.poly([(-255, -10), (-255, -415), (-115, -415), (65, -185), (295, -55), (295, -10)], STONE_COL, 11)
        pen.line([(-125, -415), (65, -185), (295, -55)], 18, STONE_LIGHT)
        for ry_s in range(-55, -390, -68):
            pen.line([(-295, ry_s), (-255, ry_s)], 12, WOOD_COL)
        pen.line([(-295, -10), (-295, -425)], 14, WOOD_DARK)

    a = cv2.resize(pen.a, (max(4, pen.a.shape[1] // ss), max(4, pen.a.shape[0] // ss)), interpolation=cv2.INTER_AREA)
    return a, (a.shape[1] / 2.0, foot_y * k)
