"""Thai-safe text + Prehistoric Stone-Age Carved Rock Cover Typography:
- HarfBuzz (RAQM) Thai shaping, mixed Thai/Latin fonts, wrapping, paging, HUD
- `stone_text_layer()` & `stone_cover()`: Procedural chiseled 3D Stone-Age rock lettering (ฟอนต์ยุคหินแกะสลักหิน)
  with faceted chiseled contours, 3D basalt extrusion, sandstone/amber-rock gradient, chiseled cracks & bone accents.
"""
import glob
import math
import os
import re
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

try:
    from pythainlp.tokenize import word_tokenize
except ImportError:
    word_tokenize = None

FONT_DIRS = ["assets/fonts", "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts"),
             "/Library/Fonts", "C:/Windows/Fonts"]


@lru_cache(maxsize=None)
def find_font(*names):
    for name in names:
        if os.path.isfile(name):
            return name
        for d in FONT_DIRS:
            hit = sorted(glob.glob(os.path.join(d, "**", name), recursive=True))
            if hit:
                return hit[0]
    raise FileNotFoundError(f"ไม่พบฟอนต์ {names} — ติดตั้ง fonts-noto หรือวางไฟล์ .ttf ใน assets/fonts")


@lru_cache(maxsize=64)
def fonts(size, thai_font=""):
    eng = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    th = find_font(*([thai_font] if thai_font else []), "NotoSansThai-Bold.ttf", "NotoSansThaiUI-Bold.ttf",
                   "Kanit-Bold.ttf", "Sarabun-Bold.ttf", "Loma-Bold.ttf", "LeelaUIb.ttf")
    la = find_font("NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf")
    return (ImageFont.truetype(th, size, layout_engine=eng),
            ImageFont.truetype(la, int(size * 0.94), layout_engine=eng))


def runs(text):
    for m in re.finditer(r"[\u0E00-\u0E7F]+|[^\u0E00-\u0E7F]+", text):
        yield m.group()[0] >= "\u0E00" and m.group()[0] <= "\u0E7F", m.group()


def width(draw, text, f):
    return sum(draw.textlength(s, font=f[0] if th else f[1]) for th, s in runs(text))


def draw_line(draw, x, y, text, f, fill, stroke=3, stroke_fill=(10, 6, 14, 255)):
    base = y + f[0].size
    for th, s in runs(text):
        font = f[0] if th else f[1]
        draw.text((x, base), s, font=font, fill=fill, anchor="ls", stroke_width=stroke, stroke_fill=stroke_fill)
        x += draw.textlength(s, font=font)


_CLUSTER = re.compile(r"[\u0E40-\u0E44]?[\u0E01-\u0E2E][\u0E30-\u0E3A\u0E45\u0E47-\u0E4E]*|.", re.S)


def tokens(text):
    if word_tokenize:
        return word_tokenize(text, engine="newmm", keep_whitespace=True)
    return [p for p in re.split(r"(\s+)", text) if p]


def wrap(draw, text, f, max_w):
    lines = []
    for para in text.split("\n"):
        cur = ""
        toks = []
        for tok in tokens(para):
            toks += [tok] if width(draw, tok, f) <= max_w else _CLUSTER.findall(tok)
        for tok in toks:
            if cur.strip() and width(draw, cur + tok, f) > max_w:
                lines.append(cur.strip())
                cur = tok
            else:
                cur += tok
        if cur.strip():
            lines.append(cur.strip())
    return lines


def pages(text, W, H, theme):
    d = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    f = fonts(int(min(W, H) * theme.get("sub_size", 0.050)), theme.get("font", ""))
    max_w = W - int(W * 0.14)
    lines = wrap(d, text, f, max_w)
    if len(lines) == 2:
        w = max_w
        while w > max_w * 0.5:
            w -= max_w * 0.04
            cand = wrap(d, text, f, w)
            if len(cand) != 2:
                break
            lines = cand
    return ["\n".join(lines[i:i + 2]) for i in range(0, len(lines), 2)] or [""]


