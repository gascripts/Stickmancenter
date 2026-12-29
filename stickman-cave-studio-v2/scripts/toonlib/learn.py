"""Self-Learning & Central Shared Hub Engine (toonlib/learn.py).
Allows Stickman Cave Studio to:
  1. Create & register NEW places, animals (custom PNG sprites), props/vehicles (custom PNG sprites),
     characters (custom rigs & Thai aliases), and Thai keywords BEFORE rendering.
  2. Persist learned assets into custom_library.json (project-local, skill-dir, or shared central hub).
  3. Sync with the Central GitHub Hub (https://github.com/gascripts/Stickmancenter.git) via `toon.py sync pull/push`
     so multiple users share a continuously growing prehistoric asset database!
"""
import json
import os
import shutil
import subprocess
import time

import cv2
import numpy as np
from PIL import Image

DEFAULT_CENTER_REPO = "https://github.com/gascripts/Stickmancenter.git"
SKILL_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_CACHE_DIR = os.path.join(os.path.expanduser("~"), ".stickmancenter")

EMPTY_LIBRARY = {
    "center_repo": DEFAULT_CENTER_REPO,
    "places": {},
    "animals": {},
    "props": {},
    "items": {},
    "characters": {},
    "keywords": [],
}


def _center_repo():
    return os.environ.get("STICKMAN_CENTER_REPO", DEFAULT_CENTER_REPO)


def _shared_dir():
    return os.environ.get("STICKMAN_SHARED_DIR", DEFAULT_CACHE_DIR)


def _library_roots():
    """Return ordered list of roots to load custom_library.json from (lowest -> highest priority)."""
    roots = [SKILL_ROOT]
    sdir = _shared_dir()
    if sdir and os.path.abspath(sdir) != SKILL_ROOT and os.path.isdir(sdir):
        roots.append(os.path.abspath(sdir))
    cwd = os.path.abspath(os.getcwd())
    if cwd not in roots:
        roots.append(cwd)
    return roots


