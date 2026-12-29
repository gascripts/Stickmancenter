# storyboard.json Reference (Stickman Cave Studio v3 — ทุย Edition)

## Complete Episode Example (Multi-Location, All Seasons, Animals, Cave Props, CG VFX & Stone-Age Cover Font)
```json
{
  "slug": "thui_debt_fish",
  "title": "หนี้ปลาตัวเดียวของทุย",
  "cover_title": "หนี้ปลาตัวเดียว!",
  "cover_sub": "ยุคหินของทุย",
  "hud_right": "ทุย",
  "season": "summer",
  "style": "prehistoric cave stickman cartoon, flat 2D, thick dark-brown outlines, big white round heads, thin black stick limbs, spotted animal-hide clothes",
  "bgm": "cave",
  "english_sub": true,
  "theme": {"bg": [46, 28, 15], "border": [244, 180, 80], "accent": [216, 66, 36], "sub": [242, 200, 118], "text": [254, 249, 240]},
  "cover": "cover16.png",
  "cover_prompt": "Thui shocked in front of a giant mountain of prehistoric fish, text-free background for Stone-Age cover_title stamp",
  "backgrounds": {
    "river": {
      "file": "river.png",
      "ground_y": 0.85,
      "prompt": "prehistoric river bank, flowing blue river, reeds, open flat shore in lower quarter, no people",
      "motion": [
        {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.25]},
        {"type": "water", "direction": 0, "area": [0.0, 0.54, 1.0, 0.20]},
        {"type": "grass", "area": [0.02, 0.46, 0.96, 0.12]}
      ]
    },
    "cave_in": {
      "file": "cave_in.png",
      "ground_y": 0.85,
      "prompt": "inside a warm prehistoric cave, campfire on far left, cave paintings, wide flat floor, no people",
      "obstacles": [{"x": 0.12, "y": 0.85, "rx": 0.09, "ry": 0.045, "kind": "campfire"}],
      "props": [
        {"kind": "cave_painting", "x": 0.52, "y": 0.62},
        {"kind": "straw_bed", "x": 0.82, "y": 0.84},
        {"kind": "cooking_pot", "x": 0.24, "y": 0.85}
      ],
      "motion": [
        {"type": "fire", "area": [0.04, 0.56, 0.16, 0.28]},
        {"type": "smoke", "area": [0.05, 0.22, 0.16, 0.36]},
        {"type": "glow", "area": [0.02, 0.42, 0.45, 0.48]}
      ]
    }
  },
  "characters": {
    "thui": {"rig": {"preset": "thui", "hair": "spiky", "mustache": "light", "hide": [208, 132, 48], "necklace": true}},
    "woman": {"rig": {"preset": "woman"}}
  },
  "chapters": [
    {"title": "จุดเริ่มต้นริมน้ำ", "audio": "ch01.wav", "voice": "narrator", "shots": [
      {"bg": "river", "season": "spring", "text": "เช้าวันหนึ่งในฤดูใบไม้ผลิ ทุยหิวโซเดินมาหาปลา",
       "en": "One spring morning, hungry Thui walked to the river to catch fish.",
       "actors": [{"id": "thui", "action": "walk", "x": 0.15, "to_x": 0.52, "hold": "harpoon", "mood": "stress"}],
       "animals": [{"kind": "pterosaur", "action": "fly", "x": 0.2, "to_x": 0.85}],
       "fx": ["sun_shafts", "butterflies"], "sfx": ["bird"]},
      {"bg": "cave_in", "text": "พอกลับถึงถ้ำ ทุยก็กินเนื้อย่างแล้วล้มตัวลงนอน",
       "en": "Back in the cave, Thui ate roasted meat and went to sleep.",
       "actors": [{"id": "thui", "action": "eat", "x": 0.45, "hold": "meat", "mood": "happy"}],
       "fx": ["campfire_glow"], "sfx": ["crunch"]}
    ]}
  ]
}
```

## Built-in Locations (`world.PLACES` — 39 Scenes)
- **Forest (11)**: `forest`, `forest_clearing`, `forest_deep`, `forest_stream`, `bamboo_grove`, `giant_mushroom_woods`, `hollow_log_woods`, `vine_bridge_jungle`, `jungle_canopy`, `autumn_woods`, `night_forest`
- **Cave (5)**: `cave_in`, `cave_painting_wall`, `cave_deep`, `cave_underground_pool`, `cave_mouth`
- **Village (5)**: `camp_fire`, `village_huts`, `craft_yard`, `food_storage_camp`, `totem_plaza`
- **Water (6)**: `river`, `river_stepping_stones`, `waterfall`, `lake`, `swamp`, `beach_coast`
- **Plains, Mountains, Volcano, Winter & Sky (12)**: `plain`, `mammoth_steppe`, `rocky_canyon`, `flower_meadow`, `mountain_trail`, `cliff_peak`, `sunset_ridge`, `volcano`, `lava_cracks`, `snow_tundra`, `ice_glacier`, `night_sky`

## Seasons (`season`)
`spring`, `summer`, `autumn`, `winter`, `rainy`, `dry` (can be set top-level, per-chapter, per-background, or per-shot).

