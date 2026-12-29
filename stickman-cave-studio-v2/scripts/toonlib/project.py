"""Storyboard loading, validation, rig-to-image prompt synchronization, timing and render planning."""
import glob
import hashlib
import json
import math
import os
import re

from . import audio, creatures, effects, living, props, scene, stick, voicefx, world

FPS = 30
ENGINE_VERSION = "12"
MARKS = re.compile(r"[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E\s]")


class Project:
    def __init__(self, path, asset_dirs=(), placeholder=False, scale=1.0):
        self.path = os.path.abspath(path)
        root = os.path.dirname(self.path)
        with open(self.path, encoding="utf-8") as f:
            self.sb = json.load(f)
        # Ensure built-in cast presets (ไอ้ทุย, family, tribes) resolve cleanly even if omitted from storyboard
        chars = self.sb.setdefault("characters", {})
        for builtin in ("thui", "hero"):
            if builtin not in chars:
                chars[builtin] = {"rig": {"preset": builtin}, "prompt": stick.describe_rig({"preset": builtin}, builtin)}
        for _, _, s in self.all_shots():
            for a in s.get("actors", []):
                aid = a.get("id")
                if aid and aid not in chars and aid in stick.PRESETS:
                    chars[aid] = {"rig": {"preset": aid}, "prompt": stick.describe_rig({"preset": aid}, aid)}
        # Auto-synchronize character prompts with their exact rig so painted inserts ALWAYS match animated stickmen!
        for cid, c in chars.items():
            if "rig" in c and not c.get("prompt"):
                c["prompt"] = stick.describe_rig(c["rig"], cid)

        self.dirs = [os.path.abspath(d) for d in asset_dirs] + [os.path.join(root, d) for d in self.sb.get("asset_dirs", ["assets"])] + [root]
        self.placeholder, self.scale = placeholder, scale
        self.slug = self.sb.get("slug", "episode")
        self._found = {}

    def find(self, name):
        if not name:
            return None
        if name not in self._found:
            hit = None
            for d in self.dirs:
                p = name if os.path.isabs(name) else os.path.join(d, name)
                if os.path.isfile(p):
                    hit = p
                    break
                m = sorted(glob.glob(os.path.join(d, "**", glob.escape(name)), recursive=True))
                if m:
                    hit = m[-1]
                    break
            self._found[name] = hit
        return self._found[name]

    def library(self):
        """Full illustrations ('images') and plates for actors ('backgrounds')."""
        return {**self.sb.get("backgrounds", {}), **self.sb.get("images", {})}

    def motion_errors(self):
        """Full illustrations and background sets must feel alive with motion."""
        lib, used_inserts, used_bgs = self.library(), {}, {}
        for where, _, s in self.all_shots():
            key = s.get("image", s.get("bg"))
            path = self.find(lib.get(key, {}).get("file"))
            if path and not path.lower().endswith((".mp4", ".mov", ".webm")):
                if not s.get("actors"):
                    used_inserts.setdefault(key, where)
                else:
                    used_bgs.setdefault(key, where)
        unset = [k for k in used_inserts if "motion" not in lib[k]]
        still = [k for k in used_inserts if "motion" in lib[k] and not lib[k]["motion"]]
        dead_bgs = [k for k in used_bgs if not lib[k].get("motion") and k not in world.PLACES]
        err = []
        if self.sb.get("english_sub") and any(s.get("title_card") for _, _, s in self.all_shots()):
            err.append("ห้ามใช้ 'title_card' (เป็นฟอนต์เครื่อง): ใช้ภาพปกโปสเตอร์ที่วาดชื่อเรื่องเป็นซีนแรกแทน")
        if unset:
            err.append(f"{len(unset)} ภาพนิ่ง (images) ยังไม่มี 'motion': เปิดดูทีละภาพแล้วใส่จุดขยับ เช่น {', '.join(unset[:10])}")
        if used_inserts and len(still) > len(used_inserts) / 4:
            err.append(f"{len(still)}/{len(used_inserts)} ภาพใส่ 'motion': [] — ใช้ [] ได้เฉพาะภาพที่ไม่มีอะไรขยับได้จริงๆ")
        if dead_bgs:
            err.append(f"ฉากหลัง {', '.join(dead_bgs[:6])} ยังไม่มี 'motion' สิ่งแวดล้อม (เช่น clouds, tree, grass, water, fire, smoke)")
        return err

    def diversity_warnings(self):
        """Warn if an episode repeats a single background (e.g. only 1 forest or cave_in) too often or consecutively."""
        shots = [s for c in self.sb.get("chapters", []) for s in c.get("shots", [])]
        warns = []
        if len(shots) >= 6:
            counts = {}
            streak, prev_bg, worst_streak, worst_bg = 0, None, 0, ""
            for s in shots:
                bg = s.get("bg")
                if not bg:
                    streak, prev_bg = 0, None
                    continue
                counts[bg] = counts.get(bg, 0) + 1
                streak = streak + 1 if bg == prev_bg else 1
                prev_bg = bg
                if streak > worst_streak:
                    worst_streak, worst_bg = streak, bg
            top_bg, top_n = max(counts.items(), key=lambda kv: kv[1], default=("", 0))
            if top_n / len(shots) > 0.35:
                fam = world.PLACES.get(top_bg, {}).get("family", "forest")
                alts = ", ".join(k for k in world.FAMILIES.get(fam, []) if k != top_bg)[:90]
                warns.append(f"คำเตือน: ใช้ฉาก '{top_bg}' ซ้ำถึง {top_n}/{len(shots)} ซีน — ควรสลับฉากย่อยในหมวดเดียวกัน เช่น {alts}")
            if worst_streak >= 4:
                warns.append(f"คำเตือน: แช่ฉาก '{worst_bg}' ติดกัน {worst_streak} ซีนรวด — ควรเปลี่ยนมุมฉากทุก 1-2 ซีน")
        return warns

    def audio_warnings(self):
        """Warn if any chapter WAV duration severely mismatches Thai text length or produces >6s static shots."""
        warns = []
        for ci, ch in enumerate(self.sb.get("chapters", [])):
            wav = self.find(ch.get("audio"))
            shots = ch.get("shots", [])
            if not wav or not shots:
                continue
            try:
                dur_s = len(audio.decode(wav)) / audio.SR
                chars = sum(self._weight(s) for s in shots)
                cps = chars / max(0.5, dur_s)
                if cps < 5.0 or cps > 18.0:
                    warns.append(f"คำเตือนเสียง chapters[{ci}] ({os.path.basename(wav)}): ความเร็วพูด {cps:.1f} ตัวอักษร/วินาที (ปกติ 8-14) — ตรวจว่าเสียงตรงกับบทครบหรือไม่")
                avg_shot = dur_s / max(1, len(shots))
                if avg_shot > 6.0:
                    warns.append(f"คำเตือนจังหวะ chapters[{ci}]: เฉลี่ย {avg_shot:.1f} วิ/ซีน (ยาวเกิน 6 วิ ภาพจะนิ่งไป ควรแบ่งบีตเพิ่ม)")
            except Exception:
                pass
        return warns

    # ---------- validation ----------
    def all_shots(self):
        for c, ch in enumerate(self.sb.get("chapters", [])):
            for k, shot in enumerate(ch.get("shots", [])):
                yield f"chapters[{c}].shots[{k}]", ch, shot
        for k, shot in enumerate(self.sb.get("shorts", {}).get("shots", [])):
            yield f"shorts.shots[{k}]", self.sb["shorts"], shot

    def _char_desc(self, cid):
        chars = self.sb.get("characters", {})
        c = chars.get(cid, {})
        if "rig" in c:
            rig_txt = stick.describe_rig(c["rig"], cid)
            extra = c.get("prompt", "")
            return rig_txt if (not extra or extra == rig_txt) else f"{rig_txt}; {extra}"
        return c.get("prompt", "")

    def assets(self):
        """-> list of (kind, key, filename, prompt) with exact rig-matched character & season descriptions."""
        out = []
        chars = self.sb.get("characters", {})
        ep_season = self.sb.get("season", "summer")
        # Determine dominant season per background if overridden in shots
        bg_seasons = {}
        for _, ch, s in self.all_shots():
            if s.get("bg"):
                bg_seasons.setdefault(s["bg"], s.get("season") or ch.get("season") or ep_season)

        for key, b in self.sb.get("backgrounds", {}).items():
            sn = b.get("season") or bg_seasons.get(key, ep_season)
            p_txt = world.seasonal_prompt(key, b.get("prompt", ""), sn)
            out.append(("background", key, b.get("file", ""), p_txt))

        for key, b in self.sb.get("images", {}).items():
            refs = b.get("refs", [])
            # Default to protagonist 'thui' (ทุย) if no refs specified and prompt mentions him
            if not refs and any(tok in b.get("prompt", "").lower() for tok in ("thui", "ทุย", "ไอ้ถุย", "hero", "caveman")):
                refs = ["thui"]
            who = "; ".join(self._char_desc(r) for r in refs if r in chars)
            an_txt = "; ".join(creatures.describe_animal(a) for a in b.get("animal_refs", []) if a in creatures.ANIMALS)
            sn = b.get("season") or ep_season
            sn_note = f". Season: {world.SEASON_INFO[sn]['prompt']}" if sn in world.SEASON_INFO and sn != "summer" else ""
            full_p = (
                b.get("prompt", "")
                + (f". EXACT character design (must match animated stickman rig 1:1) — {who}" if who else "")
                + (f". Prehistoric animals — {an_txt}" if an_txt else "")
                + sn_note
            )
            out.append(("illustration", key, b.get("file", ""), full_p))
            for v in ("talk", "blink"):
                if b.get(v):
                    out.append((v, key, b[v].get("file", ""), b.get("file", "")))

        for key, c in chars.items():
            for pose, fn in c.get("poses", {}).items():
                out.append(("character", f"{key}.{pose}", fn, self._char_desc(key)))

        thui_desc = self._char_desc("thui")
        for key, obj in (("thumbnail", self.sb), ("shorts_cover", self.sb.get("shorts", {}))):
            if obj.get("cover"):
                cp = obj.get("cover_prompt", "")
                if cp and "round head" not in cp:
                    cp = f"{cp}. Main character design: {thui_desc}"
                out.append(("cover", key, obj["cover"], cp))
        return out

    def missing(self):
        return [a for a in self.assets() if not self.find(a[2])]

    def validate(self, need_files=True):
        err = []
        bgs, chars = self.library(), self.sb.get("characters", {})
        if not self.sb.get("chapters"):
            err.append("ไม่มี chapters")
        if self.sb.get("season") and self.sb["season"] not in world.SEASONS:
            err.append(f"season '{self.sb['season']}' ไม่รองรับ (เลือก: {', '.join(world.SEASONS)})")
        used = {a.get("id") for _, _, s in self.all_shots() for a in s.get("actors", [])}
        for key, c in chars.items():
            if key in used and "rig" not in c and "idle" not in c.get("poses", {}):
                err.append(f"characters.{key}: ต้องมี rig หรือ pose 'idle'")
        for key, b in bgs.items():
            for m in b.get("motion", []):
                if m.get("type") not in living.MOTIONS:
                    err.append(f"images.{key}: motion type '{m.get('type')}' ไม่รองรับ (เลือก: {', '.join(living.MOTIONS)})")
                elif m["type"] == "flashlight":
                    if len(m.get("source", [])) != 2 or len(m.get("target", [])) != 2:
                        err.append(f"images.{key}: flashlight ต้องมี source [x,y] และ target [x,y]")
                elif len(m.get("area", [])) != 4 and len(m.get("polygon", [])) < 3:
                    err.append(f"images.{key}: {m['type']} ต้องมี area [x,y,w,h] หรือ polygon [[x,y],...]")
            for v in ("talk", "blink"):
                if b.get(v) and (len(b[v].get("area", [])) != 4 or not b[v].get("file")):
                    err.append(f"images.{key}.{v}: ต้องมี file และ area [x,y,w,h]")
            for pr in b.get("props", []):
                if pr.get("kind") not in props.PROPS:
                    err.append(f"backgrounds.{key}: ไม่รู้จัก prop '{pr.get('kind')}' (เลือก: {', '.join(props.PROPS)})")
        for where, ch, s in self.all_shots():
            for v in (s.get("voice"), ch.get("voice")):
                if v and v not in voicefx.STYLES:
                    err.append(f"{where}: voice '{v}' ไม่รองรับ (เลือก: {', '.join(voicefx.STYLES)})")
            if s.get("season") and s["season"] not in world.SEASONS:
                err.append(f"{where}: season '{s['season']}' ไม่รองรับ (เลือก: {', '.join(world.SEASONS)})")
            if s.get("image", s.get("bg")) not in bgs:
                err.append(f"{where}: ไม่รู้จัก image/bg '{s.get('image', s.get('bg'))}'")
            for field, allowed in (("camera", scene.CAMERAS), ("transition", scene.TRANSITIONS), ("grade", (*effects.GRADES, "mono"))):
                if field in s and s[field] and s[field] not in allowed:
                    err.append(f"{where}: {field} '{s[field]}' ไม่รองรับ (เลือก: {', '.join(allowed)})")
            for fx in s.get("fx", []):
                name = fx if isinstance(fx, str) else fx.get("name")
                if name not in effects.EFFECTS:
                    err.append(f"{where}: ไม่รู้จัก fx '{name}' (เลือก: {', '.join(effects.EFFECTS)})")
            for a in s.get("actors", []):
                if a.get("id") not in chars:
                    err.append(f"{where}: ไม่รู้จักตัวละคร '{a.get('id')}'")
                    continue
                for field, allowed in (("mood", stick.MOODS), ("hold", stick.HOLDS), ("mount", creatures.ANIMALS), ("vehicle", props.VEHICLES), ("toy", props.TOYS)):
                    if a.get(field) and a[field] not in allowed:
                        err.append(f"{where}: {a['id']} {field} '{a[field]}' ไม่รองรับ (เลือก: {', '.join(allowed)})")
                if a.get("action", "idle") not in scene.ACTIONS:
                    err.append(f"{where}: action '{a['action']}' ไม่รองรับ")
                for field in ("pose", "then"):
                    if a.get(field) and a[field] not in chars[a["id"]].get("poses", {}):
                        err.append(f"{where}: {a['id']} ไม่มี pose '{a[field]}'")
            for an in s.get("animals", []):
                if an.get("kind") not in creatures.ANIMALS:
                    err.append(f"{where}: ไม่รู้จักสัตว์ '{an.get('kind')}' (เลือก: {', '.join(creatures.ANIMALS)})")
                if an.get("action", "idle") not in (*creatures.ANIMAL_ACTIONS, "enter_left", "enter_right", "exit_left", "exit_right"):
                    err.append(f"{where}: animal action '{an.get('action')}' ไม่รองรับ")
            for pr in s.get("props", []):
                if pr.get("kind") not in props.PROPS:
                    err.append(f"{where}: ไม่รู้จัก prop '{pr.get('kind')}' (เลือก: {', '.join(props.PROPS)})")
            for fx in s.get("sfx", []):
                n = fx["name"] if isinstance(fx, dict) else fx
                if n not in audio.SFX_NAMES and not self.find(n):
                    err.append(f"{where}: ไม่พบ sfx '{n}'")
        if self.sb.get("english_sub"):
            miss = [w for w, _, s in self.all_shots() if s.get("text") and not s.get("en")]
            if miss and need_files is not None:
                err.append(f"english_sub เปิดอยู่ แต่ {len(miss)} ซีนยังไม่มี 'en' (เช่น {', '.join(miss[:3])})")
        if need_files:
            for owner in [*self.sb.get("chapters", []), self.sb.get("shorts", {})]:
                names = [owner.get("audio")] + [s.get("audio") for s in owner.get("shots", [])]
                for n in filter(None, names):
                    if not self.find(n) and not self.placeholder:
                        err.append(f"ไม่พบไฟล์เสียง '{n}'")
            if not self.placeholder:
                err += [f"ไม่พบไฟล์ภาพ '{a[2]}' ({a[0]} {a[1]})" for a in self.missing()]
        return err

    # ---------- pacing ----------
    def pace(self):
        p = self.sb.get("pace", {})
        return float(p.get("min", 2.0)), float(p.get("max", 5.0))

    def pacing_errors(self):
        lo, hi = self.pace()
        err, prev, uses = [], None, {}
        owners = [(f"chapters[{c}]", ch) for c, ch in enumerate(self.sb.get("chapters", []))]
        if self.sb.get("shorts", {}).get("shots"):
            owners.append(("shorts", self.sb["shorts"]))
        for name, owner in owners:
            shots, prev = owner.get("shots", []), None
            if not any(s.get("image") for s in shots):
                continue
            cover = float(owner.get("cover_seconds", 2.8)) if name == "shorts" and owner.get("cover") else 0.0
            durs, _ = self.timeline(owner, shots, cover)
            durs[-1] -= float(owner.get("pause_after", 0.6))
            for k, (s, d) in enumerate(zip(shots, durs)):
                key, where = s.get("image"), f"{name}.shots[{k}]"
                if not key:
                    continue
                if key == prev:
                    err.append(f"{where}: ใช้ภาพ '{key}' ซ้ำกับซีนก่อนหน้า — ต้องเป็นภาพใหม่ตามบท")
                if name != "shorts":
                    uses[key] = uses.get(key, 0) + 1
                if d > hi + 0.05:
                    err.append(f"{where}: ภาพค้าง {d:.1f}s (เกิน {hi:g}s) — แบ่งประโยคเป็น 2 ซีน: {s.get('text', '')[:40]}")
                prev = key
        err += [f"ภาพ '{k}' ถูกใช้ {n} ซีน (ได้ไม่เกิน 2 และห้ามติดกัน)" for k, n in uses.items() if n > 2]
        return err

    # ---------- timing ----------
    def _weight(self, s):
        return float(s.get("weight") or max(6, len(MARKS.sub("", s.get("text", "")))))

    def _estimate(self, s):
        return float(s.get("duration") or max(2.0, self._weight(s) / 11.0))

    def timeline(self, owner, shots, cover_sec=0.0):
        ch_audio = self.find(owner.get("audio"))
        if ch_audio:
            cuts = audio.align_to_pauses(ch_audio, [self._weight(s) for s in shots], offset=cover_sec, min_shot=self.pace()[0])
            durs = [b - a for a, b in zip(cuts, cuts[1:])]
            voices = [(ch_audio, 0.0, 0.0, None, owner.get("voice", "narrator"))]
        else:
            durs, voices, t = [], [], cover_sec
            for s in shots:
                p = self.find(s.get("audio"))
                if p:
                    length = len(audio.decode(p)) / audio.SR
                    d = max(length + float(s.get("pause", 0.25)), float(s.get("duration", 0)))
                    voices.append((p, t, 0.0, length, s.get("voice", owner.get("voice", "narrator"))))
                else:
                    d = self._estimate(s)
                durs.append(d)
                t += d
        durs[-1] += float(owner.get("pause_after", 0.6))
        return durs, voices

    # ---------- planning ----------
    def _job(self, shot, W, H, hud_left, t0_frame, frames, mouth, owner_season=None):
        key = shot.get("image", shot.get("bg"))
        bg = self.library()[key]
        variants = {
            v: {"path": self.find(bg[v]["file"]), "area": bg[v]["area"]} if bg.get(v) and self.find(bg[v]["file"]) else None
            for v in ("talk", "blink")
        }
        actors = []
        for a in shot.get("actors", []):
            c = self.sb["characters"][a["id"]]
            rig = None
            if "rig" in c:
                rig = {**stick.PRESETS.get(c["rig"].get("preset", a["id"]), stick.PRESETS["thui"]), **c["rig"]}
            actors.append({
                **a,
                "_poses": {k: self.find(v) for k, v in c.get("poses", {}).items()},
                "_rig": rig,
                "_height": c.get("height", 0.48 if rig else 0.72),
                "_scale": c.get("pose_scale", {}),
            })
        season = shot.get("season") or owner_season or bg.get("season") or self.sb.get("season", "summer")
        return {
            "W": W, "H": H, "fps": FPS, "frames": frames, "t0": t0_frame / FPS, "mouth": mouth,
            "shot": shot, "bg": self.find(bg.get("file")), "bg_label": key, "actors": actors,
            "motion": bg.get("motion", []),
            "ground_y": bg.get("ground_y"),
            "bg_obstacles": bg.get("obstacles", []),
            "bg_props": bg.get("props", []) if not shot.get("image") else [],
            "season": season,
            **variants,
            "theme": self.sb.get("theme", {}), "hud_left": hud_left, "hud_right": self.sb.get("hud_right", ""),
        }

    def plan(self, which="full"):
        vertical = which == "shorts"
        W, H = ((1080, 1920) if vertical else (1920, 1080))
        W, H = int(W * self.scale) // 2 * 2, int(H * self.scale) // 2 * 2
        jobs, voices, sfx = [], [], []
        t_abs, frame_abs = 0.0, 0
        owners = [self.sb["shorts"]] if vertical else self.sb["chapters"]
        for owner in owners:
            shots = owner["shots"]
            cover_sec = float(owner.get("cover_seconds", 2.8)) if vertical and owner.get("cover") else 0.0
            durs, vs = self.timeline(owner, shots, cover_sec)
            owner_start = t_abs
            owner_season = owner.get("season")
            for p, rel, off, length, style in vs:
                voices.append((p, t_abs + rel, off, length, style))
            if cover_sec:
                frames = int(round(cover_sec * FPS))
                cover_job = self._job({
                    **shots[0], "actors": [], "animals": [], "props": [], "fx": [], "text": "",
                    "camera": "push_in", "camera_amount": 0.35,
                    "title_card": None, "card": None, "grade": None, "transition": "cut", "speaker": None,
                }, W, H, "", 0, frames, [], owner_season)
                cover_job.update(bg=self.find(owner["cover"]), bg_label="shorts_cover", hud_right="", bg_props=[])
                jobs.append(cover_job)
                frame_abs, t_abs = frames, cover_sec
            for k, (shot, d) in enumerate(zip(shots, durs)):
                end = int(round((t_abs + d) * FPS))
                frames = max(1, end - frame_abs)
                if k == 0 and jobs and "transition" not in shot:
                    shot = {**shot, "transition": "fade"}
                mouth = []
                if shot.get("speaker") or any(a.get("action") == "talk" for a in shot.get("actors", [])):
                    src = [v for v in vs if v[0] == self.find(owner.get("audio") or shot.get("audio"))]
                    if src:
                        if owner.get("audio"):
                            mouth = audio.mouth_track(src[0][0], max(0.0, frame_abs / FPS - owner_start), frames / FPS, FPS)
                        else:
                            mouth = audio.mouth_track(self.find(shot["audio"]), 0.0, frames / FPS, FPS)
                    else:
                        # Realistic syllable-like cadence when previewing without WAV audio
                        mouth = [round(max(0.0, math.sin(i * 0.52) * (0.65 + 0.35 * math.sin(i * 0.19))), 2) for i in range(frames)]
                for item in shot.get("sfx", []):
                    it = item if isinstance(item, dict) else {"name": item}
                    name = it["name"] if it["name"] in audio.SFX_NAMES else self.find(it["name"])
                    sfx.append((name, t_abs + float(it.get("at", 0)), float(it.get("gain", 1.0))))
                if shot.get("scare"):
                    sfx.append((f"heartrace:{frames / FPS:.2f}", frame_abs / FPS, 1.5 * float(shot["scare"])))
                label = owner.get("title", "") if not vertical else self.sb.get("title", "")
                jobs.append(self._job(shot, W, H, label, frame_abs, frames, mouth, owner_season))
                frame_abs, t_abs = end, t_abs + d
        return {"jobs": jobs, "voices": voices, "sfx": sfx, "total": frame_abs / FPS, "W": W, "H": H}

    def job_key(self, jobs, i):
        def sig(j):
            files = [j["bg"]] + [p for a in j["actors"] for p in a["_poses"].values()]
            files += [j[v]["path"] for v in ("talk", "blink") if j.get(v)]
            stats = [(p, os.path.getsize(p), int(os.path.getmtime(p))) for p in files if p]
            return json.dumps([j, stats], sort_keys=True, ensure_ascii=False)
        s = ENGINE_VERSION + sig(jobs[i])
        if i and jobs[i]["shot"].get("transition", "cut") in ("dissolve", "wipe_left", "wipe_right", "whip"):
            s += sig(jobs[i - 1])
        return hashlib.sha1(s.encode()).hexdigest()[:16]