def _writable_root():
    """Prefer SKILL_ROOT if writable (local install), else fall back to current working directory (read-only cloud sandbox)."""
    probe = os.path.join(SKILL_ROOT, ".write_probe")
    try:
        with open(probe, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(probe)
        return SKILL_ROOT
    except OSError:
        return os.path.abspath(os.getcwd())


def _load_json(path):
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _save_json(path, data):
    """Atomic JSON write (.tmp -> os.replace) so concurrent reads/writes NEVER corrupt custom_library.json!"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _resolve_asset(root, rel_path):
    if not rel_path:
        return None
    if os.path.isabs(rel_path) and os.path.isfile(rel_path):
        return rel_path
    cand = os.path.join(root, rel_path)
    return cand if os.path.isfile(cand) else None


def load_merged():
    """Load and merge custom_library.json across skill, shared central cache, and current project."""
    merged = {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v)
              for k, v in EMPTY_LIBRARY.items()}
    for root in _library_roots():
        data = _load_json(os.path.join(root, "custom_library.json"))
        if not data:
            continue
        if data.get("center_repo"):
            merged["center_repo"] = data["center_repo"]
        for sec in ("places", "animals", "props", "items", "characters"):
            for k, item in (data.get(sec) or {}).items():
                entry = dict(item)
                if "image" in entry:
                    resolved = _resolve_asset(root, entry["image"])
                    if resolved:
                        entry["_image_abs"] = resolved
                merged[sec][k] = entry
        for kw in (data.get("keywords") or []):
            if kw not in merged["keywords"]:
                merged["keywords"].append(kw)
    return merged


def load_custom_png(image_path, height_px, flip=False, bob_y=0.0):
    """Load any user/AI-generated PNG (transparent or green-screen) into a premultiplied RGBA sprite anchored at bottom-center."""
    im = Image.open(image_path).convert("RGBA")
    arr = np.array(im)
    # Auto-key pure green background if opaque green screen was generated
    if int(arr[:, :, 3].min()) == 255:
        g_mask = (arr[:, :, 1] > 180) & (arr[:, :, 0] < 110) & (arr[:, :, 2] < 110)
        if g_mask.mean() > 0.15:
            arr[g_mask, 3] = 0
    # Trim empty transparent margins
    ys, xs = np.where(arr[:, :, 3] > 12)
    if len(xs) > 0 and len(ys) > 0:
        arr = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if flip:
        arr = arr[:, ::-1].copy()
    h0, w0 = arr.shape[:2]
    target_h = max(8, int(round(height_px)))
    target_w = max(8, int(round(w0 * target_h / max(1, h0))))
    resized = cv2.resize(arr, (target_w, target_h), interpolation=cv2.INTER_AREA)
    # Premultiply RGB by alpha for scene.warp_over()
    out = resized.astype(np.float32)
    alpha = out[:, :, 3:4] / 255.0
    out[:, :, :3] *= alpha
    sprite = np.clip(out, 0, 255).astype(np.uint8)
    anchor = (target_w / 2.0, target_h - 4.0 + bob_y)
    return sprite, anchor


def apply_all():
    """Inject all learned places, animals, props, characters, and Thai keywords into the live engine."""
    from . import creatures, props, split, stick, world

    lib = load_merged()

    # 1. Places
    for pid, p in lib["places"].items():
        fam = p.get("family", "forest")
        world.PLACES[pid] = {
            "family": fam,
            "prompt": p.get("prompt", f"prehistoric {pid} landscape, flat 2D cave cartoon"),
            "ground_y": float(p.get("ground_y", 0.84)),
            "walk_x": p.get("walk_x", [0.14, 0.86]),
            "motion": p.get("motion", [{"type": "clouds", "area": [0.0, 0.0, 1.0, 0.25], "amount": 0.45}]),
            "obstacles": p.get("obstacles", []),
            "props": p.get("props", []),
            "cg_fx": p.get("cg_fx", []),
            "indoor": bool(p.get("indoor", False)),
        }
        if fam in world.FAMILIES and pid not in world.FAMILIES[fam]:
            world.FAMILIES[fam].append(pid)
        if p.get("_image_abs"):
            world.CUSTOM_PLACE_IMAGES[pid] = p["_image_abs"]
        kws = tuple(p.get("keywords") or [])
        if kws:
            entry = (kws, pid)
            if entry not in split.EXACT_PLACE_KEYWORDS:
                split.EXACT_PLACE_KEYWORDS = (entry,) + tuple(split.EXACT_PLACE_KEYWORDS)

    # 2. Custom Animals (with PNG sprites!)
    for aid, a in lib["animals"].items():
        if aid not in creatures.ANIMALS:
            creatures.ANIMALS = tuple(creatures.ANIMALS) + (aid,)
        creatures.DEFAULT_HEIGHT[aid] = float(a.get("height", 0.44))
        creatures.WIDTH_RATIO[aid] = float(a.get("width_ratio", 1.15))
        if a.get("flyer") and aid not in creatures.FLYING:
            creatures.FLYING = tuple(creatures.FLYING) + (aid,)
        if a.get("mount_seat_h") is not None:
            creatures.MOUNT_SEAT_H[aid] = float(a["mount_seat_h"])
        if a.get("_image_abs"):
            creatures.CUSTOM_SPRITES[aid] = a["_image_abs"]
        kws = tuple(a.get("keywords") or [])
        if kws:
            entry = (kws, aid)
            if entry not in split.ANIMAL_KEYWORDS:
                split.ANIMAL_KEYWORDS = (entry,) + tuple(split.ANIMAL_KEYWORDS)

    # 3. Custom Props / Vehicles (with PNG sprites!)
    for pid, p in lib["props"].items():
        if pid not in props.PROPS:
            props.PROPS = tuple(props.PROPS) + (pid,)
        props.PROP_META[pid] = (
            float(p.get("height", 0.30)),
            float(p.get("rx", 0.075)),
            float(p.get("ry", 0.045)),
            bool(p.get("passable", True)),
        )
        if p.get("vehicle_seat_h") is not None:
            if pid not in props.VEHICLES:
                props.VEHICLES = tuple(props.VEHICLES) + (pid,)
            props.VEHICLE_SEAT_H[pid] = float(p["vehicle_seat_h"])
        if p.get("_image_abs"):
            props.CUSTOM_SPRITES[pid] = p["_image_abs"]

    # 3b. Custom Held Items (PNG sprites held directly in character hands!)
    split.CUSTOM_HOLD_KEYWORDS = []
    for iid, it in lib.get("items", {}).items():
        if iid not in stick.HOLDS:
            stick.HOLDS = tuple(stick.HOLDS) + (iid,)
        if it.get("_image_abs"):
            stick.CUSTOM_HOLD_SPRITES[iid] = (it["_image_abs"], float(it.get("scale", 1.0)))
        kws = [w for w in (it.get("keywords") or []) if w]
        if kws:
            split.CUSTOM_HOLD_KEYWORDS.append((tuple(kws), iid))

    # 4. Custom Characters
    for cid, c in lib["characters"].items():
        base = dict(stick.PRESETS.get(c.get("preset", "man"), stick.PRESETS["man"]))
        for rk in ("hair", "hair_color", "headband", "hide", "beard", "mustache", "bone", "necklace", "feathers", "horn_hat", "leaf_crown", "warpaint"):
            if rk in c and c[rk] is not None:
                base[rk] = c[rk]
        stick.PRESETS[cid] = base
        if cid not in split.ROLES:
            split.ROLES[cid] = (c.get("voice", "Enceladus"), "village", c.get("direction", f"ตัวละครยุคหิน {cid}"))
        aliases = [al for al in (c.get("aliases") or []) if al]
        for al in aliases:
            split.ROLE_ALIASES[al] = cid
        if aliases:
            entry = (tuple(aliases), cid)
            if entry not in split.MENTIONED_CAST:
                split.MENTIONED_CAST = (entry,) + tuple(split.MENTIONED_CAST)

    # 5. Custom Thai Action/Hold Keywords
    split.CUSTOM_ACTION_KEYWORDS = list(lib.get("keywords") or [])
    return lib


def _open_target_library(target_root=None):
    root = target_root or _writable_root()
    path = os.path.join(root, "custom_library.json")
    data = _load_json(path) or {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v)
                                for k, v in EMPTY_LIBRARY.items()}
    return root, path, data


def _copy_asset(src_path, root, subfolder, asset_id):
    """Auto-optimize & compress learned images before storing in custom_assets/ to prevent GitHub repo bloat!"""
    if subfolder == "places":
        rel = f"custom_assets/places/{asset_id}.jpg"
        dst = os.path.join(root, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        im = Image.open(src_path).convert("RGB")
        if im.width > 1920 or im.height > 1080:
            im.thumbnail((1920, 1080), Image.LANCZOS)
        im.save(dst, format="JPEG", quality=86, optimize=True)
        return rel

    # Animals, props, held items: auto-key pure green screen, trim margins, cap height at 512px, save optimized RGBA PNG!
    rel = f"custom_assets/{subfolder}/{asset_id}.png"
    dst = os.path.join(root, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im = Image.open(src_path).convert("RGBA")
    arr = np.array(im)
    if int(arr[:, :, 3].min()) == 255:
        g_mask = (arr[:, :, 1] > 180) & (arr[:, :, 0] < 110) & (arr[:, :, 2] < 110)
        if g_mask.mean() > 0.15:
            arr[g_mask, 3] = 0
    ys, xs = np.where(arr[:, :, 3] > 12)
    if len(xs) > 0 and len(ys) > 0:
        arr = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    im_clean = Image.fromarray(arr, mode="RGBA")
    if im_clean.height > 512 or im_clean.width > 512:
        im_clean.thumbnail((512, 512), Image.LANCZOS)
    im_clean.save(dst, format="PNG", optimize=True)
    return rel


def _current_user():
    """Identify the creator cleanly: STICKMAN_USER env -> git config user.name -> OS username -> StickmanHub."""
    if os.environ.get("STICKMAN_USER"):
        return os.environ["STICKMAN_USER"].strip()
    try:
        r = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True, timeout=3)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    return os.environ.get("USERNAME") or os.environ.get("USER") or "StickmanHub"


def _unique_id(section_dict, raw_id, allow_overwrite=False):
    """Never overwrite another user's learned asset: auto-version to <id>_v2, <id>_v3 if already taken!"""
    if allow_overwrite or raw_id not in section_dict:
        return raw_id, (raw_id not in section_dict)
    ver = 2
    while f"{raw_id}_v{ver}" in section_dict:
        ver += 1
    return f"{raw_id}_v{ver}", False


def learn_place(pid, prompt, keywords=(), ground_y=0.84, family="forest", indoor=False, image_path=None, target_root=None):
    root, path, data = _open_target_library(target_root)
    merged = load_merged()["places"]
    final_id, is_default = _unique_id({**merged, **data["places"]}, pid)
    entry = {
        "prompt": prompt,
        "keywords": [k.strip() for k in keywords if k.strip()],
        "ground_y": float(ground_y),
        "family": family,
        "indoor": bool(indoor),
        "default": is_default,
        "created_by": _current_user(),
        "created_at": int(time.time()),
    }
    if image_path and os.path.isfile(image_path):
        entry["image"] = _copy_asset(image_path, root, "places", final_id)
    data["places"][final_id] = entry
    _save_json(path, data)
    apply_all()
    return f"{path} (id={final_id})"


def learn_item(iid, image_path, keywords=(), scale=1.0, target_root=None):
    """Register a custom PNG held item (e.g. 'ค้อนฟ้าผ่า') so characters can hold & swing it in their hand!"""
    root, path, data = _open_target_library(target_root)
    data.setdefault("items", {})
    merged = load_merged().get("items", {})
    final_id, is_default = _unique_id({**merged, **data["items"]}, iid)
    rel = _copy_asset(image_path, root, "items", final_id)
    data["items"][final_id] = {
        "image": rel,
        "keywords": [k.strip() for k in keywords if k.strip()],
        "scale": float(scale),
        "default": is_default,
        "created_by": _current_user(),
        "created_at": int(time.time()),
    }
    _save_json(path, data)
    apply_all()
    return f"{path} (id={final_id})"


def learn_animal(aid, image_path, keywords=(), height=0.46, width_ratio=1.15, flyer=False, mount_seat_h=None, target_root=None):
    root, path, data = _open_target_library(target_root)
    merged = load_merged()["animals"]
    final_id, is_default = _unique_id({**merged, **data["animals"]}, aid)
    rel = _copy_asset(image_path, root, "animals", final_id)
    entry = {
        "image": rel,
        "keywords": [k.strip() for k in keywords if k.strip()],
        "height": float(height),
        "width_ratio": float(width_ratio),
        "flyer": bool(flyer),
        "default": is_default,
        "created_by": _current_user(),
        "created_at": int(time.time()),
    }
    if mount_seat_h is not None:
        entry["mount_seat_h"] = float(mount_seat_h)
    data["animals"][final_id] = entry
    _save_json(path, data)
    apply_all()
    return f"{path} (id={final_id})"


def learn_prop(pid, image_path, keywords=(), height=0.30, rx=0.075, ry=0.045, passable=True, vehicle_seat_h=None, target_root=None):
    root, path, data = _open_target_library(target_root)
    merged = load_merged()["props"]
    final_id, is_default = _unique_id({**merged, **data["props"]}, pid)
    rel = _copy_asset(image_path, root, "props", final_id)
    entry = {
        "image": rel,
        "keywords": [k.strip() for k in keywords if k.strip()],
        "height": float(height),
        "rx": float(rx),
        "ry": float(ry),
        "passable": bool(passable),
        "default": is_default,
        "created_by": _current_user(),
        "created_at": int(time.time()),
    }
    if vehicle_seat_h is not None:
        entry["vehicle_seat_h"] = float(vehicle_seat_h)
    data["props"][final_id] = entry
    _save_json(path, data)
    apply_all()
    return f"{path} (id={final_id})"


def learn_character(cid, aliases=(), preset="man", hide=None, hair=None, headband=None, feathers=False, target_root=None):
    root, path, data = _open_target_library(target_root)
    merged = load_merged()["characters"]
    final_id, is_default = _unique_id({**merged, **data["characters"]}, cid)
    entry = {
        "preset": preset,
        "aliases": [a.strip() for a in aliases if a.strip()],
        "default": is_default,
        "created_by": _current_user(),
        "created_at": int(time.time()),
    }
    if hide:
        entry["hide"] = [int(x) for x in hide]
    if hair:
        entry["hair"] = hair
    if headband:
        entry["headband"] = [int(x) for x in headband]
    if feathers:
        entry["feathers"] = True
    data["characters"][final_id] = entry
    _save_json(path, data)
    apply_all()
    return f"{path} (id={final_id})"


def learn_keyword(action, words, hold=None, target_root=None):
    root, path, data = _open_target_library(target_root)
    entry = {"action": action, "words": [w.strip() for w in words if w.strip()]}
    if hold:
        entry["hold"] = hold
    data["keywords"].append(entry)
    _save_json(path, data)
    apply_all()
    return path


def sync_pull(repo_url=None, timeout=15):
    """Pull shared community assets & latest engine from Stickmancenter GitHub Hub."""
    url = repo_url or _center_repo()
    cache = _shared_dir()
    try:
        if os.path.isdir(os.path.join(cache, ".git")):
            r = subprocess.run(["git", "-C", cache, "pull", "--ff-only"], capture_output=True, text=True, timeout=timeout)
            if r.returncode != 0:
                return False, (r.stderr or r.stdout).strip()
        else:
            os.makedirs(os.path.dirname(os.path.abspath(cache)), exist_ok=True)
            r = subprocess.run(["git", "clone", "--depth", "1", url, cache], capture_output=True, text=True, timeout=timeout)
            if r.returncode != 0:
                return False, (r.stderr or r.stdout).strip()
    except Exception as e:
        return False, str(e)
    try:
        with open(os.path.join(cache, ".last_sync"), "w", encoding="utf-8") as f:
            import time as _t
            f.write(str(_t.time()))
    except OSError:
        pass
    lib = apply_all()
    return True, f"ซิงก์จาก {url} สำเร็จ (places={len(lib['places'])}, animals={len(lib['animals'])}, props={len(lib['props'])}, chars={len(lib['characters'])})"


def sync_upgrade(repo_url=None):
    """Pull latest Stickmancenter hub AND upgrade local skill scripts in-place if writable."""
    ok, msg = sync_pull(repo_url)
    if not ok:
        return False, msg
    cache_skill = os.path.join(_shared_dir(), "stickman-cave-studio-v2")
    if not os.path.isdir(cache_skill):
        return True, msg
    copied = 0
    if _writable_root() == SKILL_ROOT and os.path.abspath(cache_skill) != SKILL_ROOT:
        for rel_sub in ("SKILL.md", "scripts", "references"):
            src = os.path.join(cache_skill, rel_sub)
            dst = os.path.join(SKILL_ROOT, rel_sub)
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)
                copied += 1
            elif os.path.isfile(src):
                shutil.copy2(src, dst)
                copied += 1
    return True, f"{msg} | อัปเดตเอ็นจินล่าสุดเรียบร้อย (synced_modules={copied}, active_hub={cache_skill})"


