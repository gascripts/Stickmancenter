"""Audio: decode, pause alignment, BGM/SFX synth, ducking mix (block-wise, low RAM), -14 LUFS."""
import json
import os
import subprocess
import wave
from functools import lru_cache

import numpy as np

from . import voicefx

SR = 48000


@lru_cache(maxsize=4)
def decode(path):
    """Any audio format (wav/mp3/m4a/...) -> mono float32 48 kHz."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError(f"อ่านไฟล์เสียงไม่ได้: {path}\n{r.stderr.decode(errors='ignore')}")
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0


@lru_cache(maxsize=16)
def voice_clip(path, offset, length, style):
    x = decode(path)[int(offset * SR):]
    if length is not None:
        x = x[:int(length * SR)]
    return voicefx.apply(x, style)


def rms_frames(x, hop):
    n = len(x) // hop
    if n == 0:
        return np.zeros(1, np.float32)
    return np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))


def align_to_pauses(path, weights, offset=0.0, min_shot=2.0):
    """Return len(weights)+1 cut times (seconds, from `offset`), snapped to quiet points."""
    x = decode(path)[int(offset * SR):]
    dur, n = len(x) / SR, len(weights)
    if dur <= 0:
        raise ValueError(f"ไฟล์เสียงสั้นเกินไป: {path}")
    cum = np.concatenate([[0], np.cumsum(weights)]) / float(sum(weights))
    if dur <= n * min_shot:
        return list(cum * dur)
    e = rms_frames(x, SR // 100)
    e = np.convolve(e, np.ones(15) / 15, mode="same")  # 100 values/s, cheap
    e = e / (np.percentile(e, 95) + 1e-9)
    cuts = [0.0]
    for i in range(1, n):
        lo = cuts[-1] + min_shot
        hi = dur - min_shot * (n - i)
        target = min(max(cum[i] * dur, lo), hi)
        a, b = int(max(lo, target - 0.8) * 100), int(min(hi, target + 0.8) * 100)
        b = min(b, len(e) - 1)
        if b <= a:
            cuts.append(target)
            continue
        cost = e[a:b + 1] + 0.12 * np.abs(np.arange(a, b + 1) / 100.0 - target)
        cuts.append((a + int(np.argmin(cost))) / 100.0)
    cuts.append(dur)
    return cuts


def mouth_track(path, start, dur, fps):
    """Frame-accurate continuous syllable lip-sync envelope (0.0..1.0) at video FPS.
    Tracks real vowel peaks, plosive closures and inter-syllable dips so the mouth matches speech rhythm accurately."""
    x = decode(path)
    i0, i1 = max(0, int(start * SR)), min(len(x), int((start + dur) * SR))
    n_frames = max(1, int(round(dur * fps)))
    seg = x[i0:i1]
    if len(seg) < SR // fps:
        return [0.0] * n_frames
    # Pre-emphasis boosts speech formants & consonant articulation over low rumble
    pre = np.empty_like(seg)
    pre[0] = seg[0]
    pre[1:] = seg[1:] - 0.92 * seg[:-1]
    # Sub-frame envelope (3x video FPS ~ 90 Hz) to catch rapid Thai syllable dips
    sub_fps = fps * 3
    hop = max(1, SR // sub_fps)
    sub_e = rms_frames(pre, hop)
    if len(sub_e) == 0:
        return [0.0] * n_frames
    ref_all = rms_frames(x, max(1, SR // fps))
    p92 = float(np.percentile(ref_all, 92)) + 1e-6
    noise_floor = max(0.008, 0.14 * p92)
    norm = np.clip((sub_e - noise_floor) / (0.78 * p92), 0.0, 1.25)
    # Local syllable contrast: fast envelope minus slow moving baseline accentuates syllable closures
    fast = np.convolve(norm, np.array([0.25, 0.5, 0.25], np.float32), mode="same")
    slow = np.convolve(norm, np.ones(11, np.float32) / 11.0, mode="same")
    artic = np.clip(fast * 0.72 + np.maximum(0.0, fast - slow * 0.58) * 1.15, 0.0, 1.0)
    out = []
    for f in range(n_frames):
        a = min(len(artic) - 1, f * 3)
        b = min(len(artic), a + 3)
        val = float(np.mean(artic[a:b]))
        # Clean gate so brief pauses & '...' close the mouth completely
        out.append(round(val, 3) if val > 0.08 else 0.0)
    return out


# ---------------- synth ----------------
def _env(n, attack, decay):
    t = np.arange(n, dtype=np.float32) / SR
    return (1 - np.exp(-t * attack)) * np.exp(-t * decay)


def _smooth(x, win):
    cs = np.cumsum(np.concatenate([[0.0], x.astype(np.float64)]))
    y = ((cs[win:] - cs[:-win]) / win).astype(np.float32)
    return np.pad(y, (0, len(x) - len(y)), mode="edge")


@lru_cache(maxsize=64)
def synth_sfx(name):
    rng = np.random.default_rng(sum(map(ord, name)))
    noise = lambda s: rng.normal(0, 1, int(s * SR)).astype(np.float32)
    tone = lambda f, s: np.sin(2 * np.pi * f * np.arange(int(s * SR), dtype=np.float32) / SR)
    if name == "thunder":
        x = noise(3.0)
        return _smooth(x, 220) * _env(len(x), 30, 1.3) * 5.0
    if name == "boom":
        return tone(46, 1.6) * _env(int(1.6 * SR), 200, 3.0) * 0.9
    if name == "whoosh":
        x = noise(0.6)
        return _smooth(x, 30) * np.sin(np.linspace(0, np.pi, len(x))).astype(np.float32) ** 2 * 1.6
    if name == "knock":
        out = np.zeros(int(1.3 * SR), np.float32)
        k = (tone(150, 0.18) + 0.4 * _smooth(noise(0.18), 12)) * _env(int(0.18 * SR), 900, 30)
        for at in (0.0, 0.35, 0.7):
            i = int(at * SR)
            out[i:i + len(k)] += k * 0.8
        return out
    if name == "heartbeat":
        out = np.zeros(int(2.0 * SR), np.float32)
        k = tone(55, 0.22) * _env(int(0.22 * SR), 300, 18)
        for at in (0.0, 0.28, 1.0, 1.28):
            i = int(at * SR)
            out[i:i + len(k)] += k
        return out
    if name.startswith("heartrace:"):  # pounding heart that speeds up, audible on phone speakers
        length = float(name.split(":")[1])
        out = np.zeros(int((length + 0.6) * SR), np.float32)
        n = int(0.2 * SR)
        thump = (tone(58, 0.2) + 0.7 * tone(116, 0.2) + 0.25 * tone(232, 0.2)) * _env(n, 320, 20)
        at = 0.0
        while at < length:
            p = at / length
            beat = 60.0 / (95 + 55 * p)  # 95 -> 150 beats per minute
            for off, level in ((0.0, 1.0), (beat * 0.34, 0.7)):
                i = int((at + off) * SR)
                out[i:i + n] += thump[:len(out) - i] * level * (0.75 + 0.45 * p)
            at += beat
        return out
    if name == "wail":  # long hollow moan
        n = int(4.2 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        ph = 2 * np.pi * np.cumsum(np.linspace(360, 250, n) + 9 * np.sin(2 * np.pi * 4.5 * t)) / SR
        env = np.sin(np.pi * t / 4.2).astype(np.float32) ** 1.6
        breath = (_smooth(noise(4.2), 24) - _smooth(noise(4.2), 110)) * 0.5
        x = ((0.65 * np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * 0.26 + breath * 0.14) * env
        return voicefx.apply(x.astype(np.float32), "ghost")
    if name == "stinger":  # sub boom + rising metallic shriek
        n = int(2.4 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        boom = np.sin(2 * np.pi * (55 * np.exp(-2.2 * t) + 28) * t) * np.exp(-1.8 * t) * 0.8
        shriek = np.sin(2 * np.pi * np.cumsum(np.linspace(780, 1450, n)) / SR) * np.exp(-3.2 * t) * 0.25
        return voicefx.apply((boom + shriek).astype(np.float32), "ghost")
    if name == "breath":  # raspy breathing close to the ear
        x = noise(2.8)
        t = np.arange(len(x), dtype=np.float32) / SR
        env = np.sin(np.pi * t / 2.8) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 1.4 * t))
        return voicefx.apply(((_smooth(x, 14) - _smooth(x, 140)) * env * 0.7).astype(np.float32), "ghost")
    if name == "pop":
        t = np.arange(int(0.12 * SR), dtype=np.float32) / SR
        return (np.sin(2 * np.pi * np.cumsum(np.linspace(300, 900, len(t))) / SR) * np.exp(-t * 30) * 0.7).astype(np.float32)
    if name == "bonk":  # wooden club on a head
        n = int(0.35 * SR)
        return ((tone(210, 0.35) + 0.6 * tone(540, 0.35) + 0.3 * tone(890, 0.35)) * _env(n, 1500, 22) * 0.7).astype(np.float32)
    if name == "boing":
        t = np.arange(int(0.6 * SR), dtype=np.float32) / SR
        f = 180 + 120 * np.exp(-t * 3) * np.sin(2 * np.pi * 11 * t) + 60 * t
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5) * 0.6).astype(np.float32)
    if name in ("ding", "chime"):
        return (tone(880, 1.6) + 0.4 * tone(1320, 1.6)) * _env(int(1.6 * SR), 200, 3.0) * 0.35
    if name == "roar":  # prehistoric beast roar (mammoth / sabertooth / dinosaur)
        n = int(1.9 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        growl = np.sin(2 * np.pi * np.cumsum(np.linspace(145, 72, n) + 18 * np.sin(2 * np.pi * 24 * t)) / SR)
        rasp = (_smooth(noise(1.9), 18) - _smooth(noise(1.9), 160)) * 1.4
        env = (1 - np.exp(-t * 24)) * np.exp(-t * 1.5)
        return ((0.65 * growl + 0.55 * rasp) * env * 0.85).astype(np.float32)
    if name == "splash":  # water splash / swimming / river jump
        x = noise(0.95)
        return ((_smooth(x, 8) - _smooth(x, 95)) * _env(len(x), 180, 4.2) * 1.8).astype(np.float32)
    if name == "crunch":  # eating / biting food
        out = np.zeros(int(0.9 * SR), np.float32)
        for at in (0.0, 0.28, 0.56):
            k = (_smooth(noise(0.16), 6) - _smooth(noise(0.16), 45)) * _env(int(0.16 * SR), 800, 26)
            i = int(at * SR)
            out[i:i + len(k)] += k * 1.3
        return out
    if name == "chop":  # stone axe / flint striking wood or rock
        n = int(0.24 * SR)
        return ((0.5 * tone(320, 0.24) + _smooth(noise(0.24), 5)) * _env(n, 2200, 32) * 0.9).astype(np.float32)
    if name == "snore":  # funny caveman snoring
        n = int(1.6 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        inhale = (_smooth(noise(1.6), 22) * (0.5 + 0.5 * np.sin(2 * np.pi * 22 * t))) * np.exp(-((t - 0.45) / 0.28) ** 2)
        whistle = np.sin(2 * np.pi * np.cumsum(np.linspace(520, 660, n)) / SR) * np.exp(-((t - 1.15) / 0.24) ** 2) * 0.25
        return (inhale * 0.9 + whistle).astype(np.float32)
    if name == "bird":  # forest bird chirp
        t = np.arange(int(0.45 * SR), dtype=np.float32) / SR
        f = 1650 + 550 * np.sin(2 * np.pi * 14 * t)
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.45) ** 2 * 0.35).astype(np.float32)
    if name == "wind":  # mountain / winter / autumn wind gust
        x = noise(2.6)
        t = np.arange(len(x), dtype=np.float32) / SR
        return ((_smooth(x, 45) - _smooth(x, 260)) * np.sin(np.pi * t / 2.6) ** 1.5 * 1.4).astype(np.float32)
    if name == "earthquake":  # deep seismic rumble + falling rocks
        x = noise(3.4)
        t = np.arange(len(x), dtype=np.float32) / SR
        rumble = _smooth(x, 320) * 6.0 + 0.45 * np.sin(2 * np.pi * (34 + 6 * np.sin(2 * np.pi * 2.1 * t)) * t)
        return (rumble * np.sin(np.pi * t / 3.4) ** 0.7 * 0.95).astype(np.float32)
    if name == "flood":  # roaring surging flood water
        x = noise(3.2)
        t = np.arange(len(x), dtype=np.float32) / SR
        surge = (_smooth(x, 22) - _smooth(x, 180)) * (0.7 + 0.3 * np.sin(2 * np.pi * 1.4 * t))
        return (surge * np.sin(np.pi * t / 3.2) ** 0.6 * 1.8).astype(np.float32)
    if name == "punch":  # comic fight impact smack
        n = int(0.22 * SR)
        return ((0.7 * tone(135, 0.22) + _smooth(noise(0.22), 6)) * _env(n, 2500, 35) * 0.95).astype(np.float32)
    if name == "hammer":  # rhythmic house-building hammer taps
        out = np.zeros(int(1.2 * SR), np.float32)
        tap = (0.6 * tone(420, 0.14) + _smooth(noise(0.14), 5)) * _env(int(0.14 * SR), 2400, 36)
        for at in (0.0, 0.35, 0.70):
            i = int(at * SR)
            out[i:i + len(tap)] += tap * 0.85
        return out
    raise KeyError(name)


SFX_NAMES = (
    "thunder", "boom", "whoosh", "knock", "heartbeat", "ding", "chime",
    "wail", "stinger", "breath", "pop", "bonk", "boing",
    "roar", "splash", "crunch", "chop", "snore", "bird", "wind",
    "earthquake", "flood", "punch", "hammer",
)

# root Hz, chord ratios, melody Hz, note spacing s, air-noise level
BGM = {
    "cave": (82.41, (1, 1.498), (330, 392, 440, 392, 494), 2.0, 0.0),
    "horror": (73.42, (1, 1.189, 1.498), (587, 698, 659, 554, 440, 523), 4.5, 0.10),
    "mystery": (98.0, (1, 1.189, 1.782), (392, 466, 440, 587, 523), 3.6, 0.04),
    "calm": (130.81, (1, 1.26, 1.498), (523, 659, 784, 659, 587), 2.4, 0.0),
    "romance": (110.0, (1, 1.26, 1.888), (440, 554, 659, 831, 740, 659), 1.8, 0.0),
    "adventure": (146.83, (1, 1.498, 2), (587, 740, 880, 740, 659, 988), 0.9, 0.0),
    "action": (92.50, (1, 1.335, 1.498), (370, 440, 494, 554, 440, 659), 0.55, 0.03),
    "warm": (130.81, (1, 1.26, 1.498), (392, 494, 587, 659, 587, 494), 2.1, 0.0),
    "comedy": (130.81, (1, 1.26, 1.498), (523, 784, 659, 880, 784, 1047), 0.6, 0.0),
}


@lru_cache(maxsize=1)
def _air():
    x = np.random.default_rng(7).normal(0, 1, 11 * SR).astype(np.float32)
    x = _smooth(x, 130)
    f = np.linspace(0, 1, SR, dtype=np.float32)
    x[:SR] = x[:SR] * f + x[-SR:] * (1 - f)  # seamless loop
    return x[:-SR]


def bgm_block(mood, i0, n):
    """Background music samples [i0, i0+n) computed from absolute time (no seams)."""
    if mood == "none":
        return np.zeros(n, np.float32)
    if os.path.isfile(mood):
        x = decode(mood)
        return x[np.arange(i0, i0 + n) % len(x)]
    root, ratios, notes, gap, air = BGM.get(mood, BGM["horror"])
    idx = np.arange(i0, i0 + n, dtype=np.int64)
    t = idx / SR
    mix = sum((0.09 / (k + 1) ** 0.5) * np.sin(2 * np.pi * ((root * r * t) % 1.0)) for k, r in enumerate(ratios))
    mix = (mix * (0.65 + 0.35 * np.sin(2 * np.pi * t / 12.0))).astype(np.float32)
    if mood in ("cave", "action"):  # tribal hand drums (100 BPM cave / 150 BPM intense action!)
        mix *= 0.45
        step = 1.6 if mood == "action" else 2.4
        pat = ((0.0, 70, 0.34), (0.4, 160, 0.16), (0.8, 70, 0.28), (1.2, 190, 0.16), (1.4, 150, 0.12)) if mood == "action" else (
            (0.0, 70, 0.30), (0.9, 150, 0.12), (1.2, 70, 0.22), (1.8, 190, 0.10), (2.1, 150, 0.08)
        )
        for off, freq, level in pat:
            tb = (t - off) % step
            mix += (level * np.sin(2 * np.pi * freq * tb) * np.exp(-tb * 16) * (1 - np.exp(-tb * 600))).astype(np.float32)
    if air:
        a = _air()
        mix += a[idx % len(a)] * air * 1.5
    for k in range(int(max(0, t[0] - 2.4) // gap), int(t[-1] // gap) + 1):
        start = int(k * gap * SR)
        a, b = max(start, i0), min(start + int(2.4 * SR), i0 + n)
        if b > a:
            tb = (np.arange(a, b) - start) / SR
            env = np.exp(-tb * 2.1) * (1 - np.exp(-tb * 90))
            mix[a - i0:b - i0] += (0.06 * env * np.sin(2 * np.pi * notes[k % len(notes)] * tb)).astype(np.float32)
    return mix


def mix(voices, sfx, total, mood, out_wav, bgm_gain=0.45):
    """voices: [(path, start_s, offset_s, length_s|None, style)], sfx: [(name_or_path, start_s, gain)]."""
    n_total = int(round(total * SR))
    raw = out_wav + ".raw.wav"
    block, pad = 20 * SR, SR // 5
    ends = {}  # sample where each voice clip stops, so long videos do not reprocess old clips
    with wave.open(raw, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        for b0 in range(0, n_total, block):
            b1 = min(n_total, b0 + block)
            lo, hi = max(0, b0 - pad), min(n_total, b1 + pad)
            voice = np.zeros(hi - lo, np.float32)
            fx = np.zeros(hi - lo, np.float32)

            def place(buf, data, at):
                a, b = max(at, lo), min(at + len(data), hi)
                if b > a:
                    buf[a - lo:b - lo] += data[a - at:b - at]

            for n, (path, start, off, length, style) in enumerate(voices):
                at = int(round(start * SR))
                if at >= hi or ends.get(n, hi) <= lo:
                    continue
                data = voice_clip(path, off, length, style)
                ends[n] = at + len(data)
                place(voice, data, at)
            for name, start, gain in sfx:
                at = int(round(start * SR))
                if at < hi and at + 30 * SR > lo:
                    data = decode(name) if os.path.isfile(name) else synth_sfx(name)
                    place(fx, data * gain, at)
            env = _smooth(np.abs(voice), int(SR * 0.18))
            duck = 0.95 - 0.62 * np.clip(env / 0.025, 0, 1)
            racing = np.ones(hi - lo, np.float32)  # pull the music back while the heart pounds
            for name, start, _ in sfx:
                if str(name).startswith("heartrace:"):
                    i0, i1 = int(start * SR) - lo, int((start + float(name.split(":")[1])) * SR) - lo
                    racing[max(0, i0):max(0, i1)] = 0.35
            y = voice * 0.92 + fx * 0.6 + bgm_block(mood, lo, hi - lo) * duck * _smooth(racing, SR // 4) * bgm_gain
            y = y[b0 - lo:b1 - lo]
            t = np.arange(b0, b1)
            y *= np.clip((n_total - t) / SR, 0, 1).astype(np.float32)
            pcm = (np.clip(y, -0.98, 0.98) * 32767).astype(np.int16)
            wf.writeframes(np.repeat(pcm, 2).tobytes())
    _loudnorm(raw, out_wav)
    os.remove(raw)
    return out_wav


def _loudnorm(src, dst):
    base = "loudnorm=I=-14:TP=-1.5:LRA=11"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-af", base + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    af = base
    j0, j1 = r.stderr.rfind("{"), r.stderr.rfind("}")
    if j0 >= 0:
        s = json.loads(r.stderr[j0:j1 + 1])
        if "inf" not in s["input_i"]:
            af += (f":linear=true:measured_I={s['input_i']}:measured_TP={s['input_tp']}:measured_LRA={s['input_lra']}"
                   f":measured_thresh={s['input_thresh']}:offset={s['target_offset']}")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", af, "-ar", str(SR), "-c:a", "pcm_s16le", dst], check=True)
