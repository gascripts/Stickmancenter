---
name: stickman-cave-studio-v2
version: "2.8"
updated_at: "2026-12-29 13:00 +07:00"
description: "[v2.8 | Updated 2026-12-29 13:00 +07:00] Produce Thai stickman cartoon videos starring 'ไอ้ทุย' (Ai Thui) in the prehistoric cave & wilderness world (Dual-Mode topic or full script, strict 1:1 location-locked acting with ZERO cross-location reuse, 54 presets + UNLIMITED custom procedural/AI scenes, 82+ natural poses, grounded sitting/sleeping/riding, 25 wild animals & pets, DIY vehicles, Stone-Age carved rock cover font, Self-Learning & Stickmancenter auto-update hub). Renders 16:9 YouTube MP4, Stone-Age thumbnail PNG and 9:16 Shorts MP4 with Thai/EN subtitles, syllable lip-sync, living backgrounds, BGM and SFX."
---
# Stickman Cave Studio v2.8 (Updated: 2026-12-29 13:00 +07:00) — starring "ไอ้ทุย"

Tell any topic through **"ไอ้ทุย" (`thui`)**, his family, pets and rival prehistoric tribes across 44 locations and all seasons. Run to the finished files without asking for storyboard approval. Deliver:

1. `<slug>_<N>scenes_16x9.mp4` (1920x1080, 30 FPS, -14 LUFS)
2. `<slug>_thumbnail_16x9.png` (with Prehistoric Stone-Age Carved Rock Thai Typography — ฟอนต์ยุคหิน)
3. `<slug>_shorts_9x16.mp4` (1080x1920, under 120 s)

## Turn any topic into Thui's prehistoric life
1. Find the real point of the topic first: the claim, the conflict, what the viewer should understand.
2. Make each abstract idea something **ทุย** can do, hold, build, hunt or suffer:

| Topic | Prehistoric version with ทุย |
|---|---|
| debt, interest | ทุยยืมปลามาตัวเดียว ผ่านไปเจ็ดวันกองปลาที่ติดหนี้สูงท่วมหัว |
| phone addiction | หินเรืองแสง (`glowing_stone`) ที่ทุยก้มดูจนเดินตกแม่น้ำ |
| overwork | แบกทั้งฟืน (`firewood`) ขวานหิน (`stone_axe`) และหอกจนหลังแอ่นขึ้นภูเขา |
| electricity, science | กะเทาะหินเหล็กไฟ (`craft`) จนประกายไฟแตก ผู้เฒ่าวาดอธิบายบนผนังถ้ำ |
| history, survival | เผ่าออกเดินทางผ่านป่า แม่น้ำ ทุ่งแมมมอธ ภูเขาหิมะ และรอบกองไฟ |
| ghost story | ไฟดับในถ้ำลึก (`cave_deep`) เสียงค้างคาวและดวงตาเรืองแสงในความมืด |

3. Facts stay accurate. When an analogy would mislead, let the narrator or elder explain how it really works.
4. Tone follows the topic: lively comedy for everyday life, calm and respectful for serious subjects.
5. Structure: hook (first 3 seconds) → problem → it gets worse → the insight or twist → one line to remember.

