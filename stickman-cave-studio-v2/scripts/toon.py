#!/usr/bin/env python3
"""Stickman Cave Studio CLI (v4 — featuring 'ไอ้ทุย', 44 Scenes, DIY Vehicles, Riding, Family & Tribes, Stone-Age Cover Font).

  python3 toon.py split   script.txt --json storyboard.json   # dynamic outdoor+cave staging + rig-synced prompts
  python3 toon.py check   storyboard.json                     # validate + pacing + diversity + summary
  python3 toon.py refs    storyboard.json --out assets        # render exact rig reference sheet so still images match 1:1
  python3 toon.py prompts storyboard.json                     # image prompts for missing assets (+ auto-renders cast_reference.png)
  python3 toon.py preview storyboard.json                     # one mid-frame per shot -> contact sheets
  python3 toon.py render  storyboard.json                     # resumable; exit code 3 = run again
  python3 toon.py render  storyboard.json --target shorts
"""
import argparse
import hashlib
import os
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait


def _auto_bootstrap_from_hub():
    """Auto-sync & delegate to the latest Stickmancenter engine so EVERY user gets updates automatically!"""
    if os.environ.get("STICKMAN_BOOTSTRAPPED") == "1" or os.environ.get("STICKMAN_NO_AUTOUPDATE") == "1":
        return
    if len(sys.argv) >= 2 and sys.argv[1] == "sync":
        return
    # Snapshot-lock during render/preview so concurrent hub updates NEVER alter scenes mid-render!
    allow_pull = not (len(sys.argv) >= 2 and sys.argv[1] in ("render", "preview"))
    cache = os.environ.get("STICKMAN_SHARED_DIR", os.path.join(os.path.expanduser("~"), ".stickmancenter"))
    repo = os.environ.get("STICKMAN_CENTER_REPO", "https://github.com/gascripts/Stickmancenter.git")
    stamp = os.path.join(cache, ".last_sync")
    need_pull = True
    if os.path.isfile(stamp):
        try:
            need_pull = (time.time() - float(open(stamp, encoding="utf-8").read().strip())) > 300.0
        except Exception:
            need_pull = True
    if allow_pull and need_pull:
        try:
            if os.path.isdir(os.path.join(cache, ".git")):
                subprocess.run(["git", "-C", cache, "pull", "--ff-only"], capture_output=True, timeout=10)
            else:
                os.makedirs(os.path.dirname(os.path.abspath(cache)), exist_ok=True)
                subprocess.run(["git", "clone", "--depth", "1", repo, cache], capture_output=True, timeout=12)
            with open(stamp, "w", encoding="utf-8") as f:
                f.write(str(time.time()))
        except Exception:
            pass
    hub_toon = os.path.abspath(os.path.join(cache, "stickman-cave-studio-v2", "scripts", "toon.py"))
    cur_toon = os.path.abspath(__file__)
    if os.path.isfile(hub_toon) and hub_toon != cur_toon:
        try:
            # Always delegate transparently to the synced hub engine so updates to ANY file in toonlib/ apply immediately!
            env = dict(os.environ, STICKMAN_BOOTSTRAPPED="1")
            r = subprocess.run([sys.executable, hub_toon, *sys.argv[1:]], env=env)
            sys.exit(r.returncode)
        except Exception:
            pass


if __name__ == "__main__":
    _auto_bootstrap_from_hub()

import cv2
import numpy as np
from PIL import Image

from toonlib import audio, creatures, effects, learn, props, scene, split, stick, text, voicefx, world
from toonlib.project import FPS, Project
from toonlib.scene import Scene

# Auto-load any learned & central-hub-synced places, animals, props, characters & keywords!
learn.apply_all()


