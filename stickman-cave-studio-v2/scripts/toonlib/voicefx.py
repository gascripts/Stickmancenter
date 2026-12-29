"""Studio voice chains (pedalboard). Without pedalboard the voice stays dry."""
import numpy as np

SR = 48000
STYLES = ("narrator", "village", "indoor", "ghost")

try:
    import pedalboard as pb
except ImportError:  # optional: rendering still works
    pb = None


def _board(style):
    comp = lambda th, r, a, rel: pb.Compressor(threshold_db=th, ratio=r, attack_ms=a, release_ms=rel)
    hp = lambda f: pb.HighpassFilter(cutoff_frequency_hz=f)
    rev = lambda room, damp, wet, dry: pb.Reverb(room_size=room, damping=damp, wet_level=wet, dry_level=dry)
    if style == "ghost":
        return pb.Pedalboard([hp(260.0), pb.LowpassFilter(cutoff_frequency_hz=3200.0),
                              pb.Chorus(rate_hz=1.2, depth=0.35, centre_delay_ms=12.0, feedback=0.25, mix=0.45),
                              pb.Delay(delay_seconds=0.32, feedback=0.45, mix=0.35), rev(0.88, 0.35, 0.65, 0.45),
                              pb.Limiter(threshold_db=-2.0)])
    chain = {"narrator": [hp(85.0), comp(-18.0, 3.2, 8.0, 120.0), rev(0.14, 0.65, 0.06, 0.94), pb.Gain(gain_db=2.0)],
             "village": [hp(110.0), comp(-16.0, 2.8, 10.0, 100.0), rev(0.38, 0.55, 0.16, 0.84), pb.Gain(gain_db=2.2)],
             "indoor": [hp(100.0), comp(-16.0, 3.0, 8.0, 100.0), rev(0.28, 0.45, 0.14, 0.86), pb.Gain(gain_db=2.2)]}[style]
    return pb.Pedalboard(chain + [pb.Limiter(threshold_db=-1.5)])


def apply(x, style, tail=None):
    """mono float32 -> processed mono float32, longer by the echo tail."""
    if pb is None:
        return x
    tail = (2.0 if style == "ghost" else 0.4) if tail is None else tail
    y = np.concatenate([x, np.zeros(int(tail * SR), np.float32)])
    return _board(style)(y, SR).astype(np.float32)
