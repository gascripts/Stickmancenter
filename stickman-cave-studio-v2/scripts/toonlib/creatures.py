"""Animated Prehistoric & Wild Animals Engine (toonlib/creatures.py).
Draws 20 prehistoric megafauna, dinosaurs and wild forest/river/cave animals in matching 2D cave-cartoon style
with articulated walking/running legs, flapping wings, wagging tails/trunks, blinking eyes and roaring/grazing poses.
"""
import math

import cv2
import numpy as np

from .stick import BONE_COL, INK, _Pen

ANIMALS = (
    "mammoth", "sabertooth", "woolly_rhino", "trex", "raptor", "bronto", "pterosaur", "giant_sloth",
    "boar", "deer", "wolf", "bear", "monkey", "rabbit", "bird", "bat", "fish_school", "crocodile", "snake", "frog",
    # Prehistoric Pets (สัตว์เลี้ยงยุคหิน!)
    "cave_dog", "baby_dino", "pet_boar", "pet_mammoth", "pet_bird",
)

ANIMAL_ACTIONS = ("idle", "walk", "run", "eat", "graze", "sleep", "roar", "attack", "flee", "fly", "swim", "play")

# Fraction of animal height_px where a seated rider's HIP/BUTT rests directly on the animal's back!
MOUNT_SEAT_H = {
    "mammoth": 0.65, "bronto": 0.54, "woolly_rhino": 0.48, "trex": 0.50,
    "deer": 0.44, "boar": 0.32, "wolf": 0.34, "sabertooth": 0.36,
    "bear": 0.48, "cave_dog": 0.30, "pet_mammoth": 0.38,
}

DEFAULT_HEIGHT = {
    "mammoth": 0.70,
    "bronto": 0.74,
    "trex": 0.70,
    "bear": 0.60,
    "woolly_rhino": 0.56,
    "giant_sloth": 0.56,
    "sabertooth": 0.52,
    "deer": 0.46,
    "raptor": 0.44,
    "wolf": 0.36,
    "boar": 0.34,
    "crocodile": 0.32,
    "pterosaur": 0.30,
    "monkey": 0.28,
    "rabbit": 0.18,
    "fish_school": 0.16,
    "snake": 0.16,
    "bird": 0.13,
    "bat": 0.13,
    "frog": 0.13,
    "cave_dog": 0.24,
    "baby_dino": 0.22,
    "pet_boar": 0.20,
    "pet_mammoth": 0.32,
    "pet_bird": 0.13,
}

# Normalized width relative to height for obstacle avoidance
WIDTH_RATIO = {
    "mammoth": 1.72, "bronto": 1.65, "trex": 1.35, "woolly_rhino": 1.55,
    "giant_sloth": 0.95, "bear": 1.15, "deer": 1.05, "raptor": 1.10,
    "sabertooth": 1.25, "wolf": 1.15, "boar": 1.20, "crocodile": 1.95,
    "monkey": 0.85, "rabbit": 0.80, "snake": 1.30, "frog": 0.90,
    "cave_dog": 1.05, "baby_dino": 0.95, "pet_boar": 1.05, "pet_mammoth": 1.30,
    "pterosaur": 0.0, "bird": 0.0, "bat": 0.0, "pet_bird": 0.0, "fish_school": 0.0,
}

FLYING = ("pterosaur", "bird", "bat", "pet_bird")
CUSTOM_SPRITES = {}