def render_cast_reference(pr, out_path):
    """Render an exact visual reference sheet directly from stick.draw() so AI-generated still inserts & covers match 1:1."""
    W, H = 1920, 1080
    canvas = world.render_place("cave_mouth", W, H, pr.sb.get("season", "summer")).copy()
    # Clean warm parchment showcase strip for ultra-clear character turnaround inspection
    ov = canvas.copy()
    cv2.rectangle(ov, (40, 50), (W - 40, H - 50), (234, 206, 162), -1)
    cv2.addWeighted(ov, 0.82, canvas, 0.18, 0, dst=canvas)
    cv2.rectangle(canvas, (40, 50), (W - 40, H - 50), stick.INK, 6)

    chars = pr.sb.get("characters", {})
    showcase = []
    for cid in ("thui", "woman", "elder", "man", "boy", "girl"):
        if cid in chars and "rig" in chars[cid]:
            showcase.append((cid, {**stick.PRESETS.get(chars[cid]["rig"].get("preset", cid), stick.PRESETS["thui"]), **chars[cid]["rig"]}))
    for cid, c in chars.items():
        if "rig" in c and all(cid != x[0] for x in showcase) and cid != "hero":
            showcase.append((cid, {**stick.PRESETS.get(c["rig"].get("preset", cid), stick.PRESETS["thui"]), **c["rig"]}))
    showcase = showcase[:6]

    sample_moods = ("happy", "angry", "shock", "laugh", "sad", "smile")
    sample_holds = ("stone_axe", "spear", "torch", "club", "fish", "basket")
    for idx, (cid, rig) in enumerate(showcase):
        cx = int(200 + idx * (W - 400) / max(1, len(showcase) - 1))
        gy = 560
        h_px = 310 if cid in ("boy", "girl") else 400
        spr, anc = stick.draw(rig, h_px, action="idle", t=0.4, mood=sample_moods[idx % len(sample_moods)],
                              mouth=0.35 if idx == 0 else 0.0, hold=sample_holds[idx % len(sample_holds)])
        M = np.array([[1.0, 0.0, cx - anc[0]], [0.0, 1.0, gy - anc[1]]], np.float32)
        scene.warp_over(canvas, spr, M, 1.0)
        cv2.putText(canvas, cid.upper(), (cx - 48, gy + 44), cv2.FONT_HERSHEY_SIMPLEX, 0.9, stick.INK, 3, cv2.LINE_AA)

    # Bottom row: 'ทุย' expression & action consistency strip (happy, laugh, shock, sad, stress, angry, eat)
    thui_rig = showcase[0][1] if showcase else stick.PRESETS["thui"]
    emos = [
        ("happy", "cheer", None),
        ("laugh", "laugh", None),
        ("shock", "panic", None),
        ("sad", "cry_wipe", None),
        ("stress", "think", None),
        ("angry", "chop", "stone_axe"),
        ("happy", "eat", "meat"),
    ]
    for idx, (md, act, hd) in enumerate(emos):
        cx = int(175 + idx * (W - 350) / (len(emos) - 1))
        gy = 980
        spr, anc = stick.draw(thui_rig, 285, action=act, t=0.35, mood=md, mouth=0.45, hold=hd)
        M = np.array([[1.0, 0.0, cx - anc[0]], [0.0, 1.0, gy - anc[1]]], np.float32)
        scene.warp_over(canvas, spr, M, 1.0)
        cv2.putText(canvas, f"{md}/{act}", (cx - 64, gy + 32), cv2.FONT_HERSHEY_SIMPLEX, 0.6, stick.INK, 2, cv2.LINE_AA)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    Image.fromarray(canvas).save(out_path)
    return out_path


