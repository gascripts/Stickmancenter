"""The six layered CG VFX of the original thai-horror studio, rendered from absolute time."""
import math
import zlib
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

KINDS = ("fire_lamp", "river_fog_water", "storm_rain_wind", "dust_shafts", "spirit_shadow", "horror_blood_sweat")
DUR = 4.0


@lru_cache(maxsize=6)
def _setup(kind, sw, sh):
    rng = np.random.default_rng(zlib.crc32(kind.encode()))
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    xn = xx / float(sw)
    yn = yy / float(sh)
    dist_c = np.sqrt((xn - 0.5) ** 2 + (yn - 0.5) ** 2) * 1.414

    if kind == "fire_lamp":
        n_emb = 52
        ex, ey = rng.uniform(0, sw, n_emb), rng.uniform(0, sh, n_emb)
        er, evy, eph = rng.uniform(1.5, 4.2, n_emb), rng.uniform(-110, -42, n_emb), rng.uniform(0, 2 * math.pi, n_emb)
        n_smk = 12
        smx, smy = rng.uniform(0, sw, n_smk), rng.uniform(sh * 0.2, sh * 1.1, n_smk)
        smr, smvy = rng.uniform(sw * 0.08, sw * 0.16, n_smk), rng.uniform(-38, -18, n_smk)
    elif kind == "river_fog_water":
        n_sh = 58
        sx, sy = rng.uniform(0, sw, n_sh), rng.uniform(sh * 0.66, sh * 0.98, n_sh)
        sl, sph = rng.uniform(14, 48, n_sh), rng.uniform(0, 2 * math.pi, n_sh)
        n_wisp = 14
        wx, wy = rng.uniform(0, sw, n_wisp), rng.uniform(sh * 0.52, sh * 0.96, n_wisp)
        wrx, wry, wvx = rng.uniform(sw * 0.14, sw * 0.28, n_wisp), rng.uniform(sh * 0.05, sh * 0.12, n_wisp), rng.uniform(22, 48, n_wisp)
    elif kind == "storm_rain_wind":
        n_r1 = 110
        r1x, r1y, r1l, r1vy = rng.uniform(0, sw, n_r1), rng.uniform(0, sh, n_r1), rng.uniform(14, 26, n_r1), rng.uniform(360, 520, n_r1)
        n_r2 = 55
        r2x, r2y, r2l, r2vy = rng.uniform(0, sw, n_r2), rng.uniform(0, sh, n_r2), rng.uniform(28, 52, n_r2), rng.uniform(560, 780, n_r2)
        n_lf = 14
        lfx, lfy = rng.uniform(0, sw, n_lf), rng.uniform(0, sh, n_lf)
        lfvx, lfvy, lfph = rng.uniform(-160, -90, n_lf), rng.uniform(35, 95, n_lf), rng.uniform(0, 2 * math.pi, n_lf)
    elif kind == "dust_shafts":
        n_d1 = 64
        d1x, d1y, d1r = rng.uniform(0, sw, n_d1), rng.uniform(0, sh, n_d1), rng.uniform(1.0, 2.4, n_d1)
        d1vx, d1vy, d1ph = rng.uniform(-14, 18, n_d1), rng.uniform(-16, 12, n_d1), rng.uniform(0, 2 * math.pi, n_d1)
        n_d2 = 16
        d2x, d2y, d2r = rng.uniform(0, sw, n_d2), rng.uniform(0, sh, n_d2), rng.uniform(6.0, 14.0, n_d2)
        d2vx, d2vy, d2ph = rng.uniform(-22, 24, n_d2), rng.uniform(-18, 16, n_d2), rng.uniform(0, 2 * math.pi, n_d2)
    elif kind == "spirit_shadow":
        n_sp = 10
        spx, spy = rng.uniform(0, sw, n_sp), rng.uniform(sh * 0.15, sh * 0.85, n_sp)
        sprx, spry = rng.uniform(sw * 0.10, sw * 0.22, n_sp), rng.uniform(sh * 0.03, sh * 0.08, n_sp)
        spvx, spph = rng.uniform(-55, -24, n_sp), rng.uniform(0, 2 * math.pi, n_sp)
        n_orb = 28
        ox, oy, orad = rng.uniform(0, sw, n_orb), rng.uniform(0, sh, n_orb), rng.uniform(2.0, 5.5, n_orb)
        ovy, oph = rng.uniform(-42, -16, n_orb), rng.uniform(0, 2 * math.pi, n_orb)
    else:  # horror_blood_sweat
        n_bl = 14
        blx = np.concatenate([rng.uniform(sw * 0.02, sw * 0.22, n_bl // 2), rng.uniform(sw * 0.78, sw * 0.98, n_bl - n_bl // 2)])
        bly0, bl_len = rng.uniform(-sh * 0.15, sh * 0.15, n_bl), rng.uniform(sh * 0.12, sh * 0.34, n_bl)
        bl_spd, bl_w = rng.uniform(28, 62, n_bl), rng.uniform(2.5, 6.0, n_bl)
        n_sw = 34
        swx, swy, swr = rng.uniform(0, sw, n_sw), rng.uniform(0, sh, n_sw), rng.uniform(1.4, 3.2, n_sw)
        swvy, swph = rng.uniform(35, 85, n_sw), rng.uniform(0, 2 * math.pi, n_sw)

    return dict(locals())


def overlay(kind, t, sw, sh):
    """RGBA overlay at half resolution."""
    globals_ = _setup(kind, sw, sh)
    return _draw(kind, t, sw, sh, **{k: v for k, v in globals_.items() if k not in ("kind", "sw", "sh", "rng")})


def _draw(kind, t, sw, sh, **v):
    ph = 2.0 * math.pi * (t / DUR)
    dur = DUR
    xn, yn, dist_c = v["xn"], v["yn"], v["dist_c"]
    n_emb = v.get("n_emb")
    ex = v.get("ex")
    ey = v.get("ey")
    er = v.get("er")
    evy = v.get("evy")
    eph = v.get("eph")
    n_smk = v.get("n_smk")
    smx = v.get("smx")
    smy = v.get("smy")
    smr = v.get("smr")
    smvy = v.get("smvy")
    n_sh = v.get("n_sh")
    sx = v.get("sx")
    sy = v.get("sy")
    sl = v.get("sl")
    sph = v.get("sph")
    n_wisp = v.get("n_wisp")
    wx = v.get("wx")
    wy = v.get("wy")
    wrx = v.get("wrx")
    wry = v.get("wry")
    wvx = v.get("wvx")
    n_r1 = v.get("n_r1")
    r1x = v.get("r1x")
    r1y = v.get("r1y")
    r1l = v.get("r1l")
    r1vy = v.get("r1vy")
    n_r2 = v.get("n_r2")
    r2x = v.get("r2x")
    r2y = v.get("r2y")
    r2l = v.get("r2l")
    r2vy = v.get("r2vy")
    n_lf = v.get("n_lf")
    lfx = v.get("lfx")
    lfy = v.get("lfy")
    lfvx = v.get("lfvx")
    lfvy = v.get("lfvy")
    lfph = v.get("lfph")
    n_d1 = v.get("n_d1")
    d1x = v.get("d1x")
    d1y = v.get("d1y")
    d1r = v.get("d1r")
    d1vx = v.get("d1vx")
    d1vy = v.get("d1vy")
    d1ph = v.get("d1ph")
    n_d2 = v.get("n_d2")
    d2x = v.get("d2x")
    d2y = v.get("d2y")
    d2r = v.get("d2r")
    d2vx = v.get("d2vx")
    d2vy = v.get("d2vy")
    d2ph = v.get("d2ph")
    n_sp = v.get("n_sp")
    spx = v.get("spx")
    spy = v.get("spy")
    sprx = v.get("sprx")
    spry = v.get("spry")
    spvx = v.get("spvx")
    spph = v.get("spph")
    n_orb = v.get("n_orb")
    ox = v.get("ox")
    oy = v.get("oy")
    orad = v.get("orad")
    ovy = v.get("ovy")
    oph = v.get("oph")
    n_bl = v.get("n_bl")
    blx = v.get("blx")
    bly0 = v.get("bly0")
    bl_len = v.get("bl_len")
    bl_spd = v.get("bl_spd")
    bl_w = v.get("bl_w")
    n_sw = v.get("n_sw")
    swx = v.get("swx")
    swy = v.get("swy")
    swr = v.get("swr")
    swvy = v.get("swvy")
    swph = v.get("swph")
    frame = np.zeros((sh, sw, 4), dtype=np.float32)

    if kind == "fire_lamp":
        flick = 0.72 + 0.18 * math.sin(ph * 3.0) + 0.10 * math.sin(ph * 7.0 + 1.1)
        glow_mask = np.clip(1.0 - np.sqrt((xn - 0.5) ** 2 * 0.8 + (yn - 1.05) ** 2 * 1.4), 0.0, 1.0) ** 2.2
        a_glow = 58.0 * flick * glow_mask
        frame[:, :, 0] += 255.0 * (a_glow / 255.0)
        frame[:, :, 1] += 150.0 * (a_glow / 255.0)
        frame[:, :, 2] += 48.0 * (a_glow / 255.0)
        frame[:, :, 3] += a_glow
        frame[:, :, 3] = np.clip(frame[:, :, 3] + np.clip((dist_c - 0.58) * 1.6, 0.0, 1.0) * (54.0 + 16.0 * math.sin(ph * 4.0 + 0.7)), 0, 255)
        base_im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8), "RGBA")
        smk_im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(smk_im)
        for i in range(n_smk):
            cx = (smx[i] + 22.0 * math.sin(ph + i)) % sw
            cy = (smy[i] + smvy[i] * t) % (sh + 120) - 60
            r = smr[i]
            sd.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=(170, 150, 138, int(26 * (0.65 + 0.35 * math.sin(ph + i * 1.3)))))
        base_im = Image.alpha_composite(base_im, smk_im.filter(ImageFilter.GaussianBlur(radius=18)))
        ed = ImageDraw.Draw(base_im)
        for i in range(n_emb):
            cx, cy, r = (ex[i] + 16.0 * math.sin(ph * 2.0 + eph[i])) % sw, (ey[i] + evy[i] * t) % sh, er[i]
            twk = 0.55 + 0.45 * math.sin(ph * 3.0 + eph[i])
            ed.ellipse([cx - r * 2.2, cy - r * 2.2, cx + r * 2.2, cy + r * 2.2], fill=(255, 140, 40, int(75 * twk)))
            ed.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 228, 155, int(215 * twk)))
        out_im = base_im

    elif kind == "river_fog_water":
        wave1 = 0.5 + 0.5 * np.sin(xn * 2.0 * math.pi * 2.0 - ph + yn * 3.0)
        wave2 = 0.5 + 0.5 * np.sin(xn * 2.0 * math.pi * 3.0 - ph * 2.0 - yn * 4.5 + 1.2)
        fog_band = np.clip((yn - 0.46) / 0.54, 0.0, 1.0) ** 1.35
        frame[:, :, 0], frame[:, :, 1], frame[:, :, 2] = 190.0, 204.0, 222.0
        frame[:, :, 3] = (wave1 * 0.6 + wave2 * 0.4) * fog_band * 86.0
        base_im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8), "RGBA")
        mist_im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        md = ImageDraw.Draw(mist_im)
        for i in range(n_wisp):
            cx, cy = (wx[i] + wvx[i] * t) % (sw + 200) - 100, wy[i] + 8.0 * math.sin(ph + i)
            md.ellipse([cx - wrx[i], cy - wry[i], cx + wrx[i], cy + wry[i]], fill=(202, 214, 230, 30))
        base_im = Image.alpha_composite(base_im, mist_im.filter(ImageFilter.GaussianBlur(radius=22)))
        wd = ImageDraw.Draw(base_im)
        for i in range(n_sh):
            cx, cy = (sx[i] + 14.0 * math.sin(ph + sph[i])) % sw, sy[i] + 2.0 * math.sin(ph * 2.0 + sph[i])
            al = int(68 * (0.4 + 0.6 * (0.5 + 0.5 * math.sin(ph * 2.0 + sph[i]))))
            wd.line([(cx - sl[i] * 0.5, cy), (cx + sl[i] * 0.5, cy)], fill=(214, 230, 245, al), width=2)
        sh_arr = np.zeros((sh, sw, 4), dtype=np.uint8)
        sh_arr[:, :, 3] = np.clip(np.clip((dist_c - 0.62) * 1.5, 0.0, 1.0) * (46.0 + 10.0 * math.sin(ph)), 0, 255).astype(np.uint8)
        out_im = Image.alpha_composite(base_im, Image.fromarray(sh_arr, "RGBA"))

    elif kind == "storm_rain_wind":
        flash = 0.0
        for ft in (1.75, 1.92):
            dt = abs(t - ft)
            if dt < 0.09:
                flash = max(flash, (1.0 - dt / 0.09) * 58.0)
        if flash > 1.0:
            frame[:, :, 0], frame[:, :, 1], frame[:, :, 2] = 215.0, 226.0, 255.0
            frame[:, :, 3] = flash * np.clip(1.0 - yn * 1.15, 0.0, 1.0)
        mist_b = np.clip((yn - 0.62) / 0.38, 0.0, 1.0) * 44.0
        frame[:, :, 0] = np.where(mist_b > frame[:, :, 3], 178.0, frame[:, :, 0])
        frame[:, :, 1] = np.where(mist_b > frame[:, :, 3], 192.0, frame[:, :, 1])
        frame[:, :, 2] = np.where(mist_b > frame[:, :, 3], 210.0, frame[:, :, 2])
        frame[:, :, 3] = np.maximum(frame[:, :, 3], mist_b)
        base_im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8), "RGBA")
        rd = ImageDraw.Draw(base_im)
        for i in range(n_r1):
            x0, y0, ln = (r1x[i] - r1vy[i] * 0.24 * t) % sw, (r1y[i] + r1vy[i] * t) % sh, r1l[i]
            rd.line([(x0, y0), (x0 - ln * 0.24, y0 + ln)], fill=(190, 208, 226, 62), width=1)
        for i in range(n_r2):
            x0, y0, ln = (r2x[i] - r2vy[i] * 0.28 * t) % sw, (r2y[i] + r2vy[i] * t) % sh, r2l[i]
            rd.line([(x0, y0), (x0 - ln * 0.28, y0 + ln)], fill=(218, 232, 248, 118), width=2)
        for i in range(n_lf):
            x0, y0 = (lfx[i] + lfvx[i] * t) % sw, (lfy[i] + lfvy[i] * t + 14.0 * math.sin(ph * 2.0 + lfph[i])) % sh
            ang = ph * 3.0 + lfph[i]
            dx, dy = 6.0 * math.cos(ang), 3.0 * math.sin(ang)
            rd.polygon([(x0 - dx, y0 - dy), (x0 + dy, y0 - dx * 0.5), (x0 + dx, y0 + dy), (x0 - dy, y0 + dx * 0.5)], fill=(22, 26, 34, 155))
        out_im = base_im

    elif kind == "dust_shafts":
        diag = xn * 0.85 - yn * 0.45
        shafts = np.clip(np.sin(diag * 14.0 + 0.3 * math.sin(ph)), 0.0, 1.0) ** 3.2 * np.clip(1.0 - yn * 0.75, 0.0, 1.0) * (0.75 + 0.25 * math.sin(ph))
        frame[:, :, 0], frame[:, :, 1], frame[:, :, 2], frame[:, :, 3] = 238.0, 224.0, 192.0, shafts * 34.0
        base_im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8), "RGBA")
        bok_im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bok_im)
        for i in range(n_d2):
            cx, cy, r = (d2x[i] + d2vx[i] * t + 10.0 * math.sin(ph + d2ph[i])) % sw, (d2y[i] + d2vy[i] * t + 8.0 * math.cos(ph + d2ph[i])) % sh, d2r[i]
            bd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 226, 198, int(42 * (0.55 + 0.45 * math.sin(ph + d2ph[i])))))
        base_im = Image.alpha_composite(base_im, bok_im.filter(ImageFilter.GaussianBlur(radius=4)))
        dd = ImageDraw.Draw(base_im)
        for i in range(n_d1):
            cx, cy, r = (d1x[i] + d1vx[i] * t + 6.0 * math.sin(ph + d1ph[i])) % sw, (d1y[i] + d1vy[i] * t) % sh, d1r[i]
            dd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(248, 238, 214, int(125 * (0.5 + 0.5 * math.sin(ph * 2.0 + d1ph[i])))))
        out_im = base_im

    elif kind == "spirit_shadow":
        sweep = np.clip(np.sin((xn - t / dur) * 2.0 * math.pi), 0.0, 1.0) ** 2.0
        vig = np.clip((dist_c - 0.50) * 1.65, 0.0, 1.0) * (74.0 + 20.0 * math.sin(ph))
        frame[:, :, 0], frame[:, :, 1], frame[:, :, 2] = 10.0, 8.0, 20.0
        frame[:, :, 3] = np.clip(vig + sweep * 26.0 * np.clip(dist_c, 0.0, 1.0), 0, 165)
        base_im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8), "RGBA")
        sp_im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        spd = ImageDraw.Draw(sp_im)
        for i in range(n_sp):
            cx, cy = (spx[i] + spvx[i] * t) % (sw + 180) - 90, spy[i] + 18.0 * math.sin(ph + spph[i])
            spd.ellipse([cx - sprx[i], cy - spry[i], cx + sprx[i], cy + spry[i]], fill=(176, 168, 235, int(42 * (0.5 + 0.5 * math.sin(ph * 2.0 + spph[i])))))
        base_im = Image.alpha_composite(base_im, sp_im.filter(ImageFilter.GaussianBlur(radius=18)))
        od = ImageDraw.Draw(base_im)
        for i in range(n_orb):
            cx, cy, r = (ox[i] + 14.0 * math.sin(ph + oph[i])) % sw, (oy[i] + ovy[i] * t) % sh, orad[i]
            al = int(115 * (0.45 + 0.55 * math.sin(ph * 2.0 + oph[i])))
            od.ellipse([cx - r * 2.0, cy - r * 2.0, cx + r * 2.0, cy + r * 2.0], fill=(168, 160, 236, al // 3))
            od.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(230, 226, 255, al))
        out_im = base_im

    else:  # horror_blood_sweat
        pulse = 0.72 + 0.28 * math.sin(ph * 2.0)
        edge = np.clip((dist_c - 0.52) * 1.75, 0.0, 1.0)
        frame[:, :, 0], frame[:, :, 1], frame[:, :, 2], frame[:, :, 3] = 104.0 * edge, 8.0, 12.0, edge * 94.0 * pulse
        base_im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8), "RGBA")
        csmk = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        cd = ImageDraw.Draw(csmk)
        for i in range(6):
            cx, cy = (sw * (0.1 + 0.16 * i) + 25.0 * math.sin(ph + i)) % sw, sh * 0.88 - 18.0 * math.sin(ph + i * 1.4)
            cd.ellipse([cx - 95, cy - 42, cx + 95, cy + 42], fill=(138, 18, 24, 32))
        base_im = Image.alpha_composite(base_im, csmk.filter(ImageFilter.GaussianBlur(radius=20)))
        bd = ImageDraw.Draw(base_im)
        for i in range(n_bl):
            x, cur_y, w = blx[i], (bly0[i] + bl_spd[i] * t) % (sh * 0.75), bl_w[i]
            y0 = max(0.0, cur_y - bl_len[i])
            if cur_y > 2:
                bd.line([(x, y0), (x, cur_y)], fill=(132, 10, 16, 168), width=int(max(2, w)))
                bd.ellipse([x - w * 0.8, cur_y - w * 0.8, x + w * 0.8, cur_y + w * 1.1], fill=(162, 14, 20, 210))
                bd.ellipse([x - w * 0.3, cur_y - w * 0.2, x + w * 0.15, cur_y + w * 0.3], fill=(246, 170, 170, 165))
        for i in range(n_sw):
            cx, cy, r = swx[i] + 3.0 * math.sin(ph + swph[i]), (swy[i] + swvy[i] * t) % sh, swr[i]
            bd.ellipse([cx - r * 0.7, cy - r * 1.2, cx + r * 0.7, cy + r * 1.2], fill=(215, 228, 242, int(85 * (0.5 + 0.5 * math.sin(ph * 2.0 + swph[i])))))
        out_im = base_im

    return out_im


def apply(img, kind, t, amount=1.0):
    h, w = img.shape[:2]
    a = np.array(overlay(kind, t, w // 2, h // 2))
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)
    al = cv2.convertScaleAbs(a[..., 3], alpha=min(amount, 2.0))
    m = cv2.merge((al, al, al))
    return cv2.add(cv2.multiply(img, 255 - m, scale=1 / 255), cv2.multiply(a[..., :3], m, scale=1 / 255))