def describe_animal(kind):
    desc = {
        "mammoth": "woolly mammoth with shaggy brown fur, domed head, long curved white tusks and expressive trunk",
        "sabertooth": "prehistoric saber-toothed tiger with tawny spotted fur and two long curved white upper canines",
        "woolly_rhino": "prehistoric woolly rhinoceros with thick shaggy brown coat and giant front horn",
        "trex": "cartoon prehistoric T-Rex dinosaur in olive-ochre tones with big jaws and tiny arms",
        "raptor": "swift feathered prehistoric raptor dinosaur with striped tail",
        "bronto": "friendly giant long-necked sauropod dinosaur in earthy green-brown",
        "pterosaur": "flying prehistoric pterosaur with head crest and leathery wings",
        "giant_sloth": "prehistoric giant ground sloth with thick claws and shaggy fur",
        "boar": "wild prehistoric tusker boar with bristly dark-brown back and curved tusks",
        "deer": "prehistoric giant-antlered Megaloceros deer with branching antlers",
        "wolf": "wild cave wolf with pointed ears and bushy tail",
        "bear": "massive prehistoric cave bear with round ears and heavy claws",
        "monkey": "playful wild forest monkey with curled tail",
        "rabbit": "wild prehistoric hare with long ears",
        "bird": "flapping prehistoric forest bird",
        "bat": "fluttering dark cave bat",
        "fish_school": "swimming river fish",
        "crocodile": "armored prehistoric river crocodile with long toothed snout",
        "snake": "coiled patterned wild snake",
        "frog": "spotted river frog",
    }
    return desc.get(kind, f"prehistoric {kind}")


def _eye(pen, x, y, r, s, blink, angry=False):
    if blink:
        pen.line([(x - r, y), (x + r, y)], 10)
    else:
        pen.oval(x, y, r, r, (255, 255, 255), 7)
        pen.oval(x + s * r * 0.25, y, r * 0.42, r * 0.42, INK, 0)
    if angry:
        pen.line([(x - s * r * 1.2, y - r * 1.3), (x + s * r * 1.1, y - r * 0.6)], 11)


def _quad_legs(pen, xs, hip_y, leg_h, leg_w, col, s, phase, moving, run=False, sleep=False):
    if sleep:
        for lx in xs[:2]:
            pen.oval(lx + s * 35, -leg_w * 0.45, leg_h * 0.55, leg_w * 0.48, col, 9)
        return
    for idx, lx in enumerate(xs):
        ang = (32 if run else 20) * math.sin(phase + idx * math.pi * 0.55) if moving else 0.0
        fx = lx + s * leg_h * math.sin(math.radians(ang))
        fy = -10.0 - max(0.0, math.cos(phase + idx * math.pi * 0.55)) * (22 if moving else 0)
        pen.line([(lx, hip_y), (fx, fy)], leg_w, col)
        pen.line([(lx, hip_y), (fx, fy)], max(6, int(leg_w * 0.22)), INK)
        pen.oval(fx + s * 8, fy, leg_w * 0.55, leg_w * 0.28, col, 8)