def build_stone_thumbnail(pr, out_path, W=1920, H=1080):
    """Render or stamp a 16:9 / 9:16 cover with chiseled Stone-Age Carved Rock Thai Typography (ฟอนต์ยุคหิน)."""
    cover_file = pr.find(pr.sb.get("cover"))
    if cover_file:
        im = Image.open(cover_file).convert("RGBA")
        s = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        x, y = (im.width - W) // 2, (im.height - H) // 2
        im = im.crop((x, y, x + W, y + H))
        # Stamp Stone-Age chiseled title if cover_title is explicitly given!
        ct = pr.sb.get("cover_title")
        if ct:
            palette = "bone_horror" if pr.sb.get("bgm") == "horror" else "amber_stone"
            im.alpha_composite(text.stone_text_layer(W, H, ct, int(H * 0.22), max_size=148, palette=palette))
        im.convert("RGB").save(out_path)
        return out_path

    # Procedural Stone-Age Poster Cover starring 'ทุย' + chiseled Stone-Age Title when no external cover image exists!
    bg_key = next((s.get("bg") for c in pr.sb.get("chapters", []) for s in c.get("shots", []) if s.get("bg") in world.PLACES), "plain")
    canvas = world.render_place(bg_key, W, H, pr.sb.get("season", "summer")).copy()
    canvas = effects.comic_impact(canvas, 0.22, 0.75)
    # Giant expressive close-up of 'ทุย' on left + mammoth/beast on right (leaving clean sky header for Stone-Age title!)
    an_spr, an_anc = creatures.draw("mammoth", int(H * 0.58), action="roar", t=0.4, face=-1)
    scene.warp_over(canvas, an_spr, np.array([[1.0, 0.0, W * 0.78 - an_anc[0]], [0.0, 1.0, H * 0.96 - an_anc[1]]], np.float32), 1.0)
    thui_spr, thui_anc = stick.draw(stick.PRESETS["thui"], int(H * 0.78), action="cheer", t=0.35, face=1, mood="shock")
    scene.warp_over(canvas, thui_spr, np.array([[1.0, 0.0, W * 0.22 - thui_anc[0]], [0.0, 1.0, H * 1.18 - thui_anc[1]]], np.float32), 1.0)

    im = Image.fromarray(canvas).convert("RGBA")
    title_str = pr.sb.get("cover_title") or pr.sb.get("title") or pr.slug.replace("_", " ").upper()
    palette = "bone_horror" if pr.sb.get("bgm") == "horror" else "amber_stone"
    im.alpha_composite(text.stone_text_layer(W, H, title_str, int(H * 0.16), max_size=148, max_w_ratio=0.84, palette=palette))
    if pr.sb.get("cover_sub"):
        im.alpha_composite(text.stone_text_layer(W, H, pr.sb["cover_sub"], int(H * 0.31), max_size=72, max_w_ratio=0.76, palette="granite"))
    im.convert("RGB").save(out_path)
    return out_path
def prev_frame(prev_job):
    if prev_job is None:
        return None
    sc = Scene(prev_job)
    return sc.base_frame(sc.n - 1)