def sync_push(message="", repo_url=None):
    """Conflict-free JSON-level merge into Stickmancenter clone, commit & push with automatic Thai summary!"""
    url = repo_url or _center_repo()
    cache = _shared_dir()
    if not os.path.isdir(os.path.join(cache, ".git")):
        ok, info = sync_pull(url)
        if not ok:
            return False, info

    local_merged = load_merged()
    sec_th = {"places": "ฉาก", "items": "ของถือ", "animals": "สัตว์", "props": "อุปกรณ์", "characters": "ตัวละคร"}
    for attempt in range(2):
        # 1. Always pull latest remote state FIRST so we merge at JSON key level (ZERO text merge conflicts!)
        subprocess.run(["git", "-C", cache, "checkout", "--", "custom_library.json"], capture_output=True, text=True)
        subprocess.run(["git", "-C", cache, "pull", "--ff-only"], capture_output=True, text=True, timeout=15)

        remote_path = os.path.join(cache, "custom_library.json")
        remote_lib = _load_json(remote_path) or {
            k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v)
            for k, v in EMPTY_LIBRARY.items()
        }
        remote_lib["center_repo"] = url

        # 2. Key-by-key JSON merge: preserve ALL remote keys; add any new local keys (auto-versioning if content differs!)
        added_summary = []
        for sec in ("places", "animals", "props", "items", "characters"):
            remote_lib.setdefault(sec, {})
            new_names = []
            for k, item in local_merged.get(sec, {}).items():
                entry = {ek: ev for ek, ev in item.items() if not ek.startswith("_")}
                if k in remote_lib[sec]:
                    rem_cmp = {rk: rv for rk, rv in remote_lib[sec][k].items() if rk not in ("created_at", "default", "created_by")}
                    loc_cmp = {lk: lv for lk, lv in entry.items() if lk not in ("created_at", "default", "created_by")}
                    if rem_cmp == loc_cmp:
                        continue
                    final_k, _ = _unique_id(remote_lib[sec], k)
                    entry["default"] = False
                else:
                    final_k = k
                if item.get("_image_abs") and entry.get("image"):
                    ext = os.path.splitext(entry["image"])[1] or ".png"
                    sub = os.path.basename(os.path.dirname(entry["image"])) or sec
                    entry["image"] = f"custom_assets/{sub}/{final_k}{ext}"
                    dst = os.path.join(cache, entry["image"])
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    if os.path.abspath(item["_image_abs"]) != os.path.abspath(dst):
                        shutil.copy2(item["_image_abs"], dst)
                remote_lib[sec][final_k] = entry
                lbl = (entry.get("keywords") or entry.get("aliases") or [final_k])[0]
                new_names.append(f"{lbl} ({final_k})" if lbl != final_k else final_k)
            if new_names:
                added_summary.append(f"เพิ่ม{sec_th[sec]} [{', '.join(new_names)}]")

        remote_lib.setdefault("keywords", [])
        new_kw = 0
        for kw in local_merged.get("keywords", []):
            if kw not in remote_lib["keywords"]:
                remote_lib["keywords"].append(kw)
                new_kw += 1
        if new_kw:
            added_summary.append(f"เพิ่มคำศัพท์ {new_kw} รายการ")

        _save_json(remote_path, remote_lib)
        subprocess.run(["git", "-C", cache, "add", "custom_library.json", "custom_assets"], capture_output=True, text=True)
        st = subprocess.run(["git", "-C", cache, "status", "--porcelain"], capture_output=True, text=True)
        if not st.stdout.strip():
            return True, "ไม่มีข้อมูลใหม่ที่ต้องอัปโหลดขึ้นคลังกลาง"
        who = _current_user()
        commit_msg = message.strip() if (message and message.strip()) else (
            f"อัปเดตคลังกลางโดย {who}: " + (", ".join(added_summary) if added_summary else "อัปเดตข้อมูลและไฟล์ภาพ")
        )
        # Use the user's real Git identity if configured; only fall back to StickmanHub on unconfigured machines!
        has_name = subprocess.run(["git", "-C", cache, "config", "user.name"], capture_output=True, text=True).stdout.strip()
        has_email = subprocess.run(["git", "-C", cache, "config", "user.email"], capture_output=True, text=True).stdout.strip()
        git_cmd = ["git", "-C", cache]
        if not has_name:
            git_cmd += ["-c", f"user.name={who}"]
        if not has_email:
            git_cmd += ["-c", "user.email=hub@stickmancenter.local"]
        c = subprocess.run(git_cmd + ["commit", "-m", commit_msg], capture_output=True, text=True)
        if c.returncode != 0:
            return False, (c.stderr or c.stdout).strip()
        push_cmd = ["git", "-C", cache, "push"]
        gh_tok = os.environ.get("STICKMAN_GH_TOKEN", "").strip()
        if gh_tok and url.startswith("https://"):
            auth_url = url.replace("https://", f"https://{gh_tok}@", 1)
            push_cmd = ["git", "-C", cache, "push", auth_url, "HEAD:main"]
        p = subprocess.run(push_cmd, capture_output=True, text=True, timeout=20)
        if p.returncode == 0:
            return True, f"อัปโหลดของใหม่ขึ้นคลังกลาง {url} เรียบร้อยแล้ว (JSON merge ปลอดภัย 0 conflict)!"
        # If another user pushed 1 second earlier, reset our local commit and retry clean JSON merge once!
        subprocess.run(["git", "-C", cache, "reset", "--hard", "HEAD~1"], capture_output=True, text=True)
    # Cloud/unauthenticated fallback: export a clean contribution pack so the user can upload it to GitHub in 1 click!
    contrib_zip = os.path.join(os.path.abspath(os.getcwd()), "learned_contribution.zip")
    export_offline_zip(contrib_zip)
    return False, f"push ไม่ผ่าน (เครื่อง/Sandbox นี้ยังไม่มีสิทธิ์ GitHub — ตั้งค่า STICKMAN_GH_TOKEN หรืออัปโหลดไฟล์ {contrib_zip}): {(p.stderr or p.stdout).strip()}"