def draw(kind, height_px, action="idle", t=0.0, phase=0.0, moving=False, face=1):
    """Render premultiplied RGBA animal sprite anchored at ground y=0 (or body center for flyers)."""
    if kind in CUSTOM_SPRITES:
        from . import learn
        bob = (abs(math.sin(phase)) * height_px * 0.05 if moving else math.sin(t * 2.5) * height_px * 0.012)
        return learn.load_custom_png(CUSTOM_SPRITES[kind], height_px, flip=(face < 0), bob_y=bob)
    uw, uh, foot_y, body_ref = 1600, 1200, 1060, 820.0
    k = max(0.03, height_px / body_ref)
    ss = 2
    pen = _Pen(max(8, int(uw * k * ss)), max(8, int(uh * k * ss)), k * ss)
    # Override UW/FOOT_Y transform center for wider creature canvas
    pen._tx = lambda x, y: ((x + uw / 2.0) * pen.k, (y + foot_y) * pen.k)

    s = 1 if face >= 0 else -1
    run = action in ("run", "flee", "attack") and moving
    # Zero walk-in-place for animals too: legs ONLY stride when actually moving!
    walk = bool(moving)
    sleep = action == "sleep"
    roar = action in ("roar", "attack")
    graze = action in ("eat", "graze")
    cyc = phase if walk else t * 2.4
    br = math.sin(t * 2.2) * 8.0
    blink = sleep or ((t * 0.9 + sum(map(ord, kind)) * 0.13) % 3.6 < 0.13 and not roar)

    if kind == "mammoth":
        fur = (132, 82, 46)
        fur_d = (98, 58, 32)
        by = -190 if sleep else -360 + br
        _quad_legs(pen, [-s * 210, -s * 95], by + 110, 250, 74, fur_d, s, cyc + math.pi, walk, run, sleep)
        # Tail
        pen.line([(-s * 330, by - 40), (-s * 385, by + 65 + math.sin(t * 4) * 15)], 20, fur_d)
        # Massive shaggy body + humped back
        pen.poly([
            (-s * 330, by + 110), (-s * 310, by - 140), (-s * 110, by - 235), (s * 95, by - 210),
            (s * 220, by + 115), (s * 130, by + 135), (s * 40, by + 105), (-s * 60, by + 140),
            (-s * 170, by + 108), (-s * 265, by + 136),
        ], fur, 11)
        _quad_legs(pen, [-s * 165, s * 115], by + 110, 250, 78, fur, s, cyc, walk, run, sleep)
        # Domed woolly head + shaggy crown
        hx, hy = s * 225, by - 115 + (65 if graze else (-25 if roar else 0))
        pen.oval(hx - s * 55, hy + 20, 75, 95, fur_d, 9)  # ear
        pen.oval(hx, hy, 135, 150, fur, 11)
        pen.poly([(hx - 95, hy - 95), (hx - 40, hy - 190), (hx + 20, hy - 165), (hx + 75, hy - 185), (hx + 105, hy - 95)], fur_d, 9)
        # Trunk (curls up when roaring, reaches ground when grazing, sways gently otherwise)
        tr_lift = -155 if roar else (95 if graze else math.sin(t * 2.5) * 32)
        trunk = [
            (hx + s * 98, hy + 25),
            (hx + s * 185, hy + 110 + tr_lift * 0.4),
            (hx + s * (245 if roar else 210), hy + 235 + tr_lift),
            (hx + s * (195 if roar else 165), hy + 265 + tr_lift),
        ]
        pen.line(trunk, 52, INK)
        pen.line(trunk, 36, fur)
        # Giant curved white tusks
        tusk = [
            (hx + s * 82, hy + 68), (hx + s * 215, hy + 135),
            (hx + s * 335, hy + 85), (hx + s * 375, hy - 15),
        ]
        pen.line(tusk, 34, INK)
        pen.line(tusk, 22, BONE_COL)
        _eye(pen, hx + s * 48, hy - 22, 22, s, blink, angry=roar)

    elif kind == "sabertooth":
        coat = (216, 152, 68)
        coat_d = (176, 116, 44)
        by = -110 if sleep else -210 + br * 0.7
        _quad_legs(pen, [-s * 175, s * 95], by + 65, 165, 42, coat_d, s, cyc + math.pi, walk, run, sleep)
        # Tail
        tw = math.sin(t * 5.0) * 24
        pen.line([(-s * 235, by - 20), (-s * 315, by - 55 + tw)], 24, coat)
        # Muscular body with spots/stripes
        pen.oval(-s * 35, by, 215, 96, coat, 10)
        for sx_p, sy_p in ((-110, -25), (-40, -35), (30, -20), (-75, 18), (10, 22)):
            pen.oval(-s * 35 + s * sx_p, by + sy_p, 18, 11, (92, 54, 24), 0)
        _quad_legs(pen, [-s * 135, s * 135], by + 65, 165, 44, coat, s, cyc, walk, run, sleep)
        # Head + ears + twin long saber fangs!
        hx, hy = s * 195, by - 65 + (45 if graze else 0)
        for ex_o in (-38, 22):
            pen.poly([(hx + s * ex_o - 22, hy - 68), (hx + s * ex_o, hy - 118), (hx + s * ex_o + 22, hy - 68)], coat, 8)
        pen.oval(hx, hy, 96, 84, coat, 10)
        if roar:
            pen.oval(hx + s * 52, hy + 36, 42, 44, (132, 32, 32), 8)
        # Twin long curved saber canines!
        for fx_o, flen in ((42, 112), (68, 104)):
            fang = [(hx + s * (fx_o - 14), hy + 28), (hx + s * (fx_o + 14), hy + 28), (hx + s * (fx_o + 4), hy + 28 + flen)]
            pen.poly(fang, BONE_COL, 7)
        _eye(pen, hx + s * 32, hy - 18, 20, s, blink, angry=True if roar else False)

    elif kind == "woolly_rhino":
        coat = (124, 92, 68)
        by = -140 if sleep else -270 + br
        _quad_legs(pen, [-s * 185, s * 90], by + 85, 190, 62, (92, 68, 48), s, cyc + math.pi, walk, run, sleep)
        pen.oval(-s * 30, by, 255, 138, coat, 11)
        _quad_legs(pen, [-s * 140, s * 135], by + 85, 190, 64, coat, s, cyc, walk, run, sleep)
        hx, hy = s * 235, by + 10 + (35 if graze else (-25 if roar else 0))
        pen.oval(hx, hy, 118, 92, coat, 10)
        # Big front horn + second smaller horn
        pen.poly([(hx + s * 68, hy - 22), (hx + s * 195, hy - 165), (hx + s * 112, hy + 18)], BONE_COL, 9)
        pen.poly([(hx + s * 15, hy - 55), (hx + s * 62, hy - 125), (hx + s * 52, hy - 38)], BONE_COL, 8)
        _eye(pen, hx + s * 24, hy - 12, 18, s, blink, angry=roar)

    elif kind in ("trex", "raptor"):
        big = (kind == "trex")
        skin = (118, 136, 72) if big else (168, 118, 58)
        belly = (196, 188, 128)
        by = -165 if sleep else (-285 if big else -235) + br
        # Thick balancing tail
        tw = math.sin(t * 4.0) * 22
        pen.poly([(-s * 95, by - 10), (-s * 430, by - 45 + tw), (-s * 95, by + 85)], skin, 10)
        # Far leg
        _quad_legs(pen, [-s * 35], by + 85, (215 if big else 175), (72 if big else 48), (88, 102, 52), s, cyc + math.pi, walk, run, sleep)
        # Upright angled dino torso
        pen.oval(0, by, (180 if big else 135), (135 if big else 102), skin, 10)
        pen.oval(s * 35, by + 22, (112 if big else 85), (92 if big else 68), belly, 0)
        # Near leg
        _quad_legs(pen, [s * 20], by + 85, (215 if big else 175), (76 if big else 50), skin, s, cyc, walk, run, sleep)
        # Tiny comic arms!
        pen.line([(s * 95, by - 35), (s * 155, by + 5), (s * 145, by + 32)], 22, skin)
        # Big boxy jaw head
        hx, hy = s * (165 if big else 145), by - (175 if big else 135)
        jaw_open = 46 if roar else (18 * abs(math.sin(t * 5)) if graze else 6)
        pen.poly([(hx - s * 75, hy - 75), (hx + s * 165, hy - 62), (hx + s * 158, hy + 18), (hx - s * 65, hy + 22)], skin, 10)
        pen.poly([(hx - s * 55, hy + 18), (hx + s * 142, hy + 22 + jaw_open), (hx + s * 135, hy + 52 + jaw_open), (hx - s * 55, hy + 48)], skin, 10)
        # Sharp white teeth
        for tx_i in range(4):
            tx_p = hx + s * (25 + tx_i * 30)
            pen.poly([(tx_p - 8, hy + 18), (tx_p + 8, hy + 18), (tx_p, hy + 38)], BONE_COL, 4)
        _eye(pen, hx + s * 18, hy - 32, 22, s, blink, angry=True)

    elif kind == "bronto":
        skin = (122, 148, 96)
        by = -180 if sleep else -320 + br
        pen.poly([(-s * 190, by + 10), (-s * 490, by + 55 + math.sin(t * 3) * 18), (-s * 190, by + 88)], skin, 10)
        _quad_legs(pen, [-s * 150, s * 85], by + 95, 235, 68, (94, 116, 72), s, cyc + math.pi, walk, run, sleep)
        pen.oval(-s * 20, by, 230, 140, skin, 11)
        _quad_legs(pen, [-s * 105, s * 125], by + 95, 235, 72, skin, s, cyc, walk, run, sleep)
        # Long graceful neck & friendly head
        dip = 190 if graze else math.sin(t * 2.0) * 18
        nx_end, ny_end = s * 295, by - 355 + dip
        pen.line([(s * 145, by - 65), (s * 235, by - 215 + dip * 0.5), (nx_end, ny_end)], 68, INK)
        pen.line([(s * 145, by - 65), (s * 235, by - 215 + dip * 0.5), (nx_end, ny_end)], 50, skin)
        pen.oval(nx_end + s * 36, ny_end - 10, 68, 52, skin, 10)
        _eye(pen, nx_end + s * 46, ny_end - 18, 16, s, blink)

    elif kind in ("pterosaur", "bird", "bat"):
        # Flying creatures! Drawn around y = -420 so placing at sky y works naturally, or anchored near center
        col = (168, 108, 68) if kind == "pterosaur" else ((72, 62, 78) if kind == "bat" else (208, 142, 56))
        flap = math.sin(t * (7.5 if kind == "pterosaur" else 13.0))
        cy = -260 + flap * 32
        wing_y = cy - flap * 195
        # Far wing
        pen.poly([(-s * 20, cy - 10), (-s * 220, wing_y - 35), (-s * 95, cy + 40)], col, 9)
        # Body
        pen.oval(0, cy, 105 if kind == "pterosaur" else 75, 52, col, 9)
        # Head + beak/crest/ears
        hx = s * (125 if kind == "pterosaur" else 82)
        if kind == "pterosaur":
            pen.poly([(hx - s * 35, cy - 22), (hx - s * 115, cy - 82), (hx + s * 10, cy - 42)], col, 8)  # head crest
            pen.poly([(hx + s * 25, cy - 22), (hx + s * 175, cy + 4), (hx + s * 25, cy + 18)], (218, 168, 78), 8)  # long beak
        elif kind == "bird":
            pen.poly([(hx + s * 32, cy - 14), (hx + s * 86, cy + 2), (hx + s * 32, cy + 14)], (238, 178, 52), 7)
        else:  # bat ears
            pen.poly([(hx - 14, cy - 32), (hx - 4, cy - 86), (hx + 18, cy - 32)], col, 7)
        pen.oval(hx, cy - 8, 46, 42, col, 9)
        _eye(pen, hx + s * 14, cy - 14, 13, s, blink)
        # Near wing
        pen.poly([(s * 10, cy), (-s * 165, wing_y), (s * 85, cy + 48)], col, 10)

    elif kind in ("boar", "bear", "wolf", "deer", "giant_sloth"):
        palette = {
            "boar": ((112, 74, 52), 145, 92, 115),
            "bear": ((118, 76, 44), 215, 142, 185),
            "wolf": ((136, 132, 126), 175, 86, 155),
            "deer": ((184, 126, 68), 180, 92, 215),
            "giant_sloth": ((148, 112, 76), 195, 130, 175),
        }
        col, rx_b, ry_b, leg_h = palette[kind]
        col_d = tuple(max(20, c - 28) for c in col)
        by = -ry_b if sleep else -(leg_h + ry_b * 0.75) + br * 0.7
        _quad_legs(pen, [-s * rx_b * 0.65, s * rx_b * 0.55], by + ry_b * 0.55, leg_h, 44, col_d, s, cyc + math.pi, walk, run, sleep)
        if kind == "wolf":
            pen.oval(-s * (rx_b + 55), by + 15 + math.sin(t * 6) * 14, 65, 24, col, 8)
        else:
            pen.line([(-s * rx_b, by - 10), (-s * (rx_b + 45), by + 28)], 18, col_d)
        pen.oval(-s * 20, by, rx_b, ry_b, col, 10)
        _quad_legs(pen, [-s * rx_b * 0.45, s * rx_b * 0.72], by + ry_b * 0.55, leg_h, 46, col, s, cyc, walk, run, sleep)
        hx = s * (rx_b + 45)
        hy = by - (115 if kind == "deer" else 48) + (55 if graze else 0)
        if kind == "deer":
            pen.line([(s * rx_b * 0.65, by - 35), (hx - s * 15, hy + 20)], 46, INK)
            pen.line([(s * rx_b * 0.65, by - 35), (hx - s * 15, hy + 20)], 32, col)
            # Giant prehistoric Megaloceros branching antlers!
            for side_a, dx_a in ((-1, -25), (1, 10)):
                pen.line([(hx + s * dx_a, hy - 48), (hx - s * 45 + side_a * 35, hy - 145), (hx - s * 115 + side_a * 45, hy - 195)], 16, BONE_COL)
                pen.line([(hx - s * 45 + side_a * 35, hy - 145), (hx + s * 25 + side_a * 30, hy - 188)], 13, BONE_COL)
        pen.oval(hx, hy, 78 if kind != "bear" else 92, 66 if kind != "bear" else 82, col, 10)
        if kind == "bear":
            pen.oval(hx - s * 38, hy - 68, 26, 26, col, 8)
            pen.oval(hx + s * 22, hy - 68, 26, 26, col, 8)
        elif kind == "wolf":
            pen.poly([(hx - s * 28, hy - 48), (hx - s * 12, hy - 108), (hx + s * 12, hy - 52)], col, 8)
            pen.oval(hx + s * 62, hy + 12, 42, 26, col, 8)
        elif kind == "boar":
            pen.oval(hx + s * 68, hy + 12, 32, 26, (166, 112, 92), 8)
            pen.poly([(hx + s * 46, hy + 26), (hx + s * 96, hy - 18), (hx + s * 68, hy + 34)], BONE_COL, 7)
        _eye(pen, hx + s * 26, hy - 12, 17, s, blink, angry=roar)

    elif kind in ("monkey", "rabbit"):
        col = (152, 98, 56) if kind == "monkey" else (218, 206, 188)
        hop = abs(math.sin(t * 7.0)) * (85 if walk or run else 12)
        by = -135 - hop
        if kind == "monkey":
            # Curled monkey tail
            pts = [(-s * 55 - s * k * 16, by + 20 - math.sin(k * 0.6 + t * 4) * 45) for k in range(8)]
            pen.line(pts, 18, col)
        else:
            pen.oval(-s * 78, by + 25, 26, 26, (250, 248, 244), 7)
        _quad_legs(pen, [-s * 30, s * 28], by + 45, 115, 30, col, s, cyc, walk, run, sleep)
        pen.oval(0, by, 72, 82, col, 9)
        hx, hy = s * 36, by - 96
        if kind == "rabbit":
            pen.oval(hx - s * 18, hy - 95, 18, 62, col, 8)
            pen.oval(hx + s * 14, hy - 92, 18, 60, col, 8)
        else:
            pen.oval(hx - s * 54, hy, 22, 24, (218, 166, 122), 7)
        pen.oval(hx, hy, 64, 58, col, 9)
        _eye(pen, hx + s * 20, hy - 8, 15, s, blink)

    elif kind == "crocodile":
        col = (88, 128, 68)
        by = -68
        pen.poly([(-s * 140, by + 10), (-s * 430, by + 24 + math.sin(t * 4) * 16), (-s * 140, by + 46)], col, 9)
        _quad_legs(pen, [-s * 105, s * 95], by + 25, 58, 32, col, s, cyc, walk, run, sleep)
        pen.oval(0, by, 175, 54, col, 10)
        # Armored back scutes
        for bx_i in range(-120, 121, 48):
            pen.poly([(bx_i - 16, by - 48), (bx_i, by - 74), (bx_i + 16, by - 48)], (62, 96, 46), 6)
        jaw = 36 if roar else 6
        hx = s * 175
        pen.poly([(hx - s * 20, by - 36), (hx + s * 215, by - 18 - jaw), (hx + s * 210, by + 6 - jaw), (hx - s * 20, by + 8)], col, 9)
        pen.poly([(hx - s * 20, by + 8), (hx + s * 205, by + 12 + jaw * 0.5), (hx + s * 198, by + 34 + jaw * 0.5), (hx - s * 20, by + 34)], col, 9)
        for tx_i in range(5):
            tx_p = hx + s * (35 + tx_i * 34)
            pen.poly([(tx_p - 6, by + 2 - jaw), (tx_p + 6, by + 2 - jaw), (tx_p, by + 18 - jaw * 0.4)], BONE_COL, 4)
        _eye(pen, hx + s * 16, by - 38, 18, s, blink, angry=True)

    elif kind == "snake":
        col = (106, 146, 62)
        pts = [(s * (-180 + k * 28), -28 - abs(math.sin(k * 0.7 - t * 5)) * 42) for k in range(14)]
        pen.line(pts, 38, INK)
        pen.line(pts, 24, col)
        hx, hy = pts[-1][0] + s * 18, pts[-1][1] - 18
        pen.oval(hx, hy, 42, 30, col, 8)
        if int(t * 4) % 2 == 0:
            pen.line([(hx + s * 42, hy + 4), (hx + s * 78, hy + 4)], 6, (218, 48, 48))
        _eye(pen, hx + s * 12, hy - 6, 11, s, blink)

    elif kind == "frog":
        col = (96, 168, 68)
        hop = max(0.0, math.sin(t * 5.0)) * 120
        by = -65 - hop
        pen.oval(-s * 24, by + 22, 46, 26, col, 8)
        pen.oval(0, by, 68, 52, col, 9)
        _eye(pen, s * 22, by - 46, 20, s, blink)
        _eye(pen, -s * 8, by - 44, 18, s, blink)

    elif kind == "cave_dog":
        # Cute tame prehistoric cave dog with red rope collar & happily wagging tail!
        col, col_d = (186, 134, 82), (144, 98, 56)
        hop = abs(math.sin(t * 8.0)) * (42 if action == "play" else 0)
        by = -95 if sleep else -195 - hop + br * 0.6
        _quad_legs(pen, [-s * 110, s * 75], by + 48, 135, 36, col_d, s, cyc + math.pi, walk, run, sleep)
        wag = math.sin(t * 14.0) * 34
        pen.line([(-s * 145, by - 12), (-s * 225, by - 65 + wag)], 24, col)
        pen.oval(-s * 15, by, 145, 76, col, 10)
        _quad_legs(pen, [-s * 85, s * 105], by + 48, 135, 38, col, s, cyc, walk, run, sleep)
        # Red pet collar!
        pen.line([(s * 88, by - 58), (s * 135, by + 18)], 20, (214, 46, 36))
        hx, hy = s * 155, by - 62
        pen.oval(hx - s * 32, hy - 26, 26, 52, col_d, 8)  # floppy cute ear
        pen.oval(hx, hy, 74, 66, col, 10)
        pen.oval(hx + s * 62, hy + 10, 32, 22, (232, 198, 152), 8)
        pen.oval(hx + s * 84, hy + 2, 14, 11, INK, 0)  # cute button nose
        if not sleep:
            pen.oval(hx + s * 64, hy + 34, 14, 22, (232, 106, 114), 5)  # happy tongue!
        _eye(pen, hx + s * 22, hy - 14, 18, s, blink)

    elif kind == "baby_dino":
        # Adorable chubby mint-green baby pet dinosaur with big cute eyes & bouncy tail!
        skin, belly = (122, 194, 118), (222, 240, 178)
        hop = abs(math.sin(t * 7.5)) * (58 if action == "play" or walk else 10)
        by = -110 if sleep else -195 - hop + br * 0.6
        pen.poly([(-s * 65, by + 10), (-s * 255, by - 25 + math.sin(t * 8) * 20), (-s * 65, by + 65)], skin, 9)
        _quad_legs(pen, [-s * 22, s * 28], by + 55, 135, 42, skin, s, cyc, walk, run, sleep)
        pen.oval(0, by, 115, 98, skin, 10)
        pen.oval(s * 28, by + 18, 72, 65, belly, 0)
        hx, hy = s * 88, by - 115
        pen.oval(hx, hy, 88, 76, skin, 10)
        pen.oval(hx + s * 56, hy + 12, 46, 36, skin, 9)
        pen.arc(hx + s * 52, hy + 14, 28, 18, 15, 160, 9)
        _eye(pen, hx + s * 22, hy - 16, 24, s, blink)

    elif kind == "pet_boar":
        col = (156, 108, 74)
        by = -85 if sleep else -155 + br * 0.6
        _quad_legs(pen, [-s * 85, s * 65], by + 42, 105, 34, (118, 78, 52), s, cyc + math.pi, walk, run, sleep)
        pen.oval(-s * 10, by, 125, 76, col, 10)
        for dy_s in (-26, 0, 24):
            pen.line([(-s * 85, by + dy_s), (s * 55, by + dy_s)], 8, (108, 68, 42))
        _quad_legs(pen, [-s * 60, s * 88], by + 42, 105, 36, col, s, cyc, walk, run, sleep)
        pen.line([(s * 68, by - 52), (s * 105, by + 16)], 16, (214, 46, 36))
        hx, hy = s * 125, by - 26
        pen.oval(hx, hy, 64, 58, col, 9)
        pen.oval(hx + s * 56, hy + 8, 26, 22, (216, 148, 138), 8)
        _eye(pen, hx + s * 18, hy - 14, 18, s, blink)

    elif kind == "pet_mammoth":
        fur, fur_d = (158, 104, 62), (122, 76, 44)
        by = -110 if sleep else -215 + br * 0.7
        _quad_legs(pen, [-s * 115, s * 75], by + 62, 145, 48, fur_d, s, cyc + math.pi, walk, run, sleep)
        pen.oval(-s * 15, by, 155, 112, fur, 10)
        _quad_legs(pen, [-s * 85, s * 105], by + 62, 145, 50, fur, s, cyc, walk, run, sleep)
        hx, hy = s * 135, by - 55
        pen.oval(hx - s * 42, hy + 10, 52, 66, fur_d, 8)
        pen.oval(hx, hy, 92, 96, fur, 10)
        tr = [(hx + s * 68, hy + 18), (hx + s * 125, hy + 72), (hx + s * 145, hy + 42 + math.sin(t * 5) * 20)]
        pen.line(tr, 34, INK)
        pen.line(tr, 22, fur)
        _eye(pen, hx + s * 32, hy - 14, 22, s, blink)

    elif kind == "pet_bird":
        # Colorful prehistoric parrot flying/perching!
        flap = math.sin(t * 11.0)
        cy = -240 + flap * 24
        pen.poly([(-s * 10, cy), (-s * 145, cy - flap * 145), (s * 45, cy + 36)], (232, 72, 56), 9)
        pen.oval(0, cy, 68, 48, (76, 178, 92), 9)
        pen.oval(s * 68, cy - 16, 42, 40, (248, 204, 52), 9)
        pen.poly([(s * 102, cy - 22), (s * 148, cy - 4), (s * 102, cy + 14)], (242, 138, 38), 7)
        _eye(pen, s * 78, cy - 20, 14, s, blink)

    else:  # fish_school
        for kf, (ox, oy, sc) in enumerate(((-120, -90, 1.0), (45, -145, 0.85), (135, -65, 0.92))):
            wig = math.sin(t * 10 + kf * 2) * 18
            fx_c = ox + math.sin(t * 2 + kf) * 24
            pen.poly([(fx_c - s * 75 * sc, oy), (fx_c - s * 125 * sc, oy - 36 * sc + wig), (fx_c - s * 125 * sc, oy + 36 * sc + wig)], (86, 146, 182), 7)
            pen.oval(fx_c, oy, 72 * sc, 36 * sc, (116, 182, 214), 8)
            pen.oval(fx_c + s * 36 * sc, oy - 6 * sc, 9, 9, INK, 0)

    a = cv2.resize(pen.a, (max(4, pen.a.shape[1] // ss), max(4, pen.a.shape[0] // ss)), interpolation=cv2.INTER_AREA)
    anchor_y = (foot_y - 260) * k if kind in FLYING else foot_y * k
    return a, (a.shape[1] / 2.0, anchor_y)