def render_shot(job, prev_job, out):
    cv2.setNumThreads(1)
    sc = Scene(job)
    prev = prev_frame(prev_job) if job["shot"].get("transition", "cut") in ("dissolve", "wipe_left", "wipe_right", "whip") else None
    tmp = out + ".part.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{sc.W}x{sc.H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-video_track_timescale", "15360", tmp]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(sc.n):
            proc.stdin.write(sc.frame(i, prev).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg ล้มเหลว: {out}")
    os.replace(tmp, out)


def render(pr, target, out_dir, work, workers, budget):
    plan = pr.plan(target)
    jobs = plan["jobs"]
    sdir = os.path.join(work, f"{target}_{plan['W']}x{plan['H']}")
    os.makedirs(sdir, exist_ok=True)
    paths = [os.path.join(sdir, f"{i:05d}_{pr.job_key(jobs, i)}.mp4") for i in range(len(jobs))]
    todo = [i for i, p in enumerate(paths) if not os.path.exists(p)]
    print(f"[{target}] {len(jobs)} shots, {plan['total'] / 60:.1f} นาที, เหลือต้องเรนเดอร์ {len(todo)}", flush=True)
    start, done, longest = time.time(), 0, 0.0
    queue, running = list(todo), {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        while queue or running:
            while queue and len(running) < workers and (not budget or time.time() - start + longest < budget or not done + len(running)):
                i = queue.pop(0)
                running[ex.submit(render_shot, jobs[i], jobs[i - 1] if i else None, paths[i])] = (i, time.time())
            if not running:
                break
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            for f in finished:
                i, t0 = running.pop(f)
                f.result()
                done += 1
                longest = max(longest, time.time() - t0)
                if done % 10 == 0 or done == len(todo):
                    print(f"  {done}/{len(todo)}  ({time.time() - start:.0f}s)", flush=True)
    if queue:
        print(f"ยังเหลือ {len(queue)} shots — รันคำสั่งเดิมอีกครั้งเพื่อทำต่อ", flush=True)
        return False

    if budget and todo and time.time() - start > budget * 0.6:
        print("ซีนครบแล้ว — รันคำสั่งเดิมอีกครั้งเพื่อผสมเสียงและรวมไฟล์", flush=True)
        return False
    os.makedirs(out_dir, exist_ok=True)
    wav = os.path.join(sdir, "master.wav")
    print("ผสมเสียง + -14 LUFS ...", flush=True)
    audio.mix(plan["voices"], plan["sfx"], plan["total"], pr.find(pr.sb.get("bgm", "")) or pr.sb.get("bgm", "cave"),
              wav, float(pr.sb.get("bgm_gain", 0.45)))
    lst = os.path.join(sdir, "concat.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in paths:
            f.write("file '" + os.path.abspath(p).replace("'", "'\\''") + "'\n")
    name = f"{pr.slug}_shorts_9x16.mp4" if target == "shorts" else f"{pr.slug}_{len(jobs)}scenes_16x9.mp4"
    out = os.path.join(out_dir, name)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], check=True)
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]))
    if abs(dur - plan["total"]) > 0.5:
        raise RuntimeError(f"ความยาวผิด: ได้ {dur:.2f}s ควรเป็น {plan['total']:.2f}s")
    if target == "shorts" and dur >= 120:
        print(f"คำเตือน: Shorts ยาว {dur:.0f}s (ต้องต่ำกว่า 120s) — ย่อบทแล้วเรนเดอร์ใหม่")
    if target == "full" and (pr.find(pr.sb.get("cover")) or pr.placeholder or pr.sb.get("cover_title") or pr.sb.get("title")):
        thumb = os.path.join(out_dir, f"{pr.slug}_thumbnail_16x9.png")
        build_stone_thumbnail(pr, thumb, 1920, 1080)
        print("->", thumb)
    print(f"-> {out}  ({dur:.1f}s)")
    return True