## Shot Fields
| Field | Values |
|---|---|
| `bg` or `image` | Key in `backgrounds` (with animated actors/animals/props) or `images` (painted close-up/insert) |
| `season` | `spring`, `summer`, `autumn`, `winter`, `rainy`, `dry` |
| `ground_y` | Optional override for walkable floor line (auto-detected & calibrated per biome, default ~0.85) |
| `text`, `en` | Thai subtitle + English subtitle |
| `speaker` | Character id whose mouth articulates with the voice track's syllable envelope |
| `actors` | List of actor objects (automatically avoids collisions, screen edges, and detours around obstacles!) |
| `animals` | List of prehistoric/wild animals (`kind`, `action`, `x`, `to_x`, `y`, `to_y`, `height`, `flip`) |
| `props` | List of simulated cave/camp props (`campfire`, `meat_rack`, `straw_bed`, `fur_bed`, `stone_table`, `cooking_pot`, `pot_group`, `storage_basket`, `food_pile`, `weapon_rack`, `drying_hide`, `wall_torch`, `cave_painting`, `water_jar`, `boulder`, `rock_pile`, `log`, `log_pile`, `drum`, `skull`, `bush`, `fern`, `tree_climbable`, `hut`) |
| `obstacles` | Extra custom ground obstacles `[{"x": 0.4, "y": 0.85, "rx": 0.08, "ry": 0.04}]` |
| `camera` | `static`, `push_in`, `pull_out`, `pan_left`, `pan_right`, `pan_up`, `pan_down`, `shake_in`, `handheld` |
| `zoom`, `focus` | Extra zoom multiplier (e.g. `1.8` + `focus: [0.45, 0.42]` for rig-accurate close-up), focus `[x, y]` |
| `transition` | `cut`, `dissolve`, `fade`, `flash`, `wipe_left`, `wipe_right`, `whip`, `iris` |
| `fx` | CG & weather effects: `sun_shafts`, `god_rays`, `campfire_glow`, `water_caustics`, `comic_impact`, `shockwave`, `idea_sparkle`, `magic_aura`, `heat_haze`, `autumn_leaves`, `butterflies`, `starlight_aurora`, `rain`, `snow`, `fog`, `dust`, `embers`, `fireflies`, `leaves`, `petals`, `lightning`, `vignette`, `blood_edge`, `spirit`, `speed_lines`, `grain`, `letterbox`, `flicker`, `fire_lamp`, `river_fog_water`, `storm_rain_wind`, `dust_shafts`, `spirit_shadow`, `horror_blood_sweat` |
| `grade` | `spring`, `summer`, `autumn`, `winter`, `sunset`, `volcano`, `night`, `cold`, `warm`, `sepia`, `horror`, `mono` |
| `sfx` | `pop`, `bonk`, `boing`, `whoosh`, `ding`, `chime`, `boom`, `knock`, `thunder`, `roar`, `splash`, `crunch`, `chop`, `snore`, `bird`, `wind`, `heartbeat`, `wail`, `stinger`, `breath`, or an audio file |

## Actor Fields
| Field | Values |
|---|---|
| `id` | `thui` (ทุย), `hero`, `man`, `woman`, `elder`, `boy`, `girl`, `chief`, or custom id |
| `action` | `idle`, `talk`, `walk`, `run`, `jump`, `crawl`, `crouch`, `sneak`, `hide`, `climb_mountain`, `climb_tree`, `swim`, `eat`, `drink`, `sleep`, `lie_down`, `wake_up`, `yawn`, `stretch`, `wash`, `sit`, `cook`, `firemake`, `sew`, `warm_hands`, `knap`, `craft`, `paint`, `paint_wall`, `drum`, `dance`, `chop`, `swing_club`, `throw`, `throw_spear`, `stab`, `hunt`, `shoot`, `shoot_bow`, `fish`, `fish_catch`, `cut`, `dig`, `gather`, `carry`, `pull`, `push`, `laugh`, `cry`, `cry_wipe`, `facepalm`, `point`, `wave`, `cheer`, `panic`, `think`, `nod`, `shake_head`, `turn_head`, `look_back`, `look_front`, `turn_around`, `enter_left`, `enter_right`, `exit_left`, `exit_right` |
| `mood` | `flat`, `happy`, `smile`, `excited`, `laugh`, `shock`, `scared`, `sad`, `cry`, `angry`, `stress`, `tired`, `confused`, `love`, `disgust`, `proud`, `determined` |
| `hold` | `club`, `axe`, `stone_axe`, `hand_axe`, `spear`, `harpoon`, `knife`, `stone_knife`, `stick`, `branch`, `wood`, `hammer`, `stone_hammer`, `torch`, `rod`, `fishing_rod`, `bow`, `brush`, `paint_brush`, `basket`, `bowl`, `meat`, `fish`, `rock`, `flint`, `log`, `firewood`, `waterskin`, `berries`, `fruit`, `shield`, `bone`, `glowing_stone`, `horn` |
| `x`, `to_x` | Horizontal position `0..1` (clamped automatically inside safe frame borders and around obstacles) |
| `y`, `to_y` | Optional ground/climb height `0..1` (defaults to locked biome floor `ground_y`) |
| `flip`, `flip_at` | `flip: true` faces left; `flip_at: 0.5` smoothly turns body 180° at 50% of the shot |
| `head_turn` | Optional `-1.0..1.0` explicit head direction (`0.0` faces camera directly) |