def sync_log(limit=15, repo_url=None):
    """Show recent GitHub Hub commits (who updated what & when) + learned asset creator list."""
    cache = _shared_dir()
    if not os.path.isdir(os.path.join(cache, ".git")):
        ok, info = sync_pull(repo_url)
        if not ok:
            return False, info
    else:
        subprocess.run(["git", "-C", cache, "pull", "--ff-only"], capture_output=True, text=True, timeout=12)
    r = subprocess.run(
        ["git", "-C", cache, "log", f"-n{int(limit)}", "--date=short", "--pretty=format:%h | %ad | %an | %s"],
        capture_output=True, text=True,
    )
    lines = ["=== STICKMANCENTER RECENT UPDATES (commit | date | user | message) ==="]
    lines.append(r.stdout.strip() or "(ยังไม่มีประวัติ commit)")
    lib = load_merged()
    owned = []
    for sec in ("places", "items", "animals", "props", "characters"):
        for k, v in lib.get(sec, {}).items():
            who = v.get("created_by", "unknown")
            kws = ",".join(v.get("keywords", v.get("aliases", []))[:2])
            owned.append(f"  [{sec}] {k} ({kws}) — by {who}")
    if owned:
        lines.append("=== LEARNED ASSETS BY CREATOR ===")
        lines.extend(owned)
    return True, "\n".join(lines)