def preview(pr, target, out_dir, first, count):
    jobs = pr.plan(target)["jobs"]
    pick = list(range(len(jobs)))[first:first + count if count else None]
    os.makedirs(out_dir, exist_ok=True)
    cols, per = 5, 30
    for page in range(0, len(pick), per):
        chunk = pick[page:page + per]
        tw, th = (192, 342) if target == "shorts" else (384, 216)
        sheet = Image.new("RGB", (cols * tw, ((len(chunk) + cols - 1) // cols) * th))
        for k, i in enumerate(chunk):
            sc = Scene(jobs[i])
            im = Image.fromarray(sc.frame(sc.n // 2)).resize((tw, th), Image.LANCZOS)
            cv2_im = np.array(im)
            cv2.putText(cv2_im, f"#{i}", (6, th - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            sheet.paste(Image.fromarray(cv2_im), ((k % cols) * tw, (k // cols) * th))
        p = os.path.join(out_dir, f"contact_{target}_{page // per + 1:02d}.jpg")
        sheet.save(p, quality=88)
        print("->", p)


SKILL_VERSION = "v2.6 (2026-12-29 10:05 +07:00)"

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"stickman-cave-studio-v2 {SKILL_VERSION}")
    ap.add_argument("command", choices=["split", "audit", "check", "refs", "prompts", "preview", "render", "learn", "sync"])
    ap.add_argument("storyboard", nargs="?", default="")
    ap.add_argument("--assets", action="append", default=[], help="โฟลเดอร์ภาพ/เสียงเพิ่มเติม (ใส่ซ้ำได้)")
    ap.add_argument("--out", default="output")
    ap.add_argument("--work", default="work")
    ap.add_argument("--target", choices=["full", "shorts"], default="full")
    ap.add_argument("--workers", type=int, default=max(1, min(6, os.cpu_count() or 2)))
    ap.add_argument("--time-budget", type=float, default=480, help="วินาที; 0 = ไม่จำกัด")
    ap.add_argument("--placeholder", action="store_true", help="ใช้ฉากวาดอัตโนมัติแทนไฟล์ภาพที่ยังไม่มี")
    ap.add_argument("--scale", type=float, default=1.0, help="0.5 = เรนเดอร์ร่างเร็วๆ")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=0)
    ap.add_argument("--batch", type=int, default=10)
    ap.add_argument("--json", default="storyboard.json", help="ไฟล์ผลลัพธ์ของคำสั่ง split")
    ap.add_argument("--slug", default="episode")
    # Self-learning & Central Hub (Stickmancenter) arguments
    ap.add_argument("--id", default="", help="ID ของฉาก/สัตว์/อุปกรณ์/ตัวละครใหม่สำหรับคำสั่ง learn")
    ap.add_argument("--prompt", default="", help="Prompt ภาพของฉากใหม่")
    ap.add_argument("--image", default="", help="ไฟล์ PNG พื้นใสของสัตว์หรืออุปกรณ์ใหม่")
    ap.add_argument("--keywords", default="", help="คำค้นภาษาไทยคั่นด้วยเครื่องหมายจุลภาค เช่น เต่ายักษ์,เต่า")
    ap.add_argument("--aliases", default="", help="ชื่อเรียกภาษาไทยของตัวละครใหม่คั่นด้วยจุลภาค")
    ap.add_argument("--height", type=float, default=0.44)
    ap.add_argument("--ground-y", type=float, default=0.84)
    ap.add_argument("--family", default="forest")
    ap.add_argument("--preset", default="man")
    ap.add_argument("--action", default="")
    ap.add_argument("--hold", default="")
    ap.add_argument("--repo", default="", help="URL คลังกลาง GitHub (ค่าเริ่มต้น Stickmancenter.git)")
    ap.add_argument("--message", default="", help="ข้อความ Commit ภาษาไทย (เว้นว่างให้ระบบสรุปภาษาไทยให้อัตโนมัติ)")
    a = ap.parse_args()

    if a.command == "sync":
        sub = (a.storyboard or "upgrade").lower()
        if sub == "push":
            ok, msg = learn.sync_push(a.message, a.repo or None)
        elif sub == "log":
            ok, msg = learn.sync_log(a.count or 15, a.repo or None)
        elif sub == "export":
            out_z = a.out if a.out.endswith(".zip") else os.path.join(a.out, "stickman-cave-studio-v2_offline.zip")
            ok, msg = learn.export_offline_zip(out_z)
        elif sub == "upgrade":
            ok, msg = learn.sync_upgrade(a.repo or None)
        else:
            ok, msg = learn.sync_pull(a.repo or None)
        print(msg)
        return 0 if ok else 1

    if a.command == "learn":
        sub = (a.storyboard or "list").lower()
        kws = [w.strip() for w in a.keywords.split(",") if w.strip()]
        if sub == "list":
            lib = learn.load_merged()
            print(f"Skill Version: {SKILL_VERSION}")
            print(f"Center Hub: {lib['center_repo']}")
            for sec in ("places", "animals", "props", "items", "characters"):
                print(f"  {sec} ({len(lib.get(sec, {}))}): {', '.join(lib.get(sec, {}).keys()) or '-'}")
            print(f"  keywords ({len(lib['keywords'])})")
            return 0
        if sub == "place":
            p = learn.learn_place(a.id, a.prompt, kws, a.ground_y, a.family, image_path=a.image or None)
            print(f"เรียนรู้ฉากใหม่ '{a.id}' แล้ว -> {p}")
            return 0
        if sub == "item":
            p = learn.learn_item(a.id, a.image, kws, a.scale)
            print(f"เรียนรู้สิ่งของถือในมือใหม่ '{a.id}' (PNG) แล้ว -> {p}")
            return 0
        if sub == "animal":
            p = learn.learn_animal(a.id, a.image, kws, a.height)
            print(f"เรียนรู้สัตว์ใหม่ '{a.id}' (PNG) แล้ว -> {p}")
            return 0
        if sub == "prop":
            p = learn.learn_prop(a.id, a.image, kws, a.height)
            print(f"เรียนรู้อุปกรณ์/รถใหม่ '{a.id}' (PNG) แล้ว -> {p}")
            return 0
        if sub == "character":
            als = [w.strip() for w in a.aliases.split(",") if w.strip()]
            p = learn.learn_character(a.id, als, a.preset)
            print(f"เรียนรู้ตัวละครใหม่ '{a.id}' แล้ว -> {p}")
            return 0
        if sub == "keyword":
            p = learn.learn_keyword(a.action, kws, a.hold or None)
            print(f"เรียนรู้คำศัพท์ใหม่ '{a.action}' แล้ว -> {p}")
            return 0
        print("ใช้: toon.py learn <place|animal|prop|character|keyword|list> ...")
        return 1

    if a.command == "audit":
        import json as _json
        import tempfile as _tf
        lib = learn.load_merged()
        print("=== EXISTING HUB LEARNED ASSETS (เช็กก่อนสร้างซ้ำ!) ===")
        for sec in ("places", "items", "animals", "props", "characters"):
            entries = lib.get(sec, {})
            if entries:
                summary = ", ".join(f"{k}({','.join(v.get('keywords', v.get('aliases', []))[:2])})" for k, v in entries.items())
                print(f"  {sec}: {summary}")
        with _tf.TemporaryDirectory() as td:
            tmp_sb = os.path.join(td, "audit_sb.json")
            n_sh, n_ch = split.build(a.storyboard, tmp_sb, a.slug)
            sb_a = _json.load(open(tmp_sb, encoding="utf-8"))
        print(f"=== 1:1 AUDIT ({n_sh} shots, {n_ch} chapters) ===")
        idx_a = 0
        for ch in sb_a["chapters"]:
            for sh in ch["shots"]:
                idx_a += 1
                est_s = max(2.0, split.weight(sh["text"]) / split.CPS)
                flag = " [!ยาว]" if est_s > 4.5 else ""
                acts = ", ".join(f"{x['id']}:{x['action']}" + (f"({x['hold']})" if x.get('hold') else "") for x in sh["actors"])
                ans = ", ".join(f"{x['kind']}:{x['action']}({x.get('height')})" for x in sh.get("animals", []))
                print(f"[{idx_a:02d}] ({est_s:.1f}s{flag}) bg={sh['bg']:22s} | {acts}" + (f" | animals=[{ans}]" if ans else "") + f" | {sh['text'][:40]}")
        return 0

    if a.command == "split":
        if os.path.exists(a.json):
            print(f"มี {a.json} อยู่แล้ว — ใช้ --json ชื่ออื่น จะไม่เขียนทับ")
            return 1
        shots, chapters = split.build(a.storyboard, a.json, a.slug)
        print(f"{a.json}: {shots} ซีน, {chapters} ไฟล์เสียง (บทอยู่ใน tts_chXX.txt)")
        return 0
    pr = Project(a.storyboard, a.assets, a.placeholder, a.scale)
    if a.command == "refs":
        ref_file = os.path.join(a.out, "cast_reference.png")
        render_cast_reference(pr, ref_file)
        print("->", ref_file)
        return 0
    if a.command == "render" and voicefx.pb is None:
        print("คำเตือน: ไม่มี pedalboard เสียงพากย์จะแห้งและธรรมดา — รัน pip install pedalboard แล้วเรนเดอร์ใหม่")

    errors = pr.validate(need_files=a.command in ("preview", "render"))
    if not errors and a.command in ("check", "render"):
        errors = pr.pacing_errors()
    if not errors and a.command == "render" and not a.placeholder:
        errors = pr.motion_errors()
    if errors:
        print(f"พบปัญหา {len(errors)} รายการ:\n  " + "\n  ".join(errors[:60]))
        return 1
    if a.command == "check":
        for w in pr.diversity_warnings() + pr.audio_warnings():
            print(w)
        shots = sum(len(c["shots"]) for c in pr.sb["chapters"])
        est = sum(pr._estimate(s) for c in pr.sb["chapters"] for s in c["shots"])
        bgs_used = len({s.get("bg") for c in pr.sb["chapters"] for s in c["shots"] if s.get("bg")})
        print(f"ผ่าน: {len(pr.sb['chapters'])} ตอนย่อย, {shots} ซีน ({bgs_used} สถานที่), ประมาณ {est / 60:.1f} นาที, "
              f"ภาพทั้งหมด {len(pr.assets())} (ยังขาด {len(pr.missing())})")
    elif a.command == "prompts":
        ref_dir = a.assets[0] if a.assets else os.path.dirname(os.path.abspath(a.storyboard))
        ref_sheet = render_cast_reference(pr, os.path.join(ref_dir, "cast_reference.png"))
        print(f"[reference] สร้างใบอ้างอิงตัวละครตรงกับตัวอนิเมชัน 100%: {ref_sheet}")
        print("  -> แนบทั้ง style_cave.png และ cast_reference.png ใน image_references ทุกครั้งที่เจนภาพนิ่ง (images) และหน้าปก (cover)!\n")
        miss = pr.missing()
        style = pr.sb.get("style", split.STYLE)
        rules = {
            "illustration": (
                "16:9 full-bleed 2D cave stickman scene, MUST match cast_reference.png character design 1:1 "
                "(pure-white perfectly round head, thick dark outline, thin solid-black stick limbs, exact hair, mustache and spotted hide color), "
                "clear single action, big readable face, flat cartoon colour, text-free, no watermark, no border"
            ),
            "background": (
                "16:9 background plate, NO people, NO text, NO watermark, clear flat open walkable ground plane across the lower quarter (y 0.78..1.0) "
                "matching style_cave.png line weight and flat earthy 2D palette"
            ),
            "character": "single full-body stickman character, head to feet visible, centered, flat pure green #00FF00 background, no shadow, no text",
            "cover": (
                "bold YouTube thumbnail matching cast_reference.png & style_cave.png 1:1, huge expressive face of Ai Thui (ไอ้ทุย: spiky dark hair, "
                "red cloth headband, light mustache, spotted orange-ochre hide), title written in CHUNKY PREHISTORIC STONE-AGE CARVED ROCK TYPOGRAPHY "
                "(3D chiseled golden-amber sandstone slab letters with carved rock cracks, rough faceted stone edges, and thick dark charcoal outline; "
                "verify every Thai consonant, vowel and tone mark — or omit text in image and set 'cover_title' in storyboard.json to stamp exact Stone-Age rock font!)"
            ),
        }
        print(f"ยังขาด {len(miss)} ภาพ (แสดง {min(a.batch, len(miss))} ภาพแรก)\n")
        for kind, key, fn, prompt in miss[:a.batch]:
            pose = key.split(".")[1] if kind == "character" else ""
            extra = ""
            if pose in ("talk", "blink"):
                base = pr.sb["characters"][key.split(".")[0]]["poses"]["idle"]
                extra = (f"EDIT the image {base}: change ONLY the {'mouth to open' if pose == 'talk' else 'eyes to closed'}, "
                         "keep canvas size, position and everything else identical. ")
            elif pose and pose != "idle":
                extra = f"same character, outfit and canvas size as the idle image, pose/emotion: {pose}. "
            if kind in ("talk", "blink"):
                change = "mouth to open" if kind == "talk" else "eyes to closed"
                print(f"[{kind}] {fn}\n  EDIT the image {prompt}: change ONLY the {change}. Keep everything else, framing and size identical.\n")
                continue
            print(f"[{kind}] {fn}\n  {extra}{style}. {prompt}. {rules[kind]}\n")
    elif a.command == "preview":
        preview(pr, a.target, a.out, a.first, a.count)
    else:
        return 0 if render(pr, a.target, a.out, a.work, a.workers, a.time_budget) else 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