## Star Character ("ไอ้ทุย"), Family & Other Tribes
- **Protagonist**: `thui` (**ไอ้ทุย**) — big pure-white round head, spiky dark hair, **red cloth headband** with knot tails, **light mustache**, spotted golden-orange hide. (`hero` aliases to `thui`).
- **Family (`ครอบครัวไอ้ทุย`)**: `thui` (ไอ้ทุย), `wife`/`woman` (เมียไอ้ทุย), `dad` (พ่อ), `mom` (แม่), `son`/`boy` (ลูกชาย), `daughter`/`girl` (ลูกสาว), `baby` (เบบี้), `grandpa`/`elder` (ปู่ผู้เฒ่า), `grandma` (ย่า).
- **Other Tribes (`ชนเผ่าอื่นๆ`)**: `chief` (หัวหน้าเผ่ามงกุฎขนนก), `shaman` (หมอผีเขาสัตว์), `rival_chief` (หัวหน้าเผ่าคู่แข่งลายสีน้ำเงิน), `rival_warrior` (นักรบต่างเผ่า), `forest_tribe` (ชนเผ่าป่ามงกุฎใบไม้), `ice_tribe` (ชนเผ่าหิมะ), `trader` (พ่อค้าต่างเผ่า).
- **100% Match Between Animated Shots & Still/Insert Images**:
  1. `toon.py prompts` automatically renders `cast_reference.png` directly from the code rig (`stick.draw`) and injects exact rig descriptions into every `illustration` and `cover` prompt.
  2. Before generating **any** `images` (painted inserts) or `cover` thumbnail, open **both** `<skill_dir>/assets/style_cave.png` AND the generated `cast_reference.png` with `view_file` and pass **both** in `image_references`: *"exact same 2D character design as cast_reference.png (white round head, spiky hair, red headband, light mustache, thin black stick limbs, spotted ochre hide) and same flat line-art palette as style_cave.png; full bleed, no 3D"*.
  3. Prefer code-drawn close-ups (`"zoom": 1.75, "focus": [0.45, 0.42]`) for reaction faces so **ทุย** stays 100% identical frame-to-frame, reserving `images` inserts (3-5 per minute) for impossible wide gags or extreme macro props.