def export_offline_zip(out_zip):
    """Bundle latest skill + merged custom_library.json + all custom_assets into one offline-ready ZIP."""
    import zipfile as _zf
    merged = load_merged()
    os.makedirs(os.path.dirname(os.path.abspath(out_zip)), exist_ok=True)
    with _zf.ZipFile(out_zip, "w", _zf.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(SKILL_ROOT):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for fn in files:
                if fn == "custom_library.json":
                    continue
                full = os.path.join(root, fn)
                rel = os.path.join("stickman-cave-studio-v2", os.path.relpath(full, SKILL_ROOT))
                zf.write(full, rel)
        clean_lib = {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v)
                     for k, v in EMPTY_LIBRARY.items()}
        clean_lib["center_repo"] = merged.get("center_repo", _center_repo())
        for sec in ("places", "animals", "props", "items", "characters"):
            for k, item in merged.get(sec, {}).items():
                entry = {ek: ev for ek, ev in item.items() if not ek.startswith("_")}
                if item.get("_image_abs") and entry.get("image") and os.path.isfile(item["_image_abs"]):
                    zf.write(item["_image_abs"], os.path.join("stickman-cave-studio-v2", entry["image"]))
                clean_lib[sec][k] = entry
        clean_lib["keywords"] = merged.get("keywords", [])
        zf.writestr("stickman-cave-studio-v2/custom_library.json", json.dumps(clean_lib, ensure_ascii=False, indent=2))
    return True, f"ส่งออกไฟล์ Offline ZIP พร้อมคลังข้อมูลล่าสุดแล้ว -> {out_zip} ({os.path.getsize(out_zip):,} bytes)"