def split_english(en, n):
    words = en.split()
    return [" ".join(words[len(words) * i // n:len(words) * (i + 1) // n]) for i in range(n)]


def _color(theme, key, default, a=255):
    return (*theme.get(key, default), a)


# ---------------- Prehistoric Stone-Age Carved Rock Font Renderer (ฟอนต์ยุคหิน) ----------------

def stone_text_layer(W, H, text_str, center_y, max_size=132, max_w_ratio=0.86, palette="amber_stone", thai_font=""):
    """Render chunky Stone-Age chiseled rock Thai lettering as an RGBA PIL Image (W x H):
    - Faceted hand-carved rock edges (preserves 100% of Thai vowels & tone marks!)
    - Deep 3D carved basalt drop-block + thick dark charcoal outline
    - Sunlit chiseled top bevel, sandstone/granite gradient, mineral speckles & carved crack fissures
    """
    im_out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if not text_str or not text_str.strip():
        return im_out

    u = min(W, H) / 1080.0
    d_tmp = ImageDraw.Draw(Image.new("RGBA", (16, 16)))
    max_w = W * max_w_ratio

    # Support multi-line titles (split by \n or wrap if very long)
    raw_lines = [ln.strip() for ln in text_str.strip().split("\n") if ln.strip()]
    size = int(max_size * u)
    if len(raw_lines) == 1 and width(d_tmp, raw_lines[0], fonts(size, thai_font)) > max_w * 1.25:
        raw_lines = wrap(d_tmp, raw_lines[0], fonts(int(size * 0.88), thai_font), max_w)
    while size > int(34 * u) and any(width(d_tmp, ln, fonts(size, thai_font)) > max_w for ln in raw_lines):
        size -= 3

    f = fonts(size, thai_font)
    line_gap = int(size * 1.30)
    total_h = line_gap * len(raw_lines)

    # 1. Draw crisp white glyph mask
    mask_im = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(mask_im)
    y_cur = int(center_y - total_h / 2)
    for li, ln in enumerate(raw_lines):
        lw_px = width(dm, ln, f)
        x_cur = (W - lw_px) / 2.0
        base = y_cur + f[0].size
        # Slight alternating caveman tilt per run/cluster without breaking Thai combining marks!
        for th_flag, s_run in runs(ln):
            font = f[0] if th_flag else f[1]
            clusters = _CLUSTER.findall(s_run) if th_flag else list(s_run)
            for ci, cl in enumerate(clusters):
                adv = dm.textlength(cl, font=font)
                jitter_y = int(round(math.sin(ci * 2.3 + li * 1.7) * max(1.0, 2.4 * u)))
                dm.text((x_cur, base + jitter_y), cl, font=font, fill=255, anchor="ls")
                x_cur += adv
        y_cur += line_gap

    mask = np.array(mask_im, np.uint8)
    ys, xs = np.where(mask > 20)
    if not len(xs):
        return im_out

    # Crop tight ROI with padding for fast OpenCV rock-carving shaders
    pad = int(42 * u) + 16
    x0, y0 = max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad)
    x1, y1 = min(W, int(xs.max()) + pad), min(H, int(ys.max()) + pad)
    m_roi = mask[y0:y1, x0:x1]
    rh, rw = m_roi.shape

    # 2. Chiseled rock edge displacement (low-amplitude blocky noise -> hand-carved stone silhouette!)
    rng = np.random.default_rng(sum(map(ord, text_str)) + 91)
    cell = max(5, int(11 * u))
    gh, gw = max(2, rh // cell), max(2, rw // cell)
    nx = cv2.resize(rng.uniform(-1, 1, (gh, gw)).astype(np.float32), (rw, rh), interpolation=cv2.INTER_NEAREST)
    ny = cv2.resize(rng.uniform(-1, 1, (gh, gw)).astype(np.float32), (rw, rh), interpolation=cv2.INTER_NEAREST)
    nx = cv2.GaussianBlur(nx, (0, 0), max(1.0, 1.6 * u))
    ny = cv2.GaussianBlur(ny, (0, 0), max(1.0, 1.6 * u))
    yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
    chisel_amp = max(1.2, 2.5 * u)
    carved = cv2.remap(m_roi, (xx + nx * chisel_amp).astype(np.float32), (yy + ny * chisel_amp).astype(np.float32),
                       cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    face_mask = (carved > 118).astype(np.uint8) * 255

    # 3. Build 3D extruded stone block wall + outer dark charcoal caveman outline
    depth_steps = max(4, int(11 * u))
    extrude = face_mask.copy()
    for st in range(1, depth_steps + 1):
        shifted = np.zeros_like(face_mask)
        dx_s, dy_s = int(round(st * 0.65)), st
        if dy_s < rh and dx_s < rw:
            shifted[dy_s:, dx_s:] = face_mask[:rh - dy_s, :rw - dx_s]
            extrude = np.maximum(extrude, shifted)

    out_k = max(3, int(7 * u) * 2 + 1)
    ker_round = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (out_k, out_k))
    outline_mask = cv2.dilate(extrude, ker_round)

    # Soft outer drop shadow
    drop = np.zeros_like(outline_mask)
    sd_y, sd_x = max(2, int(8 * u)), max(2, int(5 * u))
    if sd_y < rh and sd_x < rw:
        drop[sd_y:, sd_x:] = outline_mask[:rh - sd_y, :rw - sd_x]
    drop = cv2.GaussianBlur(drop, (0, 0), max(2.0, 5.5 * u))

    # 4. Stone surface texture (amber sandstone or grey granite + chiseled bevel + rock speckles + cracks!)
    if palette == "granite":
        c_top = np.array([232, 226, 214], np.float32)
        c_mid = np.array([186, 178, 166], np.float32)
        c_bot = np.array([138, 128, 118], np.float32)
        c_bevel = np.array([252, 250, 245], np.float32)
        c_wall = np.array([68, 60, 54], np.float32)
    elif palette == "bone_horror":
        c_top = np.array([248, 242, 226], np.float32)
        c_mid = np.array([218, 206, 184], np.float32)
        c_bot = np.array([164, 42, 36], np.float32)
        c_bevel = np.array([255, 252, 244], np.float32)
        c_wall = np.array([54, 18, 18], np.float32)
    else:  # "amber_stone" — classic prehistoric warm golden-ochre carved stone!
        c_top = np.array([255, 234, 138], np.float32)
        c_mid = np.array([244, 186, 76], np.float32)
        c_bot = np.array([204, 124, 44], np.float32)
        c_bevel = np.array([255, 249, 204], np.float32)
        c_wall = np.array([92, 50, 24], np.float32)

    v_norm = np.clip((yy - (ys.min() - y0)) / max(12.0, float(ys.max() - ys.min())), 0.0, 1.0)[..., None]
    stone_rgb = np.where(
        v_norm < 0.5,
        c_top * (1 - v_norm * 2) + c_mid * (v_norm * 2),
        c_mid * (1 - (v_norm - 0.5) * 2) + c_bot * ((v_norm - 0.5) * 2),
    )

    # Faceted mineral grain & darker stone pits
    speck = rng.integers(-22, 23, (max(2, rh // 2), max(2, rw // 2)), np.int16)
    speck = cv2.resize(speck, (rw, rh), interpolation=cv2.INTER_NEAREST)[..., None]
    stone_rgb = np.clip(stone_rgb + speck, 0, 255)

    # Sunlit top-left chiseled stone bevel & dark bottom-right inner bevel
    bev_shift = max(2, int(4 * u))
    eroded_up = np.zeros_like(face_mask)
    eroded_up[bev_shift:, bev_shift:] = face_mask[:rh - bev_shift, :rw - bev_shift]
    top_bevel = ((face_mask > 0) & (eroded_up == 0)).astype(np.float32)[..., None]
    stone_rgb = stone_rgb * (1 - 0.72 * top_bevel) + c_bevel * (0.72 * top_bevel)

    eroded_dn = np.zeros_like(face_mask)
    eroded_dn[:rh - bev_shift, :rw - bev_shift] = face_mask[bev_shift:, bev_shift:]
    bot_bevel = ((face_mask > 0) & (eroded_dn == 0)).astype(np.float32)[..., None]
    stone_rgb = stone_rgb * (1 - 0.42 * bot_bevel) + c_wall * (0.42 * bot_bevel)

    # Carved prehistoric stone cracks across the letter faces!
    crack_layer = np.zeros((rh, rw), np.uint8)
    n_cracks = max(6, rw // max(24, int(65 * u)))
    for _ in range(n_cracks):
        cx_k = int(rng.integers(10, max(12, rw - 10)))
        cy_k = int(rng.integers(10, max(12, rh - 10)))
        pts_k = [(cx_k, cy_k)]
        ang_k = float(rng.uniform(0, math.pi * 2))
        for _ in range(4):
            ang_k += float(rng.uniform(-0.85, 0.85))
            step_k = float(rng.uniform(8, 20) * u + 4)
            cx_k = int(cx_k + math.cos(ang_k) * step_k)
            cy_k = int(cy_k + math.sin(ang_k) * step_k)
            pts_k.append((cx_k, cy_k))
        cv2.polylines(crack_layer, [np.array(pts_k, np.int32)], False, 255, max(1, int(2.0 * u)), cv2.LINE_AA)
    cr_mask = ((crack_layer > 0) & (face_mask > 0)).astype(np.float32)[..., None]
    stone_rgb = stone_rgb * (1 - 0.68 * cr_mask) + np.array([52, 30, 16], np.float32) * (0.68 * cr_mask)

    # 5. Composite layers in ROI: soft shadow -> INK outline -> 3D stone wall -> chiseled stone face
    roi_rgba = np.zeros((rh, rw, 4), np.uint8)
    # Soft shadow
    sh_a = (drop.astype(np.float32) * 0.55).astype(np.uint8)
    roi_rgba[..., 3] = sh_a
    roi_rgba[..., :3] = 12

    # Thick INK outer border
    ink_m = outline_mask > 0
    roi_rgba[ink_m, 0] = 32
    roi_rgba[ink_m, 1] = 20
    roi_rgba[ink_m, 2] = 14
    roi_rgba[ink_m, 3] = 255

    # 3D extruded dark stone block wall (inset slightly inside outline)
    wall_m = (extrude > 0) & (face_mask == 0)
    roi_rgba[wall_m, :3] = c_wall.astype(np.uint8)
    roi_rgba[wall_m, 3] = 255

    # Chiseled stone face (anti-aliased edge blend)
    aa_face = cv2.GaussianBlur(face_mask, (3, 3), 0.7).astype(np.float32) / 255.0
    fg_m = aa_face > 0.05
    for ch_i in range(3):
        roi_rgba[..., ch_i] = np.where(
            fg_m,
            np.clip(roi_rgba[..., ch_i] * (1 - aa_face) + stone_rgb[..., ch_i] * aa_face, 0, 255),
            roi_rgba[..., ch_i],
        ).astype(np.uint8)

    patch_im = Image.fromarray(roi_rgba, "RGBA")
    im_out.alpha_composite(patch_im, (x0, y0))
    return im_out


def draw_stone_tablet(im, x0, y0, x1, y1, u):
    """Draw a hand-chiseled prehistoric stone slab plaque with corner bone/vine accents for title cards."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    w, h = max(20, x1 - x0), max(20, y1 - y0)
    slab = np.zeros((h + 24, w + 24, 4), np.uint8)
    # Jagged faceted rock slab polygon
    pts = [
        (18, 28), (w // 4, 12), (w // 2, 18), (w * 3 // 4, 10), (w + 6, 26),
        (w + 12, h // 2), (w + 4, h + 4), (w * 2 // 3, h + 12), (w // 3, h + 6), (14, h + 8), (8, h // 2),
    ]
    p_arr = np.array(pts, np.int32)
    # Shadow + stone base + outline
    cv2.fillPoly(slab, [p_arr + np.array([6, 8])], (14, 10, 8, 150), cv2.LINE_AA)
    cv2.fillPoly(slab, [p_arr], (112, 88, 66, 242), cv2.LINE_AA)
    in_arr = np.array([(12 + int((px - 12) * 0.96) + int(w * 0.02), 12 + int((py - 12) * 0.93) + int(h * 0.035)) for px, py in pts], np.int32)
    cv2.fillPoly(slab, [in_arr], (144, 116, 88, 245), cv2.LINE_AA)
    cv2.polylines(slab, [p_arr], True, (35, 23, 16, 255), max(3, int(6 * u)), cv2.LINE_AA)
    im.alpha_composite(Image.fromarray(slab, "RGBA"), (max(0, x0 - 12), max(0, y0 - 12)))


def overlay(W, H, theme, subtitle="", hud_left="", hud_right="", title=None, card=None, english=""):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = min(W, H) / 1080.0
    font = theme.get("font", "")
    bg, border = theme.get("bg", [14, 7, 22]), _color(theme, "border", [232, 184, 92])
    accent = _color(theme, "accent", [216, 36, 44])
    text_c, sub_c = _color(theme, "text", [254, 249, 240]), _color(theme, "sub", [242, 200, 118])
    top = int((96 if H > W else 44) * u)

    def box(x0, y0, x1, y1, fill=(*bg, 222), line=border):
        d.rounded_rectangle([x0, y0, x1, y1], radius=int(14 * u), fill=fill, outline=line, width=max(2, int(2 * u)))

    def centered(y, s, size, fill, max_w):
        while size > 18 and width(d, s, fonts(size, font)) > max_w:
            size -= 2
        f = fonts(size, font)
        draw_line(d, (W - width(d, s, f)) / 2, y, s, f, fill, stroke=int(4 * u) + 1)

    f_hud = fonts(int(30 * u), font)
    for s, right in ((hud_left, False), (hud_right, True)):
        if s:
            tw = width(d, s, f_hud)
            x = (W - 56 * u - tw - 40 * u) if right else 48 * u
            y = top + (80 * u if right and H > W else 0)
            box(x, y, x + tw + 40 * u, y + 62 * u)
            draw_line(d, x + 20 * u, y + 8 * u, s, f_hud, sub_c if right else text_c, stroke=2)
    if title:
        # Prehistoric Stone-Age Carved Slab + Chiseled Rock Font!
        y = H * 0.25
        draw_stone_tablet(im, W * 0.09, y, W * 0.91, y + 235 * u, u)
        im.alpha_composite(stone_text_layer(W, H, title.get("main", ""), y + 88 * u, max_size=92, max_w_ratio=0.76, thai_font=font))
        if title.get("sub"):
            im.alpha_composite(stone_text_layer(W, H, title.get("sub", ""), y + 182 * u, max_size=46, max_w_ratio=0.74, palette="granite", thai_font=font))
        d = ImageDraw.Draw(im)
    if card:
        y = H * 0.22
        draw_stone_tablet(im, W * 0.09, y, W * 0.91, y + 355 * u, u)
        im.alpha_composite(stone_text_layer(W, H, card.get("title", ""), y + 78 * u, max_size=68, max_w_ratio=0.76, thai_font=font))
        d = ImageDraw.Draw(im)
        if card.get("sub"):
            centered(y + 138 * u, card.get("sub", ""), int(36 * u), sub_c, W * 0.78)
        box(W * 0.26, y + 218 * u, W * 0.74, y + 312 * u, fill=accent, line=text_c)
        centered(y + 234 * u, card.get("button", "กดติดตาม"), int(40 * u), text_c, W * 0.44)
    if subtitle or english:
        f = fonts(int(min(W, H) * theme.get("sub_size", 0.050)), font)
        fe = fonts(int(min(W, H) * theme.get("en_size", 0.034)), font)
        max_w = W - int(W * 0.12)
        lines = [(s, f, text_c, int(f[0].size * 1.36)) for s in subtitle.split("\n") if s]
        en_c = _color(theme, "en", [255, 214, 90])
        lines += [(s, fe, en_c, int(fe[0].size * 1.32)) for s in (wrap(d, english, fe, max_w) if english else [])]
        tw = max(width(d, s, lf) for s, lf, _, _ in lines)
        y1 = H - (280 if H > W else 20) * u
        y = y1 - sum(lh for *_, lh in lines) - 18 * u
        box((W - tw) / 2 - 32 * u, y, (W + tw) / 2 + 32 * u, y1)
        y += 6 * u
        for s, lf, color, lh in lines:
            draw_line(d, (W - width(d, s, lf)) / 2, y, s, lf, color, stroke=int(4 * u) + 1)
            y += lh
    return im