## World Locations — 39 Distinct Scenes (Including 11 Varied Forest Scenes!)
Never stay stuck in one room or one single `forest` plate! Rotate backgrounds every 1-2 shots across the **39 built-in locations** (when a sequence stays inside a forest, cave, or village, rotate through that biome's sub-scenes):
- **11 Forest & Jungle Scenes (`family: forest`)**: `forest` (ทางเดินป่าโปร่ง), `forest_clearing` (ลานโล่งดอกไม้กลางป่า), `forest_deep` (ป่าดงดิบทึบเถาวัลย์ห้อย), `forest_stream` (ลำธารใสกลางป่า), `bamboo_grove` (ป่าไผ่ยุคหิน), `giant_mushroom_woods` (ดงเห็ดยักษ์และเฟิร์น), `hollow_log_woods` (ป่าโพรงซุงยักษ์), `vine_bridge_jungle` (ป่าสะพานเถาวัลย์ริมหุบเหว), `jungle_canopy` (ลานต้นไม้ใหญ่สำหรับปีน), `autumn_woods` (ป่าใบไม้เปลี่ยนสี), `night_forest` (ป่าแสงจันทร์หิ่งห้อย)
- **5 Cave Scenes (`family: cave`)**: `cave_in` (โถงถ้ำที่พักมีช่องมองฟ้า), `cave_painting_wall` (โถงกำแพงภาพวาดโบราณ), `cave_deep` (ถ้ำลึกคริสตัล), `cave_underground_pool` (ถ้ำสระมรกตใต้ดิน), `cave_mouth` (ลานหน้าปากถ้ำ)
- **5 Tribal Village, Settlement & Playground Scenes (`family: village`)**: `camp_fire`, `village_huts`, `craft_yard`, `food_storage_camp`, `totem_plaza`, `home_construction` (ลานสร้างบ้านใหม่), `new_village` (หมู่บ้านบ้านไม้หลังออกจากถ้ำ), `playground` (ลานเครื่องเล่นชิงช้า/ไม้กระดก/สไลเดอร์)
- **7 Water & Flood Scenes (`family: water`)**: `river`, `river_stepping_stones`, `waterfall`, `lake`, `swamp`, `beach_coast`, `flooded_valley` (หุบเขาน้ำท่วม)
- **13 Plains, Farming, Mountains, Volcano, Ice & Sky**: `plain`, `farm_field` (ไร่นาแปลงปลูกพืช), `mammoth_steppe`, `rocky_canyon`, `flower_meadow`, `mountain_trail`, `cliff_peak`, `sunset_ridge`, `volcano`, `lava_cracks`, `snow_tundra`, `ice_glacier`, `night_sky`
- **Seasons** (`"season"` on storyboard, chapter, background or shot): `"spring"`, `"summer"`, `"autumn"`, `"winter"`, `"rainy"`, `"dry"`.

## Rich Staging: Daily Life, Head/Body Turns, Tools, Animals, Cave Props & CG VFX
The engine automatically locks feet to the painted ground (`ground_y`, zero floating!), keeps characters inside safe frame borders, prevents actor collisions/crowding, and curves walking paths **around** campfires, rocks, pots and animals with 2.5D depth sorting!

```json
{"bg": "river", "season": "autumn", "text": "ทุยเดินอ้อมกองไฟไปจับปลาริมแม่น้ำ", "speaker": "thui",
 "actors": [{"id": "thui", "action": "walk", "x": 0.16, "to_x": 0.56, "hold": "harpoon", "mood": "happy", "flip_at": 0.8},
            {"id": "woman", "action": "cook", "x": 0.76, "flip": true, "mood": "smile"}],
 "props": [{"kind": "campfire", "x": 0.36}, {"kind": "cooking_pot", "x": 0.70}],
 "animals": [{"kind": "mammoth", "action": "walk", "x": 0.84, "to_x": 0.72, "flip": true, "height": 0.52},
             {"kind": "pterosaur", "action": "fly", "x": 0.15, "to_x": 0.85}],
 "fx": ["water_caustics"]}
```

- **Actions (`action` — 48 full-body animated actions)**:
  - *Movement & Terrain*: `walk`, `run`, `jump`, `crawl` (คลาน), `crouch`, `sneak`, `hide` (หมอบ/ย่อง/แอบชะโงก), `climb_mountain` (ขึ้นภูเขา), `climb_tree` (ขึ้นต้นไม้), `swim` (ว่ายน้ำ), `enter_left`, `enter_right`, `exit_left`, `exit_right`
  - *Head & Body Turns*: `turn_head`, `look_back` (หันหัวเหลียวหลัง), `look_front`, `shake_head` (ส่ายหัว), `nod` (พยักหน้า), `turn_around` (พลิกตัวกลับด้าน; or add `"flip_at": 0.5` / `"head_turn": -0.8..0.8` to any actor)
  - *Daily Life & Cave Craft*: `eat` (กินเนื้อ/ปลา), `drink` (ดื่มน้ำ), `sleep` (นอนห่มหนังสัตว์มี Zzz), `lie_down`, `wake_up`, `yawn` (หาวป้องปาก), `stretch` (บิดขี้เกียจ), `wash` (ล้างหน้า), `sit`, `cook` (ย่างเนื้อ), `firemake` (ปั่นไม้ก่อไฟมีควัน), `sew` (เย็บหนังสัตว์), `warm_hands` (ผิงไฟ), `knap` / `craft` (กะเทาะหินลับขวานมีประกายไฟ), `paint` / `paint_wall` (ถือแปรงวาดผนังถ้ำ), `drum` (ตีกลอง), `dance` (เต้นรอบกองไฟ)
  - *Hunting & Work*: `chop` (สับขวาน), `swing_club` (ฟาดกระบอง), `throw` / `throw_spear` (พุ่งหอก), `stab` (แทงหอกสองมือ), `hunt`, `shoot` / `shoot_bow` (ยิงธนู), `fish` / `fish_catch` (ตกปลาด้วยคันเบ็ด / แทงปลา), `cut` (แล่ด้วยมีดหิน), `dig` (ขุดดิน), `gather` (เก็บเบอร์รี่), `carry` (แบกซุงเหนือหัว), `pull`, `push`
  - *Building, Farming, Cooking, Riding & Combat*: `build` / `hammer_house` (สร้างบ้าน), `plant` / `sow` (ปลูกพืช), `water_plant` (รดน้ำ), `harvest` (เก็บเกี่ยว), `hoe` (พรวนดิน), `stir_pot` (คนหม้อซุป), `grill` (ปิ้งย่าง), `ride` (นั่งคร่อมขี่สัตว์ ใช้คู่ `"mount": "mammoth"|"boar"|"deer"|"wolf"|"bronto"`), `drive` (นั่งขับรถประดิษฐ์เอง ใช้คู่ `"vehicle": "stone_cart"|"stone_bike"|"log_raft"|"mammoth_chariot"|"glider_wings"`), `swing_play` / `seesaw_play` / `slide_play` / `play_toy` (นั่งเล่นเครื่องเล่นยุคหิน ใช้คู่ `"toy": "vine_swing"|"log_seesaw"|"rock_slide"`), `fight` / `punch` (ชกต่อย), `kick` (เตะ), `block` (ยกโล่กัน), `duel` (ดวลอาวุธ), `dodge` (หลบ), `ko` / `dizzy` (น็อกดาวหมุน)
  - *Acting, Natural Everyday & Talking*: `talk`, `hands_on_hips` / `proud_pose` (เท้าสะเอว), `arms_crossed` (กอดอก), `hug` / `comfort` (กอดกัน/โอบปลอบ), `shiver` / `cold` (หนาวสั่น), `shrug` (ยักไหล่), `clap` / `applaud` (ปรบมือ), `wai` / `bow` (ไหว้/โค้งขอบคุณ), `trip` / `fall` (สะดุดล้มหน้าทิ่ม), `paddle` / `row` (พายแพ), `wave_torch` (โบกคบเพลิงไล่สัตว์), `carry_child` / `lift` (อุ้ม), `reach` (ยื่นมือดึง), `wipe_sweat` (ปาดเหงื่อหอบ), `rub_eyes` (ขยี้ตาตื่น), `tiptoe` / `peek` (เขย่งย่อง/แอบดู), `present` / `show_off` (ชูของอวด), `whisper` (กระซิบ), `point_up` / `look_up` (ชี้ขึ้น/แหงนมอง), `laugh`, `cry` / `cry_wipe`, `facepalm`, `point`, `wave`, `cheer`, `panic`, `think`, `idle`
- **17 Expressive Comic Moods (`mood`)**: `flat`, `happy` (มีประกายวิ้ง ✦), `smile`, `excited`, `laugh`, `shock` (มีเครื่องหมาย `!!`), `scared` (ขาสั่นเหงื่อแตก), `sad` (มีเมฆฝนตกเหนือหัว ☁), `cry` (น้ำตาไหลเป็นสาย), `angry` (มีเส้นเลือด 💢 + ควันออกหู 💨), `stress`, `tired` (ถอนหายใจ), `confused` (เกาหัวมี `?`), `love` (ตาหัวใจ ♥), `disgust` (แลบลิ้นแหวะ), `proud`, `determined`.
- **37 Distinct Tools & Items (`hold`)**: `club`, `axe` / `stone_axe`, `hand_axe`, `spear`, `harpoon`, `knife` / `stone_knife`, `stick` / `branch` / `wood`, `hammer` / `stone_hammer`, `torch`, `rod` / `fishing_rod`, `bow`, `brush` / `paint_brush`, `basket`, `bowl`, `meat`, `fish`, `rock`, `flint`, `log`, `firewood`, `waterskin`, `berries`, `fruit`, `shield`, `bone`, `glowing_stone`, `horn`, `hoe` (จอบหิน), `seed_pouch` (ถุงเมล็ด), `wheat` (รวงข้าว), `ladle` (ทัพพีไม้).
- **25 Prehistoric Wild Animals & Pets (`animals` & `mount`)**:
  - *Megafauna & Dinosaurs*: `mammoth`, `sabertooth`, `woolly_rhino`, `trex`, `raptor`, `bronto`, `pterosaur`, `giant_sloth`
  - *Wild Forest, River & Cave Animals*: `boar`, `deer`, `wolf`, `bear`, `monkey`, `rabbit`, `bird`, `bat`, `fish_school`, `crocodile`, `snake`, `frog`
  - *Prehistoric Pets (`สัตว์เลี้ยง`)*: `cave_dog` (หมาถ้ำปลอกคอแดง), `baby_dino` (ลูกไดโนเสาร์จิ๋ว), `pet_boar` (ลูกหมูป่า), `pet_mammoth` (ลูกแมมมอธ), `pet_bird` (นกแก้วดึกดำบรรพ์)
- **41 Cave, House, Farm, Vehicle & Playground Props (`props` & `vehicle`)**: `stone_cart`, `stone_bike`, `log_raft`, `mammoth_chariot`, `glider_wings`, `house_frame`, `wood_house`, `stilt_house`, `stone_house`, `fence`, `crop_patch`, `fruit_tree`, `scarecrow`, `stone_grill`, `vine_swing`, `log_seesaw`, `rock_slide`, plus `campfire`, `meat_rack`, `straw_bed`, `fur_bed`, `stone_table`, `cooking_pot`, `pot_group`, `storage_basket`, `food_pile`, `weapon_rack`, `drying_hide`, `wall_torch`, `cave_painting`, `water_jar`, `boulder`, `rock_pile`, `log`, `log_pile`, `drum`, `skull`, `bush`, `fern`, `tree_climbable`, `hut`.
- **CG & Disaster Effects (`fx`)**: `earthquake` (แผ่นดินไหวจอสั่น+หินหล่น+รอยแยกดิน), `flood` (น้ำท่วมคลื่นซัด+เศษไม้ลอย), `sun_shafts`, `campfire_glow`, `water_caustics`, `comic_impact`, `idea_sparkle`, `heat_haze`, `autumn_leaves`, `butterflies`, `starlight_aurora`, `rain`, `snow`, `fog`, `lightning`, `embers`, `fireflies`.

## Environmental Movement (Never Just Fire!)
Every background set and every painted insert must have rich environmental `motion` (clouds drifting, tree crowns & bushes swaying, grass rippling, rivers/waterfalls flowing, smoke rising, cave water dripping, stars twinkling, fire flickering), plus the engine automatically animates ambient sky birds, swaying foreground reeds, seasonal particles, and interactive cave/camp props.

| Seen in the picture | `type` |
|---|---|
| chest, body, animal | `breathe`; creature attacking: `lunge` |
| long hair, loose straps, feathers | `sway`; hanging hide, flag, cloth: `cloth` |
| hanging rack, rope | `swing` |
| river, sea, lake | `water` (`direction`: 0 right, 90 down, 180 left); puddle/pool: `ripple`; waterfall: `waterfall`; cave water: `drip` |
| tree crowns, forest canopy | `tree`; tall grass, reeds: `grass`; falling leaves: `leaves` |
| campfire, torch, lava | `fire`; small flame: `candle`; smoke/steam/mist: `smoke`; warm wall bounce: `glow`; stars: `twinkle`; dark eyes: `eyes` |
| clouds | `clouds` |

## Thumbnail & Prehistoric Stone-Age Font (ฟอนต์ปกยุคหิน)
- One huge expressive face of **ทุย** (spiky hair, red headband, light mustache, spotted ochre hide — pass `cast_reference.png` + `style_cave.png`!) or one impossible prehistoric predicament.
- **Stone-Age Carved Rock Typography (`ฟอนต์ยุคหิน`)**:
  - Either set `"cover_title": "หนี้ปลาตัวเดียว"` (and optional `"cover_sub"`) in `storyboard.json` over a text-free `cover` illustration so the engine's procedural Stone-Age Rock Font renderer (`text.stone_text_layer`) stamps **3D chiseled amber-sandstone rock letters with carved cracks, sunlit bevels and thick charcoal outline** with 100% guaranteed Thai spelling,
  - Or paint chunky chiseled Stone-Age carved stone-slab Thai lettering directly in the cover art (2-5 words, readable at small size; proofread every consonant, vowel and tone mark). Ghost/horror topics automatically use bone-stone & blood-red chiseled rock (`bone_horror`).

## Workflow (Dual-Mode + Self-Learning + Central Hub `Stickmancenter`)

### 0. Auto-Update & Sync Central Shared Hub (อัปเดตเอ็นจิน + คลังกลางอัตโนมัติ)
Pull the latest engine code, poses, biomes, and community-learned assets from the Central Hub (`https://github.com/gascripts/Stickmancenter.git`) automatically (also happens transparently on any `toon.py` call!):
```bash
python3 <skill_dir>/scripts/toon.py sync upgrade
```

### 1. Dual-Mode Script Input (`script.txt`)
- **Mode A — User gives ONLY a topic** (e.g. `"สร้างเรื่องการหาปลา"`, `"เรื่องหนี้ปลาตัวเดียว"`):
  Write a lively, humorous Thai script (`script.txt`) starring **ไอ้ทุย** (`@thui` / `ไอ้ทุย:`) and his family (`ญา:`, `พ่อทุย`, `แม่ทุย`, `ปู่ผู้เฒ่า:`, `เจ้าปุ๊`, `เจ้าปิ๋ว`, `เจ้าด่าง`) with a clear opening, comedic conflict, climax, and warm ending.
- **Mode B — User pastes a full script** (e.g. `EP.1`–`EP.3` with `ผู้เล่าเรื่อง:` / `ไอ้ทุย:` / `ญา:` / `ปู่ผู้เฒ่า:` or `@role` tags):
  Preserve the user's exact script 100% verbatim in `script.txt` (do NOT cut or rewrite their lines!).

### 1.5. Self-Learning & Mandatory Naming Rule (`กฎตั้งชื่อเฉพาะให้ของใหม่และสถานที่ใหม่เสมอ!`)
**MANDATORY NAMING RULE FOR WORLD CONTINUITY:**
Whenever the story invents/crafts a **new item/tool/vehicle** (e.g. a special hammer, raft, cart), discovers a **new place** (e.g. a secret waterfall, hot spring, new cave), or introduces a **new animal/pet/character**:
1. **ALWAYS give it a distinct, memorable Thai name right in the script!**
   - Example (item): *"สร้างเสร็จแล้ว! ข้าขอตั้งชื่อค้อนหินยักษ์อันนี้ว่า **'ค้อนฟ้าผ่า'**!"*
   - Example (place): *"ว้าว บ่อน้ำพุร้อนแห่งนี้ ข้าขอตั้งชื่อว่า **'บ่อน้ำอุ่นทุยสวรรค์'**!"*
   - Example (pet/animal): *"ตั้งชื่อเจ้าหมาตัวนี้ว่า **'เจ้าด่าง'**!"*
2. **Check existing hub assets first (`toon.py learn list`)**: If that named item/place already exists in the Central Hub, **REUSE IT 1:1** so returning to that place or using that item ALWAYS shows the exact same visual!
3. **If it is brand-new, generate the asset FIRST & register it with its exact Thai name** (never overwrites other users' assets — `learn.py` auto-versions duplicate IDs to `_v2`, `_v3` while preserving the original `default`):
   ```bash
   python3 <skill_dir>/scripts/toon.py learn place     --id bo_nam_un_thui --prompt "prehistoric steaming hot spring..." --image assets/bo_nam_un_thui.png --keywords "บ่อน้ำอุ่นทุยสวรรค์,บ่อน้ำพุร้อน" --family water
   python3 <skill_dir>/scripts/toon.py learn item      --id hammer_faapha  --image assets/hammer_faapha.png --keywords "ค้อนฟ้าผ่า"
   python3 <skill_dir>/scripts/toon.py learn animal    --id chao_tao_yak   --image assets/giant_turtle.png --keywords "เจ้าเต่ายักษ์,เต่ายักษ์" --height 0.56
   python3 <skill_dir>/scripts/toon.py learn prop      --id bamboo_boat    --image assets/bamboo_boat.png --keywords "เรือไม้ไผ่" --height 0.28
   python3 <skill_dir>/scripts/toon.py learn character --id sea_chief      --aliases "หัวหน้าเผ่าทะเล,ปู่ทะเล" --preset chief
   python3 <skill_dir>/scripts/toon.py learn keyword   --action swim       --keywords "ดำน้ำ,แหวกว่าย"
   python3 <skill_dir>/scripts/toon.py audit script.txt                    # 1:1 shot-by-shot audit BEFORE rendering!
   ```
4. **Share back to Central Hub** (auto-generates a Thai commit summary listing every new item/place & creator!):
   ```bash
   python3 <skill_dir>/scripts/toon.py sync push
   ```

Then split the script into a 1:1 storyboard:
```bash
python3 <skill_dir>/scripts/toon.py split script.txt --json storyboard.json --slug <slug>
```

### 2. Storyboard & 1:1 Narration-to-Visual Directing Check (กฎกำกับ 1:1 — สำคัญมาก!)
**CRITICAL RULE — 1:1 MATCH WITH NARRATION (`บทบรรยายกับภาพต้องตรงกัน 1:1 ห้ามทำคนละเรื่อง!`):**
Before rendering, audit **EVERY SINGLE SHOT** in `storyboard.json` against its `text`:
1. **Action 1:1**: If `text` says cooking (`ทำอาหาร/ต้ม/ย่าง/หั่น`), the actor MUST do `stir_pot`/`cook`/`grill`/`cut` next to a `cooking_pot`/`stone_grill`/`campfire` — **NEVER** `walk` or `run`! Only use `walk`/`run` when the narration literally describes walking, running, traveling, or chasing — and ALWAYS give a real `to_x` (`|to_x - x| >= 0.16`) so characters NEVER walk in place.
2. **Location (`bg`) 1:1 — ZERO CROSS-LOCATION REUSE & UNLIMITED CUSTOM SCENES (`ห้ามตัดข้ามกลับไปฉากเดิมที่คนละสถานที่!`)**:
   - **NEVER reuse an earlier scene/illustration from a different location** (e.g., if everyone laughed in the cave earlier, and now they laugh in the forest, keep the **FOREST** `bg` with `action: "laugh"` — NEVER cut back to the cave laughing scene!).
   - **UNLIMITED Custom Scenes**: You are NOT limited to the 54 built-in presets! Invent as many unique `bg` keys as the story needs (e.g. `muddy_river_bend`, `sunny_berry_glade`, `snowy_pine_pass`, `deep_cave_tunnel`). The engine renders a unique procedural scene matching the biome name automatically (never falling back to `cave_in`), AND you can paint a bespoke PNG + register it with `toon.py learn place --image ...`!
3. **Props, Held Items & Cast 1:1**: If `text` mentions a pot, fish, axe, wife, mammoth, stone cart, or swing, put that exact `prop`, `hold`, `actor` (`wife`/`dad`/`mom`/`son`/`daughter`/`rival_chief`), `mount`, `vehicle`, or `toy` in the shot.
4. **Add `en` subtitles, `fx`, `sfx`, and `shorts`** for vertical video.
```bash
python3 <skill_dir>/scripts/toon.py check storyboard.json
```

### 3. Voices
Generate each `chNN.wav` listed in `tts_plan.txt` (`th-TH`, 1.0x, natural acting, never news-reading). The engine extracts a continuous syllable envelope from each WAV so characters' mouths open and close accurately with every spoken syllable.

### 4. Character Reference Sheet & Images
```bash
python3 <skill_dir>/scripts/toon.py prompts storyboard.json --assets <generated_dir> --batch 10
```
- `prompts` automatically generates `<generated_dir>/cast_reference.png` from the live stickman rig.
- Pass **both** `style_cave.png` and `cast_reference.png` in `image_references` when generating backgrounds, inserts and covers. Inspect every generated image with `view_file`.

### 5. Preview & Render (Resumable)
```bash
python3 <skill_dir>/scripts/toon.py preview storyboard.json --assets <generated_dir>
python3 <skill_dir>/scripts/toon.py render storyboard.json --assets <generated_dir> --out <output_dir>
python3 <skill_dir>/scripts/toon.py render storyboard.json --assets <generated_dir> --out <output_dir> --target shorts
```
- `--placeholder` renders complete 2D prehistoric backgrounds procedurally when testing or running without external image generation.
- Exit code `3` means time budget reached; re-run the identical command to resume from `work/`.
