"""High-Detail Multi-Layered Prehistoric World Engine — 39 Distinct Scenes (11 Forest Variations!).
Solves:
- Massive scene variety (39 unique locations across 9 biome families: 11 distinct forest scenes, 5 cave scenes,
  5 tribal village scenes, 6 water scenes, 4 savanna/canyon scenes, 3 mountain scenes, 2 volcano scenes, 2 ice-age scenes, 2 night scenes)
- Exact tree/rock/structure obstacle registration (`obstacles`) + safe walkable corridors (`walk_x`) so characters NEVER walk into trees or cliff walls!
"""
import math
import os
from functools import lru_cache

import cv2
import numpy as np

from .stick import BONE_COL, INK, STONE_COL, STONE_LIGHT, WOOD_COL, WOOD_DARK

SEASONS = ("summer", "spring", "autumn", "winter", "rainy", "dry")
CUSTOM_PLACE_IMAGES = {}

SEASON_INFO = {
    "spring": {
        "prompt": "prehistoric spring season, fresh lush green sprouts, blooming wild prehistoric flowers, soft golden morning sunlight, drifting flower petals",
        "grade": None,
        "fx": ["petals", "butterflies"],
    },
    "summer": {
        "prompt": "prehistoric summer season, vibrant warm sunlight, rich foliage, clear bright sky with puffy outlined clouds",
        "grade": None,
        "fx": ["sun_shafts"],
    },
    "autumn": {
        "prompt": "prehistoric autumn season, golden-amber and crimson-orange tree foliage, fallen autumn leaves scattered on the ground, warm sunset sky",
        "grade": "autumn",
        "fx": ["autumn_leaves"],
    },
    "winter": {
        "prompt": "prehistoric Ice Age winter season, snow-covered ground and rocks, frost on pine trees, pale crisp winter sky, falling snowflakes",
        "grade": "winter",
        "fx": ["snow"],
    },
    "rainy": {
        "prompt": "prehistoric monsoon rainy season, wet glistening rocks and lush wet ferns, dark dramatic rain clouds, puddles on ground",
        "grade": "cold",
        "fx": ["rain", "fog"],
    },
    "dry": {
        "prompt": "prehistoric dry season, sun-baked ochre earth, golden dry tall grass, dusty warm air",
        "grade": "warm",
        "fx": ["dust"],
    },
}

NOBODY = ", empty background set with NO people, clear flat wide walkable path across the lower third (y 0.74 to 1.0), trees kept behind path or at far outer edges"

_FOREST_MOTION = [
    {"type": "tree", "area": [0.0, 0.0, 1.0, 0.52], "amount": 0.95},
    {"type": "grass", "area": [0.0, 0.58, 1.0, 0.16], "amount": 0.85},
    {"type": "leaves", "area": [0.05, 0.06, 0.90, 0.74], "amount": 0.80},
]

# 39 Prehistoric Biomes & Sub-Locations (with explicit walk_x safe corridor & tree/cliff obstacles!)
PLACES = {
    # ==================== 11 DISTINCT FOREST SCENES (ฉากป่า 11 แบบไม่ซ้ำกัน!) ====================
    "forest": {
        "family": "forest",
        "prompt": "sunlit prehistoric forest dirt trail, layered green tree canopy behind horizon, wild bushes and ferns along the edges, wide clear dirt path" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": _FOREST_MOTION,
        "obstacles": [],
        "props": [
            {"kind": "bush", "x": 0.18, "y": 0.72, "height": 0.16},
            {"kind": "fern", "x": 0.82, "y": 0.73, "height": 0.17},
        ],
        "cg_fx": ["butterflies"],
    },
    "forest_deep": {
        "family": "forest",
        "prompt": "deep dense primeval jungle interior, giant mossy ancient tree trunks in background, hanging liana vines, golden sunbeams piercing dark green canopy, clear moss-earth floor" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "tree", "area": [0.0, 0.0, 1.0, 0.56], "amount": 0.9},
            {"type": "sway", "area": [0.12, 0.04, 0.76, 0.52], "amount": 0.85},
            {"type": "leaves", "area": [0.06, 0.08, 0.88, 0.70], "amount": 0.7},
        ],
        "obstacles": [{"x": 0.68, "y": 0.80, "rx": 0.085, "ry": 0.045, "kind": "boulder"}],
        "props": [
            {"kind": "fern", "x": 0.20, "y": 0.73, "height": 0.18},
            {"kind": "boulder", "x": 0.68, "y": 0.80, "height": 0.18},
            {"kind": "fern", "x": 0.82, "y": 0.73, "height": 0.17},
        ],
        "cg_fx": ["sun_shafts"],
    },
    "forest_clearing": {
        "family": "forest",
        "prompt": "bright sunny circular meadow clearing inside a prehistoric forest, ring of trees in background, colorful wildflowers, flat grassy dirt clearing in center" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.12, 0.88],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.15, 0.02, 0.70, 0.22], "amount": 0.85},
            {"type": "tree", "area": [0.0, 0.10, 1.0, 0.44], "amount": 0.9},
            {"type": "grass", "area": [0.04, 0.60, 0.92, 0.14], "amount": 0.85},
        ],
        "obstacles": [{"x": 0.44, "y": 0.80, "rx": 0.085, "ry": 0.044, "kind": "bush"}],
        "props": [
            {"kind": "bush", "x": 0.16, "y": 0.71, "height": 0.16},
            {"kind": "bush", "x": 0.44, "y": 0.80, "height": 0.17},
            {"kind": "rock_pile", "x": 0.82, "y": 0.76, "height": 0.16},
        ],
        "cg_fx": ["butterflies", "sun_shafts"],
    },
    "forest_stream": {
        "family": "forest",
        "prompt": "sparkling shallow brook winding behind a prehistoric forest path, mossy river stones, ferns, lush green trees, wide dry dirt trail in foreground" + NOBODY,
        "ground_y": 0.85,
        "water_y": 0.69,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "tree", "area": [0.0, 0.0, 1.0, 0.45], "amount": 0.9},
            {"type": "water", "direction": 0, "area": [0.0, 0.54, 1.0, 0.15], "amount": 0.95},
            {"type": "grass", "area": [0.04, 0.48, 0.92, 0.10], "amount": 0.8},
        ],
        "obstacles": [],
        "props": [
            {"kind": "fern", "x": 0.18, "y": 0.72, "height": 0.16},
            {"kind": "rock_pile", "x": 0.78, "y": 0.73, "height": 0.15},
        ],
        "cg_fx": ["water_caustics"],
    },
    "bamboo_grove": {
        "family": "forest",
        "prompt": "prehistoric tall green bamboo forest grove, dozens of segmented green bamboo stalks swaying, dappled green light, clean golden-earth trail in foreground" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.12, 0.88],
        "indoor": False,
        "motion": [
            {"type": "sway", "area": [0.0, 0.0, 1.0, 0.68], "amount": 0.9},
            {"type": "leaves", "area": [0.05, 0.05, 0.90, 0.72], "amount": 0.85, "color": [106, 172, 68]},
        ],
        "obstacles": [],
        "props": [{"kind": "rock_pile", "x": 0.82, "y": 0.73, "height": 0.15}],
        "cg_fx": ["sun_shafts"],
    },
    "giant_mushroom_woods": {
        "family": "forest",
        "prompt": "prehistoric primeval fern and giant mushroom woodland, oversized spotted red-and-amber prehistoric mushrooms and giant tree-ferns behind a wide forest path" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [
            {"type": "tree", "area": [0.0, 0.04, 1.0, 0.50], "amount": 0.85},
            {"type": "glow", "area": [0.12, 0.36, 0.76, 0.34], "amount": 0.55},
        ],
        "obstacles": [],
        "props": [
            {"kind": "fern", "x": 0.16, "y": 0.73, "height": 0.18},
            {"kind": "fern", "x": 0.84, "y": 0.73, "height": 0.18},
        ],
        "cg_fx": ["fireflies"],
    },
    "hollow_log_woods": {
        "family": "forest",
        "prompt": "ancient forest with a massive mossy fallen hollow tree trunk shelter in the clearing, wild berry bushes, wide open dirt foreground" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": _FOREST_MOTION,
        "obstacles": [],
        "props": [
            {"kind": "hollow_log_shelter", "x": 0.46, "y": 0.81, "height": 0.42},
            {"kind": "bush", "x": 0.82, "y": 0.72, "height": 0.18},
        ],
        "cg_fx": ["sun_shafts"],
    },
    "vine_bridge_jungle": {
        "family": "forest",
        "prompt": "prehistoric jungle ridge overlooking a misty green gorge, braided vine ropes hanging from giant branches behind a flat rocky jungle ledge" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [
            {"type": "swing", "area": [0.15, 0.04, 0.70, 0.48], "amount": 0.8},
            {"type": "smoke", "area": [0.0, 0.46, 1.0, 0.24], "amount": 0.75, "color": [210, 228, 218]},
            {"type": "tree", "area": [0.0, 0.0, 1.0, 0.42], "amount": 0.9},
        ],
        "obstacles": [],
        "props": [{"kind": "fern", "x": 0.15, "y": 0.73, "height": 0.17}],
        "cg_fx": ["sun_shafts"],
    },
    "jungle_canopy": {
        "family": "forest",
        "prompt": "prehistoric forest clearing with one giant climbable ancient tree at x=0.64, sturdy side branches, swaying canopy and open ground around it" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [
            {"type": "tree", "area": [0.05, 0.02, 0.90, 0.52], "amount": 1.0},
            {"type": "leaves", "area": [0.10, 0.10, 0.80, 0.70], "amount": 0.8},
        ],
        "obstacles": [],  # tree_climbable prop automatically provides its trunk obstacle when not climbing!
        "props": [
            {"kind": "bush", "x": 0.18, "y": 0.72, "height": 0.16},
            {"kind": "tree_climbable", "x": 0.78, "y": 0.80, "height": 0.74},
        ],
        "cg_fx": ["sun_shafts"],
    },
    "autumn_woods": {
        "family": "forest",
        "prompt": "prehistoric autumn woodland, warm golden, amber and crimson leaves on ancient trees, leaf-strewn flat forest path" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "default_season": "autumn",
        "motion": [
            {"type": "tree", "area": [0.0, 0.0, 1.0, 0.52], "amount": 0.95},
            {"type": "leaves", "area": [0.05, 0.08, 0.90, 0.74], "amount": 0.95, "color": [216, 112, 38]},
            {"type": "grass", "area": [0.02, 0.62, 0.96, 0.14], "amount": 0.8},
        ],
        "obstacles": [],
        "props": [{"kind": "bush", "x": 0.80, "y": 0.72, "height": 0.17}],
        "cg_fx": ["autumn_leaves"],
    },
    "night_forest": {
        "family": "forest",
        "prompt": "prehistoric forest at night under full moonbeams, dark blue-teal tree silhouettes, glowing fireflies, clear moonlit dirt path" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "tree", "area": [0.0, 0.0, 1.0, 0.50], "amount": 0.75},
            {"type": "twinkle", "area": [0.10, 0.04, 0.80, 0.30], "amount": 0.9},
        ],
        "obstacles": [],
        "props": [{"kind": "bush", "x": 0.20, "y": 0.72, "height": 0.16}],
        "cg_fx": ["fireflies"],
    },
    "tree_branch_camp": {
        "family": "forest",
        "prompt": "high up on a giant wide sturdy horizontal prehistoric tree branch overlooking lush treetops and sky below, leafy boughs framing top edges, flat wide bark surface for sleeping or sitting safely above the jungle" + NOBODY,
        "ground_y": 0.80,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.08, 0.02, 0.84, 0.24], "amount": 0.8},
            {"type": "leaves", "area": [0.05, 0.05, 0.90, 0.55], "amount": 0.75},
        ],
        "obstacles": [],
        "props": [],
        "cg_fx": ["fireflies"],
    },
    "travel_valley_road": {
        "family": "plain",
        "prompt": "sweeping prehistoric journey trail winding across a wide sunlit green-and-ochre valley toward distant blue mountains, drifting clouds, clear wide dirt road" + NOBODY,
        "ground_y": 0.85,
        "walk_x": [0.12, 0.88],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.05, 0.02, 0.90, 0.25], "amount": 0.95},
            {"type": "grass", "area": [0.0, 0.62, 1.0, 0.14], "amount": 0.85},
        ],
        "obstacles": [{"x": 0.76, "y": 0.81, "rx": 0.08, "ry": 0.042, "kind": "boulder"}],
        "props": [{"kind": "boulder", "x": 0.76, "y": 0.81, "height": 0.16}],
        "cg_fx": ["sun_shafts"],
    },
    "mountain_waterfall_cliff": {
        "family": "mountain",
        "prompt": "dramatic high prehistoric mountain cliff with a tall silver waterfall cascading down rocky ledges into a misty pool beside a stone trail" + NOBODY,
        "ground_y": 0.84,
        "water_y": 0.70,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "waterfall", "area": [0.54, 0.12, 0.24, 0.56], "amount": 1.0},
            {"type": "water", "direction": 0, "area": [0.0, 0.56, 1.0, 0.15], "amount": 0.85},
        ],
        "obstacles": [{"x": 0.20, "y": 0.80, "rx": 0.08, "ry": 0.042, "kind": "rock_pile"}],
        "props": [{"kind": "rock_pile", "x": 0.20, "y": 0.80, "height": 0.16}],
        "cg_fx": ["water_caustics"],
    },
    "hot_spring_oasis": {
        "family": "water",
        "prompt": "steaming prehistoric natural turquoise hot spring surrounded by smooth volcanic boulders, rising white steam wisps and lush tropical ferns" + NOBODY,
        "ground_y": 0.85,
        "water_y": 0.70,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "smoke", "area": [0.15, 0.34, 0.70, 0.32], "amount": 0.85},
            {"type": "water", "direction": 0, "area": [0.0, 0.56, 1.0, 0.15], "amount": 0.75},
        ],
        "obstacles": [],
        "props": [
            {"kind": "fern", "x": 0.14, "y": 0.74, "height": 0.18},
            {"kind": "fern", "x": 0.86, "y": 0.74, "height": 0.18},
        ],
        "cg_fx": ["sun_shafts"],
    },

    # ==================== 11 DISTINCT CAVE SCENES (ฉากในถ้ำ 11 แบบไม่ซ้ำกัน!) ====================
    "cave_in": {
        "family": "cave",
        "prompt": "inside a warm prehistoric cave home, arched cave doorway looking outside, wall torches, campfire on far left, reed sleeping mat on right, ochre cave paintings" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.17, 0.87],
        "indoor": True,
        "motion": [
            {"type": "fire", "area": [0.03, 0.56, 0.12, 0.28], "amount": 1.0},
            {"type": "smoke", "area": [0.04, 0.22, 0.12, 0.34], "amount": 0.8},
            {"type": "glow", "area": [0.02, 0.36, 0.45, 0.50], "amount": 0.75},
            {"type": "drip", "area": [0.35, 0.04, 0.35, 0.42], "amount": 0.55},
        ],
        "obstacles": [{"x": 0.08, "y": 0.84, "rx": 0.075, "ry": 0.045, "kind": "campfire"}],
        "props": [
            {"kind": "cave_painting", "x": 0.26, "y": 0.55, "height": 0.25},
            {"kind": "wall_torch", "x": 0.10, "y": 0.44, "height": 0.21},
            {"kind": "wall_torch", "x": 0.90, "y": 0.44, "height": 0.21},
            {"kind": "campfire", "x": 0.08, "y": 0.84, "height": 0.17},
            {"kind": "pot_group", "x": 0.50, "y": 0.73, "height": 0.14},
            {"kind": "weapon_rack", "x": 0.68, "y": 0.73, "height": 0.26},
            {"kind": "straw_bed", "x": 0.84, "y": 0.82, "height": 0.11},
        ],
        "cg_fx": ["campfire_glow"],
    },
    "cave_painting_wall": {
        "family": "cave",
        "prompt": "wide prehistoric cave gallery hall, giant red-ochre and charcoal murals of mammoths, handprints and hunters across flat sandstone wall, torchlight, flat stone floor" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.13, 0.87],
        "indoor": True,
        "motion": [
            {"type": "glow", "area": [0.08, 0.20, 0.84, 0.56], "amount": 0.8},
        ],
        "obstacles": [],
        "props": [
            {"kind": "cave_painting", "x": 0.30, "y": 0.54, "height": 0.28},
            {"kind": "cave_painting", "x": 0.68, "y": 0.54, "height": 0.28, "flip": True},
            {"kind": "wall_torch", "x": 0.12, "y": 0.44, "height": 0.22},
            {"kind": "wall_torch", "x": 0.88, "y": 0.44, "height": 0.22},
        ],
        "cg_fx": ["campfire_glow"],
    },
    "cave_deep": {
        "family": "cave",
        "prompt": "deep underground prehistoric cavern, hanging stalactites, glowing blue-amber crystals, wide stone floor" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.13, 0.86],
        "indoor": True,
        "motion": [
            {"type": "drip", "area": [0.15, 0.05, 0.70, 0.55], "amount": 0.85},
            {"type": "glow", "area": [0.22, 0.28, 0.55, 0.42], "amount": 0.85},
        ],
        "obstacles": [{"x": 0.82, "y": 0.80, "rx": 0.07, "ry": 0.04, "kind": "water_jar"}],
        "props": [
            {"kind": "wall_torch", "x": 0.14, "y": 0.46, "height": 0.22},
            {"kind": "water_jar", "x": 0.82, "y": 0.80, "height": 0.17},
        ],
        "cg_fx": ["dust_shafts"],
    },
    "cave_underground_pool": {
        "family": "cave",
        "prompt": "prehistoric subterranean cave grotto with glowing turquoise underground mineral lake behind a wide flat limestone ledge, ceiling light shaft" + NOBODY,
        "ground_y": 0.85,
        "water_y": 0.70,
        "walk_x": [0.13, 0.87],
        "indoor": True,
        "motion": [
            {"type": "water", "direction": 0, "area": [0.0, 0.54, 1.0, 0.16], "amount": 0.8},
            {"type": "drip", "area": [0.20, 0.04, 0.60, 0.50], "amount": 0.8},
        ],
        "obstacles": [{"x": 0.52, "y": 0.81, "rx": 0.085, "ry": 0.045, "kind": "boulder"}],
        "props": [{"kind": "boulder", "x": 0.52, "y": 0.81, "height": 0.17}],
        "cg_fx": ["water_caustics", "dust_shafts"],
    },
    "cave_sleeping_chamber": {
        "family": "cave",
        "prompt": "cozy prehistoric cave sleeping nook with soft fur bedding, straw mats, warm wall torches and curved sandstone ceiling" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": True,
        "motion": [
            {"type": "glow", "area": [0.05, 0.25, 0.90, 0.55], "amount": 0.8},
        ],
        "obstacles": [],
        "props": [
            {"kind": "wall_torch", "x": 0.14, "y": 0.44, "height": 0.21},
            {"kind": "wall_torch", "x": 0.86, "y": 0.44, "height": 0.21},
            {"kind": "fur_bed", "x": 0.28, "y": 0.82, "height": 0.13},
            {"kind": "straw_bed", "x": 0.54, "y": 0.83, "height": 0.12},
            {"kind": "fur_bed", "x": 0.78, "y": 0.82, "height": 0.13},
        ],
        "cg_fx": ["campfire_glow"],
    },
    "cave_kitchen_hearth": {
        "family": "cave",
        "prompt": "prehistoric indoor cave cooking hearth with central stone firepit, clay soup pot, hot stone grill, hanging smoked meat rack and clay jars" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": True,
        "motion": [
            {"type": "fire", "area": [0.42, 0.62, 0.16, 0.24], "amount": 1.0},
            {"type": "smoke", "area": [0.42, 0.20, 0.16, 0.42], "amount": 0.85},
            {"type": "glow", "area": [0.15, 0.30, 0.70, 0.55], "amount": 0.8},
        ],
        "obstacles": [{"x": 0.50, "y": 0.82, "rx": 0.085, "ry": 0.045, "kind": "cooking_pot"}],
        "props": [
            {"kind": "meat_rack", "x": 0.18, "y": 0.74, "height": 0.28},
            {"kind": "cooking_pot", "x": 0.50, "y": 0.82, "height": 0.20},
            {"kind": "stone_grill", "x": 0.76, "y": 0.77, "height": 0.19},
            {"kind": "pot_group", "x": 0.86, "y": 0.74, "height": 0.15},
            {"kind": "wall_torch", "x": 0.10, "y": 0.42, "height": 0.20},
        ],
        "cg_fx": ["campfire_glow"],
    },
    "cave_crystal_grotto": {
        "family": "cave",
        "prompt": "magical prehistoric crystal cavern glowing with giant cyan and violet amethyst crystal clusters, shimmering light shafts and flat stone floor" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": True,
        "motion": [
            {"type": "glow", "area": [0.10, 0.18, 0.80, 0.52], "amount": 0.95},
            {"type": "drip", "area": [0.22, 0.04, 0.56, 0.48], "amount": 0.75},
        ],
        "obstacles": [{"x": 0.48, "y": 0.80, "rx": 0.085, "ry": 0.045, "kind": "rock_pile"}],
        "props": [{"kind": "rock_pile", "x": 0.48, "y": 0.80, "height": 0.18}],
        "cg_fx": ["dust_shafts", "idea_sparkle"],
    },
    "cave_waterfall_cavern": {
        "family": "cave",
        "prompt": "subterranean prehistoric cave cavern with a glowing silver waterfall pouring from a ceiling opening into a clear cave pool behind a rocky path" + NOBODY,
        "ground_y": 0.85,
        "water_y": 0.70,
        "walk_x": [0.14, 0.86],
        "indoor": True,
        "motion": [
            {"type": "waterfall", "area": [0.36, 0.12, 0.24, 0.56], "amount": 1.0},
            {"type": "water", "direction": 0, "area": [0.0, 0.56, 1.0, 0.14], "amount": 0.85},
        ],
        "obstacles": [{"x": 0.66, "y": 0.81, "rx": 0.08, "ry": 0.042, "kind": "boulder"}],
        "props": [{"kind": "boulder", "x": 0.66, "y": 0.81, "height": 0.17}],
        "cg_fx": ["water_caustics"],
    },
    "cave_storage_vault": {
        "family": "cave",
        "prompt": "prehistoric cave supply chamber stocked with clay water jars, woven berry baskets, stacked firewood, stone table and spear weapon rack" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": True,
        "motion": [
            {"type": "glow", "area": [0.06, 0.22, 0.88, 0.50], "amount": 0.7},
        ],
        "obstacles": [{"x": 0.48, "y": 0.81, "rx": 0.075, "ry": 0.042, "kind": "storage_basket"}],
        "props": [
            {"kind": "weapon_rack", "x": 0.16, "y": 0.74, "height": 0.28},
            {"kind": "storage_basket", "x": 0.48, "y": 0.81, "height": 0.18},
            {"kind": "food_pile", "x": 0.72, "y": 0.76, "height": 0.18},
            {"kind": "log_pile", "x": 0.86, "y": 0.76, "height": 0.16},
            {"kind": "wall_torch", "x": 0.88, "y": 0.42, "height": 0.20},
        ],
        "cg_fx": ["campfire_glow"],
    },
    "cave_lookout_ledge": {
        "family": "cave",
        "prompt": "wide arched cave balcony opening overlooking a sweeping sunlit prehistoric valley, mountains and forest below, stone ledge floor" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": True,
        "motion": [
            {"type": "clouds", "area": [0.18, 0.18, 0.64, 0.22], "amount": 0.85},
            {"type": "glow", "area": [0.15, 0.25, 0.70, 0.50], "amount": 0.65},
        ],
        "obstacles": [],
        "props": [
            {"kind": "wall_torch", "x": 0.10, "y": 0.44, "height": 0.21},
            {"kind": "drum", "x": 0.82, "y": 0.76, "height": 0.18},
        ],
        "cg_fx": ["sun_shafts"],
    },
    "cave_mouth": {
        "family": "cave",
        "prompt": "outside a rocky prehistoric cave entrance mound on far right, stacked firewood pile, hide-drying rack on far left, wide open grassy plaza" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.18, 0.68],  # Keeps characters clear of left drying-rack & right rock cliff!
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.75, 0.28], "amount": 0.9},
            {"type": "cloth", "area": [0.03, 0.36, 0.16, 0.34], "amount": 0.75},
            {"type": "grass", "area": [0.02, 0.60, 0.60, 0.16], "amount": 0.85},
        ],
        "obstacles": [{"x": 0.66, "y": 0.75, "rx": 0.075, "ry": 0.04, "kind": "log_pile"}],
        "props": [
            {"kind": "drying_hide", "x": 0.09, "y": 0.76, "height": 0.26},
            {"kind": "log_pile", "x": 0.66, "y": 0.75, "height": 0.14},
        ],
        "cg_fx": ["sun_shafts"],
    },

    # ==================== 5 DISTINCT VILLAGE & CAMP SCENES ====================
    "camp_fire": {
        "family": "village",
        "prompt": "outdoor prehistoric tribe village camp clearing, laced hide teepee huts in background, central stone campfire, open dirt plaza" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.18, 0.82],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.26], "amount": 0.85},
            {"type": "fire", "area": [0.44, 0.56, 0.12, 0.26], "amount": 1.0},
            {"type": "smoke", "area": [0.44, 0.18, 0.14, 0.38], "amount": 0.9},
        ],
        "obstacles": [{"x": 0.50, "y": 0.80, "rx": 0.08, "ry": 0.045, "kind": "campfire"}],
        "props": [
            {"kind": "hut", "x": 0.10, "y": 0.71, "height": 0.42},
            {"kind": "campfire", "x": 0.50, "y": 0.80, "height": 0.17},
            {"kind": "hut", "x": 0.90, "y": 0.71, "height": 0.42},
        ],
        "cg_fx": ["campfire_glow"],
    },
    "village_huts": {
        "family": "village",
        "prompt": "prehistoric tribal village street lined with animal-hide teepee huts, meat-roasting rack and clay pots in midground, wide dirt walkway" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.26], "amount": 0.85},
            {"type": "smoke", "area": [0.35, 0.16, 0.24, 0.38], "amount": 0.8},
        ],
        "obstacles": [],
        "props": [
            {"kind": "hut", "x": 0.22, "y": 0.71, "height": 0.40},
            {"kind": "meat_rack", "x": 0.52, "y": 0.73, "height": 0.22},
            {"kind": "hut", "x": 0.80, "y": 0.71, "height": 0.40},
        ],
        "cg_fx": [],
    },
    "craft_yard": {
        "family": "village",
        "prompt": "prehistoric stone-tool workshop clearing, stone workbench, weapon rack of flint spears, hide stretching rack in background, wide flat dirt floor" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.26], "amount": 0.85},
            {"type": "cloth", "area": [0.72, 0.34, 0.22, 0.34], "amount": 0.75},
        ],
        "obstacles": [],
        "props": [
            {"kind": "weapon_rack", "x": 0.18, "y": 0.73, "height": 0.28},
            {"kind": "stone_table", "x": 0.48, "y": 0.73, "height": 0.18},
            {"kind": "drying_hide", "x": 0.82, "y": 0.73, "height": 0.28},
        ],
        "cg_fx": [],
    },
    "food_storage_camp": {
        "family": "village",
        "prompt": "prehistoric tribe food gathering and storage plaza, woven berry baskets, fish piles, clay cooking pots in midground, wide open ground" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.26], "amount": 0.85},
            {"type": "smoke", "area": [0.45, 0.24, 0.14, 0.36], "amount": 0.75},
        ],
        "obstacles": [],
        "props": [
            {"kind": "storage_basket", "x": 0.20, "y": 0.73, "height": 0.16},
            {"kind": "cooking_pot", "x": 0.50, "y": 0.73, "height": 0.18},
            {"kind": "food_pile", "x": 0.78, "y": 0.73, "height": 0.16},
        ],
        "cg_fx": [],
    },
    "totem_plaza": {
        "family": "village",
        "prompt": "prehistoric tribal gathering ceremonial plaza, mammoth-tusk monument and tribal drums in background, wide flat earth arena" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [{"type": "clouds", "area": [0.02, 0.02, 0.96, 0.28], "amount": 0.9}],
        "obstacles": [],
        "props": [
            {"kind": "drum", "x": 0.22, "y": 0.73, "height": 0.18},
            {"kind": "drum", "x": 0.78, "y": 0.73, "height": 0.18},
        ],
        "cg_fx": ["sun_shafts"],
    },

    # ==================== 6 DISTINCT WATER, RIVER & COAST SCENES ====================
    "river": {
        "family": "water",
        "prompt": "prehistoric river bank, sparkling flowing blue river across mid-ground, reeds, wide sandy bank in foreground" + NOBODY,
        "ground_y": 0.85,
        "water_y": 0.71,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.25], "amount": 0.85},
            {"type": "water", "direction": 0, "area": [0.0, 0.52, 1.0, 0.20], "amount": 0.95},
            {"type": "grass", "area": [0.02, 0.46, 0.96, 0.12], "amount": 0.85},
        ],
        "obstacles": [],
        "props": [{"kind": "rock_pile", "x": 0.12, "y": 0.75, "height": 0.15}],
        "cg_fx": ["water_caustics"],
    },
    "river_stepping_stones": {
        "family": "water",
        "prompt": "prehistoric rushing river crossing with giant flat stepping boulders in the water behind a wide pebble riverbank" + NOBODY,
        "ground_y": 0.85,
        "water_y": 0.71,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [
            {"type": "water", "direction": 180, "area": [0.0, 0.50, 1.0, 0.22], "amount": 1.0},
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.24], "amount": 0.9},
        ],
        "obstacles": [],
        "props": [
            {"kind": "rock_pile", "x": 0.28, "y": 0.68, "height": 0.14},
            {"kind": "rock_pile", "x": 0.66, "y": 0.68, "height": 0.14},
        ],
        "cg_fx": ["water_caustics"],
    },
    "waterfall": {
        "family": "water",
        "prompt": "prehistoric jungle waterfall cascading down rocky cliff into a clear swimming pool, mist, lush ferns, flat stone shore in foreground" + NOBODY,
        "ground_y": 0.85,
        "water_y": 0.73,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [
            {"type": "waterfall", "area": [0.36, 0.14, 0.26, 0.54], "amount": 1.0},
            {"type": "smoke", "area": [0.30, 0.54, 0.38, 0.18], "amount": 0.85, "color": [225, 240, 248]},
            {"type": "water", "direction": 0, "area": [0.0, 0.62, 1.0, 0.16], "amount": 0.9},
        ],
        "obstacles": [],
        "props": [{"kind": "fern", "x": 0.88, "y": 0.75, "height": 0.16}],
        "cg_fx": ["water_caustics"],
    },
    "lake": {
        "family": "water",
        "prompt": "wide calm prehistoric lake reflecting distant mountains, reeds along shore, wide pebble beach in lower foreground" + NOBODY,
        "ground_y": 0.85,
        "water_y": 0.70,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.28], "amount": 0.85},
            {"type": "water", "direction": 180, "area": [0.0, 0.48, 1.0, 0.24], "amount": 0.75},
        ],
        "obstacles": [],
        "props": [],
        "cg_fx": ["water_caustics"],
    },
    "swamp": {
        "family": "water",
        "prompt": "misty prehistoric swamp marshland, bare swamp trees at far edges, green marsh stream with cattail reeds and lilypads, wide muddy shore" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.15, 0.85],
        "indoor": False,
        "motion": [
            {"type": "smoke", "area": [0.0, 0.44, 1.0, 0.30], "amount": 0.85, "color": [196, 212, 206]},
            {"type": "ripple", "area": [0.0, 0.56, 1.0, 0.16], "amount": 0.8},
        ],
        "obstacles": [{"x": 0.50, "y": 0.79, "rx": 0.105, "ry": 0.048, "kind": "log"}],
        "props": [{"kind": "log", "x": 0.50, "y": 0.79, "height": 0.18}],
        "cg_fx": ["fireflies"],
    },
    "beach_coast": {
        "family": "water",
        "prompt": "prehistoric ocean coastline, rolling turquoise waves with white seafoam, wide sandy beach in foreground" + NOBODY,
        "ground_y": 0.85,
        "water_y": 0.69,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.0, 0.02, 1.0, 0.28], "amount": 0.9},
            {"type": "water", "direction": 90, "area": [0.0, 0.46, 1.0, 0.25], "amount": 0.95},
        ],
        "obstacles": [],
        "props": [],
        "cg_fx": ["water_caustics"],
    },

    # ==================== 4 DISTINCT PLAINS, SAVANNA & CANYON SCENES ====================
    "plain": {
        "family": "plain",
        "prompt": "wide golden prehistoric savanna plain, warm yellow sky with outlined clouds, distant hills, grass tufts, wide open sand-earth trail" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.13, 0.85],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.32], "amount": 0.95},
            {"type": "grass", "area": [0.0, 0.58, 1.0, 0.16], "amount": 0.9},
        ],
        "obstacles": [{"x": 0.91, "y": 0.78, "rx": 0.08, "ry": 0.045, "kind": "boulder"}],
        "props": [
            {"kind": "skull", "x": 0.10, "y": 0.78, "height": 0.09},
            {"kind": "boulder", "x": 0.91, "y": 0.78, "height": 0.20},
        ],
        "cg_fx": [],
    },
    "mammoth_steppe": {
        "family": "plain",
        "prompt": "vast prehistoric mammoth steppe grassland, rolling golden hills, scattered granite boulders in midground, wide open plain" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.30], "amount": 0.9},
            {"type": "grass", "area": [0.0, 0.56, 1.0, 0.18], "amount": 0.95},
        ],
        "obstacles": [],
        "props": [{"kind": "boulder", "x": 0.48, "y": 0.71, "height": 0.17}],
        "cg_fx": [],
    },
    "rocky_canyon": {
        "family": "plain",
        "prompt": "prehistoric red-ochre sandstone canyon pass, layered mesa cliffs rising behind a wide flat dusty canyon floor" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [{"type": "clouds", "area": [0.05, 0.02, 0.90, 0.24], "amount": 0.85}],
        "obstacles": [],
        "props": [{"kind": "rock_pile", "x": 0.82, "y": 0.74, "height": 0.16}],
        "cg_fx": ["dust"],
    },
    "flower_meadow": {
        "family": "plain",
        "prompt": "prehistoric wildflower meadow at the foot of green hills, colorful red and yellow prehistoric blossoms, butterflies, clear meadow path" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.12, 0.88],
        "indoor": False,
        "default_season": "spring",
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.28], "amount": 0.9},
            {"type": "grass", "area": [0.0, 0.56, 1.0, 0.18], "amount": 0.9},
        ],
        "obstacles": [],
        "props": [],
        "cg_fx": ["butterflies", "petals"],
    },

    # ==================== 3 DISTINCT MOUNTAIN & CLIFF SCENES ====================
    "mountain_trail": {
        "family": "mountain",
        "prompt": "sloping prehistoric rocky mountain trail ascending from left to right, rugged cliffs, drifting mountain clouds, wide sky" + NOBODY,
        "ground_y": 0.86,
        "slope": -0.16,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.0, 0.02, 1.0, 0.40], "amount": 1.0},
            {"type": "grass", "area": [0.05, 0.60, 0.85, 0.22], "amount": 0.8},
        ],
        "obstacles": [],
        "props": [{"kind": "rock_pile", "x": 0.16, "y": 0.88, "height": 0.14}],
        "cg_fx": ["sun_shafts"],
    },
    "cliff_peak": {
        "family": "mountain",
        "prompt": "dramatic flat rocky cliff summit overlooking a vast prehistoric valley and distant mountains, sea of clouds drifting below" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.0, 0.04, 1.0, 0.56], "amount": 1.0},
            {"type": "grass", "area": [0.04, 0.68, 0.65, 0.14], "amount": 0.85},
        ],
        "obstacles": [],
        "props": [],
        "cg_fx": ["sun_shafts"],
    },
    "sunset_ridge": {
        "family": "mountain",
        "prompt": "prehistoric hilltop ridge at golden-crimson sunset, glowing setting sun on horizon, purple-amber clouds, flat ridge path" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.13, 0.87],
        "indoor": False,
        "motion": [{"type": "clouds", "area": [0.0, 0.02, 1.0, 0.36], "amount": 0.9}],
        "obstacles": [],
        "props": [],
        "cg_fx": ["sun_shafts"],
    },

    # ==================== 2 DISTINCT VOLCANO SCENES ====================
    "volcano": {
        "family": "volcano",
        "prompt": "prehistoric volcanic badlands, central erupting volcano cone with glowing orange-yellow lava streams and billowing smoke puffs, dark basalt floor" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.15, 0.85],
        "indoor": False,
        "motion": [
            {"type": "fire", "area": [0.36, 0.20, 0.28, 0.42], "amount": 0.9},
            {"type": "smoke", "area": [0.40, 0.0, 0.26, 0.24], "amount": 1.0, "color": [128, 120, 114]},
            {"type": "glow", "area": [0.28, 0.18, 0.44, 0.48], "amount": 0.85},
        ],
        "obstacles": [{"x": 0.91, "y": 0.77, "rx": 0.08, "ry": 0.045, "kind": "boulder"}],
        "props": [{"kind": "boulder", "x": 0.91, "y": 0.77, "height": 0.20}],
        "cg_fx": ["embers", "heat_haze"],
    },
    "lava_cracks": {
        "family": "volcano",
        "prompt": "prehistoric obsidian ash plain with glowing orange magma fissures along the back horizon ridge, smoke plumes, safe flat dark rock path in foreground" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "glow", "area": [0.05, 0.48, 0.90, 0.24], "amount": 0.95},
            {"type": "smoke", "area": [0.15, 0.10, 0.70, 0.42], "amount": 0.85, "color": [118, 110, 108]},
        ],
        "obstacles": [],
        "props": [{"kind": "rock_pile", "x": 0.20, "y": 0.73, "height": 0.15}],
        "cg_fx": ["embers", "heat_haze"],
    },

    # ==================== 2 DISTINCT ICE-AGE WINTER SCENES ====================
    "snow_tundra": {
        "family": "winter",
        "prompt": "Ice Age snowy mountain hunting ground, snow-capped mountain peaks and pine trees behind horizon, wide snow-blanketed trail" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.15, 0.85],
        "indoor": False,
        "default_season": "winter",
        "motion": [
            {"type": "clouds", "area": [0.0, 0.02, 1.0, 0.28], "amount": 0.9},
            {"type": "tree", "area": [0.02, 0.22, 0.96, 0.46], "amount": 0.75},
        ],
        "obstacles": [],
        "props": [{"kind": "boulder", "x": 0.30, "y": 0.72, "height": 0.17}],
        "cg_fx": ["snow"],
    },
    "ice_glacier": {
        "family": "winter",
        "prompt": "prehistoric Ice Age towering blue-white glacier cliff wall and frozen icicles in background, flat packed-snow path in foreground" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "default_season": "winter",
        "motion": [
            {"type": "clouds", "area": [0.0, 0.02, 1.0, 0.26], "amount": 0.85},
            {"type": "twinkle", "area": [0.05, 0.24, 0.90, 0.42], "amount": 0.8},
        ],
        "obstacles": [],
        "props": [],
        "cg_fx": ["snow"],
    },

    # ==================== NIGHT CAMP & STARRY SKY ====================
    "night_sky": {
        "family": "night",
        "prompt": "prehistoric tribal night camp under a deep starry indigo sky, pine forest silhouette, laced hide teepees at far edges, central campfire" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.18, 0.82],
        "indoor": False,
        "motion": [
            {"type": "twinkle", "area": [0.02, 0.02, 0.96, 0.48], "amount": 1.0},
            {"type": "fire", "area": [0.44, 0.56, 0.12, 0.26], "amount": 1.0},
            {"type": "glow", "area": [0.30, 0.46, 0.40, 0.42], "amount": 0.85},
        ],
        "obstacles": [{"x": 0.50, "y": 0.80, "rx": 0.08, "ry": 0.045, "kind": "campfire"}],
        "props": [
            {"kind": "hut", "x": 0.09, "y": 0.71, "height": 0.43},
            {"kind": "campfire", "x": 0.50, "y": 0.80, "height": 0.17},
            {"kind": "drum", "x": 0.75, "y": 0.78, "height": 0.16},
            {"kind": "hut", "x": 0.91, "y": 0.71, "height": 0.43},
        ],
        "cg_fx": ["campfire_glow", "fireflies"],
    },

    # ==================== NEW SETTLEMENT, FARMING, PLAYGROUND & FLOOD SCENES (44 TOTAL!) ====================
    "home_construction": {
        "family": "village",
        "prompt": "sunny prehistoric open meadow outside the cave where cavemen are building a wooden house, timber frame, log pile, stone workbench" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [{"type": "clouds", "area": [0.02, 0.02, 0.96, 0.28], "amount": 0.9}],
        "obstacles": [],
        "props": [
            {"kind": "house_frame", "x": 0.52, "y": 0.72, "height": 0.48},
            {"kind": "log_pile", "x": 0.16, "y": 0.74, "height": 0.15},
            {"kind": "stone_table", "x": 0.84, "y": 0.74, "height": 0.18},
        ],
        "cg_fx": ["sun_shafts"],
    },
    "new_village": {
        "family": "village",
        "prompt": "cheerful Neolithic prehistoric village outside the cave with thatched wooden house, stilt house, bamboo fence and stone grill" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.26], "amount": 0.9},
            {"type": "smoke", "area": [0.44, 0.22, 0.16, 0.36], "amount": 0.8},
        ],
        "obstacles": [],
        "props": [
            {"kind": "wood_house", "x": 0.22, "y": 0.72, "height": 0.50},
            {"kind": "fence", "x": 0.52, "y": 0.72, "height": 0.16},
            {"kind": "stone_grill", "x": 0.52, "y": 0.76, "height": 0.17},
            {"kind": "stilt_house", "x": 0.80, "y": 0.72, "height": 0.54},
        ],
        "cg_fx": ["sun_shafts"],
    },
    "farm_field": {
        "family": "plain",
        "prompt": "prehistoric terraced farming plot with tilled crop beds, sprouting golden grain, scarecrow, fruit tree and wooden fence" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [
            {"type": "clouds", "area": [0.02, 0.02, 0.96, 0.26], "amount": 0.9},
            {"type": "grass", "area": [0.04, 0.56, 0.92, 0.22], "amount": 0.9},
        ],
        "obstacles": [],
        "props": [
            {"kind": "fruit_tree", "x": 0.14, "y": 0.72, "height": 0.56},
            {"kind": "crop_patch", "x": 0.44, "y": 0.74, "height": 0.16},
            {"kind": "crop_patch", "x": 0.70, "y": 0.74, "height": 0.16},
            {"kind": "scarecrow", "x": 0.86, "y": 0.72, "height": 0.30},
        ],
        "cg_fx": ["butterflies"],
    },
    "playground": {
        "family": "village",
        "prompt": "fun prehistoric village playground clearing with vine swing, log seesaw and smooth rock slide under blue sky" + NOBODY,
        "ground_y": 0.84,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "motion": [{"type": "clouds", "area": [0.02, 0.02, 0.96, 0.28], "amount": 0.9}],
        "obstacles": [],
        "props": [
            {"kind": "vine_swing", "x": 0.20, "y": 0.73, "height": 0.46},
            {"kind": "log_seesaw", "x": 0.52, "y": 0.75, "height": 0.20},
            {"kind": "rock_slide", "x": 0.82, "y": 0.73, "height": 0.40},
        ],
        "cg_fx": ["butterflies"],
    },
    "flooded_valley": {
        "family": "water",
        "prompt": "dramatic flooded prehistoric valley during heavy rainstorm, tall stilt house rising above surging floodwater" + NOBODY,
        "ground_y": 0.84,
        "water_y": 0.74,
        "walk_x": [0.14, 0.86],
        "indoor": False,
        "default_season": "rainy",
        "motion": [
            {"type": "water", "direction": 0, "area": [0.0, 0.54, 1.0, 0.30], "amount": 1.0},
        ],
        "obstacles": [],
        "props": [
            {"kind": "stilt_house", "x": 0.82, "y": 0.74, "height": 0.54},
        ],
        "cg_fx": ["flood", "rain"],
    },
}
# Clean alias so both 'forest' and 'forest_path' work seamlessly
PLACES["forest_path"] = PLACES["forest"]

FAMILIES = {}
for _k, _v in PLACES.items():
    if _k != "forest_path":
        FAMILIES.setdefault(_v.get("family", "plain"), []).append(_k)


def ground_y_at(place_key, x_norm, custom_ground_y=None):
    info = PLACES.get(place_key, PLACES["cave_in"])
    gy = float(custom_ground_y if custom_ground_y is not None else info.get("ground_y", 0.84))
    slope = float(info.get("slope", 0.0))
    return max(0.56, min(0.92, gy + slope * (x_norm - 0.35)))


def seasonal_prompt(place_key, base_prompt, season="summer"):
    info = PLACES.get(place_key, {})
    if info.get("indoor"):
        return base_prompt
    eff_season = info.get("default_season", season) or "summer"
    s_txt = SEASON_INFO.get(eff_season, SEASON_INFO["summer"])["prompt"]
    return f"{base_prompt}. Season/Atmosphere: {s_txt}"


# ---------------- Procedural Hand-Inked Cartoon Background Helpers ----------------

def _add_paper_texture(img, strength=5):
    h, w = img.shape[:2]
    rng = np.random.default_rng(42)
    n = rng.integers(-strength, strength + 1, (h // 2, w // 2), np.int16)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
    img[:] = np.clip(img.astype(np.int16) + n, 0, 255).astype(np.uint8)


def _draw_cloud(img, cx, cy, w_px, h_px, lw, fill=(252, 250, 244)):
    lobes = [
        (cx - int(w_px * 0.28), cy + int(h_px * 0.10), int(w_px * 0.26), int(h_px * 0.36)),
        (cx + int(w_px * 0.28), cy + int(h_px * 0.12), int(w_px * 0.24), int(h_px * 0.34)),
        (cx, cy - int(h_px * 0.06), int(w_px * 0.32), int(h_px * 0.46)),
    ]
    for lx, ly, rx, ry in lobes:
        cv2.ellipse(img, (lx, ly), (rx, ry), 0, 0, 360, INK, lw * 2 + 2, cv2.LINE_AA)
    cv2.rectangle(img, (cx - int(w_px * 0.34), cy + int(h_px * 0.05)), (cx + int(w_px * 0.34), cy + int(h_px * 0.42)), INK, lw * 2, cv2.LINE_AA)
    for lx, ly, rx, ry in lobes:
        cv2.ellipse(img, (lx, ly), (rx, ry), 0, 0, 360, fill, -1, cv2.LINE_AA)
    cv2.rectangle(img, (cx - int(w_px * 0.34), cy + int(h_px * 0.06)), (cx + int(w_px * 0.34), cy + int(h_px * 0.40)), fill, -1)
    cv2.line(img, (cx - int(w_px * 0.46), cy + int(h_px * 0.42)), (cx + int(w_px * 0.44), cy + int(h_px * 0.42)), INK, lw, cv2.LINE_AA)


def _draw_pine(img, cx, base_y, w_px, h_px, lw, col=(64, 118, 68)):
    tw = max(4, int(w_px * 0.14))
    cv2.rectangle(img, (cx - tw, base_y - int(h_px * 0.22)), (cx + tw, base_y), WOOD_COL, -1)
    cv2.rectangle(img, (cx - tw, base_y - int(h_px * 0.22)), (cx + tw, base_y), INK, lw)
    tiers = [
        (base_y - int(h_px * 0.18), base_y - int(h_px * 0.56), int(w_px * 0.52)),
        (base_y - int(h_px * 0.44), base_y - int(h_px * 0.78), int(w_px * 0.40)),
        (base_y - int(h_px * 0.66), base_y - h_px, int(w_px * 0.28)),
    ]
    for y_bot, y_top, hw in tiers:
        pts = np.array([[cx - hw, y_bot], [cx, y_top], [cx + hw, y_bot]], np.int32)
        cv2.fillPoly(img, [pts], col, cv2.LINE_AA)
        cv2.polylines(img, [pts], True, INK, lw, cv2.LINE_AA)


def _draw_lush_tree(img, cx, base_y, w_px, h_px, lw, leaf_col):
    tw = int(w_px * 0.13)
    trunk_top = base_y - int(h_px * 0.58)
    pts_t = np.array([[cx - int(tw * 1.3), base_y], [cx - tw, trunk_top], [cx + tw, trunk_top], [cx + int(tw * 1.3), base_y]], np.int32)
    cv2.fillPoly(img, [pts_t], WOOD_COL, cv2.LINE_AA)
    cv2.polylines(img, [pts_t], True, INK, lw, cv2.LINE_AA)
    cv2.line(img, (cx - tw // 3, base_y - 12), (cx - tw // 4, trunk_top + 20), WOOD_DARK, max(2, lw - 1), cv2.LINE_AA)
    cv2.line(img, (cx - tw // 2, trunk_top + 28), (cx - int(w_px * 0.24), trunk_top - 24), WOOD_COL, lw * 2, cv2.LINE_AA)
    cv2.line(img, (cx + tw // 2, trunk_top + 28), (cx + int(w_px * 0.24), trunk_top - 24), WOOD_COL, lw * 2, cv2.LINE_AA)
    cy_c = base_y - int(h_px * 0.75)
    lobes = [
        (cx - int(w_px * 0.26), cy_c + int(h_px * 0.06), int(w_px * 0.24), int(h_px * 0.15)),
        (cx + int(w_px * 0.26), cy_c + int(h_px * 0.06), int(w_px * 0.24), int(h_px * 0.15)),
        (cx - int(w_px * 0.16), cy_c - int(h_px * 0.08), int(w_px * 0.22), int(h_px * 0.15)),
        (cx + int(w_px * 0.16), cy_c - int(h_px * 0.08), int(w_px * 0.22), int(h_px * 0.15)),
        (cx, cy_c - int(h_px * 0.13), int(w_px * 0.26), int(h_px * 0.16)),
    ]
    for lx, ly, rx, ry in lobes:
        cv2.ellipse(img, (lx, ly), (rx, ry), 0, 0, 360, INK, lw * 2 + 2, cv2.LINE_AA)
    for lx, ly, rx, ry in lobes:
        cv2.ellipse(img, (lx, ly), (rx, ry), 0, 0, 360, leaf_col, -1, cv2.LINE_AA)
    hi_col = tuple(max(20, c - 22) for c in leaf_col)
    cv2.ellipse(img, (cx - int(w_px * 0.08), cy_c - int(h_px * 0.10)), (int(w_px * 0.12), int(h_px * 0.06)), 0, 195, 335, hi_col, max(2, lw - 1), cv2.LINE_AA)


def _decorate_ground(img, horizon_fn, W, H, ground_col, lw, grass_tufts=True, fg_blades=True, winter=False, flowers=False):
    rng = np.random.default_rng(108)
    patch_dark = tuple(max(15, c - 18) for c in ground_col)
    patch_light = tuple(min(252, c + 14) for c in ground_col)
    for _ in range(34):
        px = int(rng.uniform(20, W - 20))
        hy = horizon_fn(px / W)
        if hy >= H - 24:
            continue
        py = int(rng.uniform(hy + 14, H - 14))
        rx = int(rng.uniform(6, 18) * W / 1920 + 2)
        cv2.ellipse(img, (px, py), (rx, max(2, rx // 2)), 0, 0, 360, patch_dark if rng.random() < 0.6 else patch_light, -1, cv2.LINE_AA)
    for _ in range(14):
        px = int(rng.uniform(40, W - 40))
        hy = horizon_fn(px / W)
        if hy >= H - 30:
            continue
        py = int(rng.uniform(hy + 18, H - 24))
        rx = int(rng.uniform(6, 11) * W / 1920 + 2)
        cv2.ellipse(img, (px, py), (rx, max(2, int(rx * 0.6))), 0, 0, 360, (142, 136, 126), -1, cv2.LINE_AA)
        cv2.ellipse(img, (px, py), (rx, max(2, int(rx * 0.6))), 0, 0, 360, INK, max(1, lw // 2), cv2.LINE_AA)

    if grass_tufts and not winter:
        g_col = (74, 122, 48)
        for kx in range(18):
            gx = int(W * (0.03 + kx * 0.055))
            gy = horizon_fn(gx / W) + 4
            th = int(H * 0.034)
            pts = np.array([[gx - 16, gy], [gx - 22, gy - th], [gx - 7, gy - 4], [gx, gy - int(th * 1.2)],
                            [gx + 7, gy - 4], [gx + 20, gy - th], [gx + 15, gy]], np.int32)
            cv2.fillPoly(img, [pts], g_col, cv2.LINE_AA)
            cv2.polylines(img, [pts], True, INK, max(2, lw - 1), cv2.LINE_AA)
            if flowers and kx % 2 == 0:
                fc = (242, 92, 112) if kx % 4 == 0 else (252, 212, 68)
                cv2.circle(img, (gx, gy - int(th * 1.25)), max(3, int(6 * H / 1080)), fc, -1, cv2.LINE_AA)
                cv2.circle(img, (gx, gy - int(th * 1.25)), max(3, int(6 * H / 1080)), INK, max(1, lw // 2), cv2.LINE_AA)

    if fg_blades and not winter:
        fg_c = (62, 98, 40)
        for x_base in (*range(25, int(W * 0.22), int(max(24, W * 0.038))), *range(int(W * 0.78), W - 20, int(max(24, W * 0.038)))):
            bh = int(H * (0.052 + (x_base * 13 % 5) * 0.008))
            for dx_b, tilt in ((-10, -16), (4, 14)):
                pts = np.array([[x_base + dx_b - 7, H], [x_base + dx_b + tilt, H - bh], [x_base + dx_b + 7, H]], np.int32)
                cv2.fillPoly(img, [pts], fg_c, cv2.LINE_AA)
                cv2.polylines(img, [pts], True, INK, max(2, lw - 1), cv2.LINE_AA)


def _infer_custom_place(place_key):
    """Infinite Procedural Scene Resolver: ANY custom bg name gets its own matching biome & unique seeded layout (NEVER falls back to cave_in!)."""
    k = str(place_key).lower()
    if any(w in k for w in ("cave", "cavern", "grotto", "tunnel", "ถ้ำ")):
        return {"family": "cave", "indoor": ("mouth" not in k and "ปากถ้ำ" not in k), "ground_y": 0.84, "walk_x": [0.14, 0.86],
                "water_y": 0.70 if any(w in k for w in ("pool", "water", "สระ", "น้ำ")) else None}
    if any(w in k for w in ("snow", "ice", "winter", "glacier", "หิมะ", "น้ำแข็ง")):
        return {"family": "winter", "indoor": False, "ground_y": 0.84, "walk_x": [0.14, 0.86], "default_season": "winter"}
    if any(w in k for w in ("volcano", "lava", "magma", "ภูเขาไฟ", "ลาวา")):
        return {"family": "volcano", "indoor": False, "ground_y": 0.84, "walk_x": [0.14, 0.86]}
    if any(w in k for w in ("river", "lake", "stream", "waterfall", "pond", "beach", "sea", "coast", "swamp", "spring", "flood", "แม่น้ำ", "น้ำตก", "ลำธาร", "ทะเล", "บ่อน้ำ")):
        return {"family": "water", "indoor": False, "ground_y": 0.85, "water_y": 0.70, "walk_x": [0.14, 0.86]}
    if any(w in k for w in ("mountain", "cliff", "peak", "ridge", "hill", "canyon", "valley", "เขา", "ผา", "หุบ")):
        return {"family": "mountain", "indoor": False, "ground_y": 0.84, "walk_x": [0.14, 0.86]}
    if any(w in k for w in ("night", "moon", "star", "dark", "กลางคืน", "มืด")):
        return {"family": "night", "indoor": False, "ground_y": 0.84, "walk_x": [0.14, 0.86]}
    if any(w in k for w in ("village", "camp", "hut", "house", "farm", "plaza", "market", "หมู่บ้าน", "บ้าน", "ไร่", "แคมป์")):
        return {"family": "village", "indoor": False, "ground_y": 0.84, "walk_x": [0.14, 0.86]}
    if any(w in k for w in ("plain", "savanna", "steppe", "meadow", "grass", "road", "field", "ทุ่ง", "ถนน")):
        return {"family": "plain", "indoor": False, "ground_y": 0.84, "walk_x": [0.14, 0.86]}
    # Default to lush prehistoric forest/wilderness (NEVER cave_in!)
    return {"family": "forest", "indoor": False, "ground_y": 0.84, "walk_x": [0.14, 0.86]}


@lru_cache(maxsize=64)
def render_place(place_key, W, H, season="summer"):
    """Draw a rich multi-layered 2D cave-cartoon background plate for all 54+ presets AND unlimited custom bg names!"""
    if place_key in CUSTOM_PLACE_IMAGES and os.path.isfile(CUSTOM_PLACE_IMAGES[place_key]):
        from PIL import Image as _PILImage
        im = _PILImage.open(CUSTOM_PLACE_IMAGES[place_key]).convert("RGB")
        sc = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * sc), round(im.height * sc)), _PILImage.LANCZOS)
        x0, y0 = (im.width - W) // 2, (im.height - H) // 2
        return np.array(im.crop((x0, y0, x0 + W, y0 + H)))
    if place_key == "forest_path":
        place_key = "forest"
    is_custom = place_key not in PLACES
    info = PLACES[place_key] if not is_custom else _infer_custom_place(place_key)
    seed_val = sum((i + 1) * ord(ch) for i, ch in enumerate(str(place_key))) % 99991
    rng_p = np.random.default_rng(seed_val)
    eff_season = info.get("default_season", season) or "summer"
    img = np.zeros((H, W, 3), np.uint8)
    gy = int(H * info.get("ground_y", 0.84))
    horizon = int(gy - H * 0.14)
    lw = max(2, int(H / 260))

    # ---------------- INDOOR CAVES (10 distinct indoor cave interiors!) ----------------
    if info.get("indoor"):
        if place_key == "cave_crystal_grotto":
            deep, wall, floor = (54, 48, 86), (82, 74, 122), (88, 82, 114)
        elif place_key in ("cave_deep", "cave_underground_pool", "cave_waterfall_cavern"):
            deep, wall, floor = (78, 72, 76), (112, 100, 92), (110, 102, 94)
        elif place_key in ("cave_kitchen_hearth", "cave_sleeping_chamber"):
            deep, wall, floor = (128, 92, 66), (176, 134, 92), (156, 124, 92)
        else:
            deep, wall, floor = (142, 112, 82), (182, 146, 104), (164, 136, 102)
        img[:] = deep

        ridge = [(0, int(H * 0.24)), (int(W * 0.08), int(H * 0.12)), (int(W * 0.15), int(H * 0.26)),
                 (int(W * 0.22), int(H * 0.09)), (int(W * 0.30), int(H * 0.24)), (int(W * 0.38), int(H * 0.07)),
                 (int(W * 0.47), int(H * 0.21)), (int(W * 0.56), int(H * 0.08)), (int(W * 0.65), int(H * 0.23)),
                 (int(W * 0.74), int(H * 0.09)), (int(W * 0.83), int(H * 0.22)), (int(W * 0.91), int(H * 0.10)),
                 (W, int(H * 0.22)), (W, H), (0, H)]
        cv2.fillPoly(img, [np.array(ridge, np.int32)], wall, cv2.LINE_AA)
        cv2.polylines(img, [np.array(ridge[:-2], np.int32)], False, INK, lw + 2, cv2.LINE_AA)

        if place_key in ("cave_in", "cave_lookout_ledge"):
            ax0, ax1, ay0 = (int(W * 0.22), int(W * 0.78), int(H * 0.22)) if place_key == "cave_lookout_ledge" else (int(W * 0.54), int(W * 0.74), int(H * 0.30))
            arch_pts = np.array([[ax0, horizon], [ax0 + int((ax1 - ax0) * 0.12), int(H * 0.36)],
                                 [(ax0 + ax1) // 2, ay0], [ax1 - int((ax1 - ax0) * 0.12), int(H * 0.36)],
                                 [ax1, horizon]], np.int32)
            cv2.fillPoly(img, [arch_pts], (148, 202, 234), cv2.LINE_AA)
            hill_pts = np.array([[ax0 + 6, horizon], [(ax0 + ax1) // 2, int(H * 0.52)], [ax1 - 6, horizon]], np.int32)
            cv2.fillPoly(img, [hill_pts], (104, 152, 86), cv2.LINE_AA)
            cv2.polylines(img, [arch_pts], True, (86, 72, 60), lw * 3, cv2.LINE_AA)
            cv2.polylines(img, [arch_pts], True, INK, lw + 1, cv2.LINE_AA)
        elif place_key == "cave_painting_wall":
            for hx_p, hy_p in ((0.18, 0.34), (0.48, 0.30), (0.53, 0.36), (0.80, 0.33)):
                cv2.circle(img, (int(W * hx_p), int(H * hy_p)), int(H * 0.022), (168, 78, 42), -1, cv2.LINE_AA)
        elif place_key in ("cave_underground_pool", "cave_waterfall_cavern"):
            wy0, wy1 = int(H * 0.55), horizon + int(H * 0.02)
            cv2.rectangle(img, (0, wy0), (W, wy1), (64, 178, 186), -1)
            cv2.line(img, (0, wy0), (W, wy0), INK, lw)
            if place_key == "cave_waterfall_cavern":
                cv2.rectangle(img, (int(W * 0.38), int(H * 0.14)), (int(W * 0.56), wy1), (168, 232, 248), -1)
                cv2.line(img, (int(W * 0.38), int(H * 0.14)), (int(W * 0.38), wy1), INK, lw)
                cv2.line(img, (int(W * 0.56), int(H * 0.14)), (int(W * 0.56), wy1), INK, lw)
        elif place_key == "cave_crystal_grotto":
            # Giant glowing cyan & violet crystal clusters!
            for cx_c, cy_c, col_c in ((0.18, 0.44, (118, 226, 248)), (0.34, 0.38, (182, 134, 242)),
                                      (0.62, 0.42, (118, 226, 248)), (0.80, 0.36, (198, 148, 248))):
                pts = np.array([[int(W * cx_c - 32), horizon], [int(W * cx_c), int(H * cy_c)], [int(W * cx_c + 34), horizon]], np.int32)
                cv2.fillPoly(img, [pts], col_c, cv2.LINE_AA)
                cv2.polylines(img, [pts], True, INK, lw, cv2.LINE_AA)
        elif place_key == "cave_deep":
            for cx_c, cy_c in ((0.30, 0.54), (0.66, 0.50)):
                pts = np.array([[int(W * cx_c - 24), horizon], [int(W * cx_c), int(H * cy_c)], [int(W * cx_c + 26), horizon]], np.int32)
                cv2.fillPoly(img, [pts], (125, 215, 238), cv2.LINE_AA)
                cv2.polylines(img, [pts], True, INK, lw, cv2.LINE_AA)

        fl_pts = [(0, horizon), (int(W * 0.35), horizon - int(H * 0.01)), (int(W * 0.72), horizon + int(H * 0.015)), (W, horizon), (W, H), (0, H)]
        cv2.fillPoly(img, [np.array(fl_pts, np.int32)], floor, cv2.LINE_AA)
        cv2.polylines(img, [np.array(fl_pts[:4], np.int32)], False, INK, lw + 1, cv2.LINE_AA)
        _decorate_ground(img, lambda xn: horizon, W, H, floor, lw, grass_tufts=False, fg_blades=False)
        _add_paper_texture(img, 5)
        return img

    # ---------------- OUTDOOR SKY ----------------
    if place_key in ("night_sky", "night_forest"):
        sky_top, sky_bot = (20, 32, 68), (42, 60, 102)
    elif place_key in ("volcano", "lava_cracks"):
        sky_top, sky_bot = (138, 66, 52), (206, 118, 68)
    elif place_key == "sunset_ridge":
        sky_top, sky_bot = (128, 68, 126), (246, 152, 78)
    elif place_key in ("plain", "mammoth_steppe", "rocky_canyon"):
        sky_top, sky_bot = (244, 214, 152), (248, 228, 178)
    elif place_key == "swamp":
        sky_top, sky_bot = (158, 174, 162), (186, 198, 186)
    elif eff_season == "winter":
        sky_top, sky_bot = (144, 176, 206), (196, 216, 234)
    elif eff_season == "autumn":
        sky_top, sky_bot = (218, 146, 86), (246, 206, 142)
    elif eff_season == "rainy":
        sky_top, sky_bot = (114, 130, 148), (164, 178, 192)
    elif info.get("family") == "forest":
        sky_top, sky_bot = (176, 216, 198) if place_key != "forest_deep" else (96, 142, 116), (218, 238, 224)
    else:
        sky_top, sky_bot = (128, 192, 234), (198, 228, 246)

    y_grad = np.linspace(0, 1, horizon + 20, dtype=np.float32)[:, None, None]
    img[:horizon + 20] = (np.array(sky_top, np.float32) * (1 - y_grad) + np.array(sky_bot, np.float32) * y_grad).astype(np.uint8)

    if place_key in ("night_sky", "night_forest"):
        rng = np.random.default_rng(77)
        for sx_s, sy_s in zip(rng.integers(20, W - 20, 65), rng.integers(14, int(horizon * 0.85), 65)):
            sz = int(rng.integers(3, 8) * H / 1080 + 1)
            cv2.line(img, (int(sx_s - sz), int(sy_s)), (int(sx_s + sz), int(sy_s)), (238, 244, 255), 1, cv2.LINE_AA)
            cv2.line(img, (int(sx_s), int(sy_s - sz)), (int(sx_s), int(sy_s + sz)), (238, 244, 255), 1, cv2.LINE_AA)
        cv2.circle(img, (int(W * 0.82), int(H * 0.16)), int(H * 0.065), (254, 248, 202), -1, cv2.LINE_AA)
    elif info.get("family") != "forest" or place_key == "forest_clearing":
        if place_key in ("plain", "sunset_ridge"):
            sy_sun = int(H * (0.48 if place_key == "sunset_ridge" else 0.23))
            sc_sun = (255, 186, 88) if place_key == "sunset_ridge" else (250, 232, 138)
            cv2.circle(img, (int(W * (0.50 if place_key == "sunset_ridge" else 0.14)), sy_sun), int(H * 0.09), sc_sun, -1, cv2.LINE_AA)
        c_fill = (196, 204, 214) if eff_season == "rainy" else (252, 250, 244)
        for cx_c, cy_c, cw in ((0.26, 0.11, 0.15), (0.68, 0.10, 0.17), (0.87, 0.15, 0.12)):
            _draw_cloud(img, int(W * cx_c), int(H * cy_c), int(W * cw), int(H * 0.11), lw, c_fill)

    # ---------------- DISTINCT BIOME MID-GROUNDS (ALL 11 FORESTS LOOK VISUALLY UNIQUE!) ----------------
    if place_key == "bamboo_grove":
        # Distinct prehistoric bamboo forest: dozens of segmented green bamboo stalks + leaf clusters!
        cv2.rectangle(img, (0, int(H * 0.20)), (W, horizon), (138, 184, 132), -1)
        for kx in range(24):
            bx = int(W * (0.02 + kx * 0.042))
            bw = max(4, int(W * (0.008 if kx % 2 else 0.013)))
            col_b = (86, 152, 72) if kx % 2 else (112, 178, 86)
            cv2.rectangle(img, (bx - bw, 0), (bx + bw, horizon), col_b, -1)
            cv2.rectangle(img, (bx - bw, 0), (bx + bw, horizon), INK, max(1, lw - 1))
            for ny_seg in range(int(H * 0.08), horizon, int(H * 0.11)):
                cv2.line(img, (bx - bw - 2, ny_seg), (bx + bw + 2, ny_seg), INK, max(2, lw))

    elif place_key == "giant_mushroom_woods":
        # Distinct prehistoric giant mushroom & tree-fern forest!
        for kx in range(11):
            cv2.circle(img, (int(W * kx / 10.0), int(H * 0.34)), int(W * 0.085), (104, 152, 112), -1, cv2.LINE_AA)
        cv2.rectangle(img, (0, int(H * 0.34)), (W, horizon), (104, 152, 112), -1)
        for mx_n, mh_n, mr_n, mcol in ((0.14, 0.34, 0.09, (214, 78, 58)), (0.34, 0.24, 0.065, (232, 156, 56)),
                                       (0.64, 0.38, 0.105, (204, 68, 62)), (0.86, 0.28, 0.075, (226, 142, 54))):
            mx, mtop, mr = int(W * mx_n), horizon - int(H * mh_n), int(W * mr_n)
            sw_s = max(8, mr // 4)
            cv2.rectangle(img, (mx - sw_s, mtop), (mx + sw_s, horizon), (236, 224, 198), -1)
            cv2.rectangle(img, (mx - sw_s, mtop), (mx + sw_s, horizon), INK, lw)
            cv2.ellipse(img, (mx, mtop), (mr, int(mr * 0.52)), 0, 180, 360, mcol, -1, cv2.LINE_AA)
            cv2.ellipse(img, (mx, mtop), (mr, int(mr * 0.52)), 0, 180, 360, INK, lw + 1, cv2.LINE_AA)
            for dx_s in (-mr // 2, 0, mr // 2):
                cv2.circle(img, (mx + dx_s, mtop - int(mr * 0.20)), max(3, mr // 9), (250, 242, 220), -1, cv2.LINE_AA)

    elif place_key == "forest_deep":
        # Dark dense ancient redwood/banyan trunks + hanging liana vines!
        cv2.rectangle(img, (0, 0), (W, horizon), (62, 104, 78), -1)
        for kx, tx_n in enumerate((0.08, 0.26, 0.46, 0.68, 0.88)):
            tx, tw = int(W * tx_n), int(W * (0.045 if kx % 2 == 0 else 0.032))
            cv2.rectangle(img, (tx - tw, 0), (tx + tw, horizon), (96, 62, 38), -1)
            cv2.rectangle(img, (tx - tw, 0), (tx + tw, horizon), INK, lw + 1)
        for vx_n in (0.17, 0.36, 0.57, 0.78):
            pts_v = [(int(W * vx_n + math.sin(y_v / 35.0) * 14), y_v) for y_v in range(0, int(H * 0.48), 20)]
            cv2.polylines(img, [np.array(pts_v, np.int32)], False, (52, 92, 44), lw * 2, cv2.LINE_AA)

    elif place_key == "forest_clearing":
        # Open circular sunny meadow surrounded by distant ring of trees on left & right!
        mts = [(0, horizon), (int(W * 0.25), int(H * 0.54)), (int(W * 0.50), int(H * 0.60)), (int(W * 0.78), int(H * 0.52)), (W, horizon)]
        cv2.fillPoly(img, [np.array(mts, np.int32)], (134, 178, 122), cv2.LINE_AA)
        for tx_n in (0.05, 0.16, 0.84, 0.95):
            _draw_lush_tree(img, int(W * tx_n), horizon, int(W * 0.15), int(H * 0.56), lw, (86, 148, 66))

    elif place_key == "vine_bridge_jungle":
        # Misty gorge + braided vine bridge strung high behind a rocky jungle ledge!
        cv2.rectangle(img, (0, int(H * 0.36)), (W, horizon), (146, 182, 166), -1)
        for tx_n in (0.06, 0.94):
            _draw_lush_tree(img, int(W * tx_n), horizon, int(W * 0.17), int(H * 0.66), lw, (74, 134, 58))
        v_arc = [(int(W * (0.12 + 0.76 * k / 16)), int(H * (0.34 + 0.10 * math.sin(math.pi * k / 16)))) for k in range(17)]
        v_arc2 = [(x_v, y_v + int(H * 0.06)) for x_v, y_v in v_arc]
        cv2.polylines(img, [np.array(v_arc, np.int32)], False, WOOD_COL, lw * 2, cv2.LINE_AA)
        cv2.polylines(img, [np.array(v_arc2, np.int32)], False, WOOD_DARK, lw * 2, cv2.LINE_AA)
        for (x1_v, y1_v), (x2_v, y2_v) in zip(v_arc, v_arc2):
            cv2.line(img, (x1_v, y1_v), (x2_v, y2_v), ROPE_COL_BGR := (112, 156, 188), max(1, lw))

    elif place_key == "hollow_log_woods":
        for kx in range(11):
            cv2.circle(img, (int(W * kx / 10.0), int(H * 0.34)), int(W * 0.085), (108, 154, 96), -1, cv2.LINE_AA)
        cv2.rectangle(img, (0, int(H * 0.34)), (W, horizon), (108, 154, 96), -1)
        # Giant mossy fallen trunk resting right ON the back horizon (behind actors!)
        lx0, lx1, ly0 = int(W * 0.18), int(W * 0.82), horizon - int(H * 0.16)
        cv2.rectangle(img, (lx0, ly0), (lx1, horizon), (128, 84, 46), -1)
        cv2.rectangle(img, (lx0, ly0), (lx1, horizon), INK, lw + 1)
        cv2.ellipse(img, (lx1, (ly0 + horizon) // 2), (int(W * 0.035), (horizon - ly0) // 2), 0, 0, 360, (42, 28, 20), -1, cv2.LINE_AA)
        cv2.ellipse(img, (lx1, (ly0 + horizon) // 2), (int(W * 0.035), (horizon - ly0) // 2), 0, 0, 360, INK, lw + 1, cv2.LINE_AA)

    elif info.get("family") == "forest":
        # forest, forest_stream, jungle_canopy, autumn_woods, night_forest
        canopy_back = (168, 108, 56) if eff_season == "autumn" else ((44, 78, 82) if place_key == "night_forest" else (112, 158, 102))
        canopy_mid = (198, 116, 46) if eff_season == "autumn" else ((34, 62, 68) if place_key == "night_forest" else (96, 146, 82))
        for kx in range(11):
            cv2.circle(img, (int(W * kx / 10.0), int(H * 0.34)), int(W * 0.085), canopy_back, -1, cv2.LINE_AA)
        cv2.rectangle(img, (0, int(H * 0.34)), (W, horizon), canopy_back, -1)
        for kx in range(15):
            tx = int(W * (0.03 + kx * 0.068))
            tw = int(W * 0.011)
            cv2.rectangle(img, (tx - tw, int(H * 0.44)), (tx + tw, horizon), (124, 84, 52), -1)
            cv2.rectangle(img, (tx - tw, int(H * 0.44)), (tx + tw, horizon), INK, max(2, lw - 1))
        for kx in range(9):
            cx_m = int(W * (0.05 + kx * 0.115))
            cv2.circle(img, (cx_m, int(H * 0.38)), int(W * 0.072), canopy_mid, -1, cv2.LINE_AA)
        # Keep big framing trees strictly BEHIND horizon (base_y = horizon) at outer edges x=0.04 & 0.96 so nobody walks into them!
        if place_key in ("forest", "autumn_woods", "night_forest"):
            leaf_fg = (218, 122, 42) if eff_season == "autumn" else ((46, 84, 76) if place_key == "night_forest" else (78, 138, 62))
            _draw_lush_tree(img, int(W * 0.04), horizon, int(W * 0.16), int(H * 0.64), lw, leaf_fg)
            _draw_lush_tree(img, int(W * 0.96), horizon, int(W * 0.16), int(H * 0.64), lw, leaf_fg)

    elif place_key in ("volcano", "lava_cracks"):
        ridge_v = [(0, horizon), (int(W * 0.24), int(H * 0.56)), (int(W * 0.78), int(H * 0.54)), (W, horizon)]
        cv2.fillPoly(img, [np.array(ridge_v, np.int32)], (118, 86, 74), cv2.LINE_AA)
        cv2.polylines(img, [np.array(ridge_v, np.int32)], False, INK, lw, cv2.LINE_AA)
        if place_key == "volcano":
            v_cone = np.array([[int(W * 0.26), horizon], [int(W * 0.44), int(H * 0.20)],
                               [int(W * 0.58), int(H * 0.20)], [int(W * 0.78), horizon]], np.int32)
            cv2.fillPoly(img, [v_cone], (96, 74, 68), cv2.LINE_AA)
            cv2.polylines(img, [v_cone], True, INK, lw + 1, cv2.LINE_AA)
            lava1 = np.array([[int(W * 0.48), int(H * 0.21)], [int(W * 0.49), int(H * 0.38)], [int(W * 0.44), int(H * 0.60)]], np.int32)
            lava2 = np.array([[int(W * 0.54), int(H * 0.21)], [int(W * 0.58), int(H * 0.44)], [int(W * 0.62), int(H * 0.64)]], np.int32)
            for lv in (lava1, lava2):
                cv2.polylines(img, [lv], False, (244, 112, 34), lw * 5, cv2.LINE_AA)
                cv2.polylines(img, [lv], False, (255, 212, 74), lw * 2, cv2.LINE_AA)
            for sx_p, sy_p, sr in ((0.51, 0.16, 0.022), (0.52, 0.12, 0.030), (0.54, 0.07, 0.038)):
                cv2.circle(img, (int(W * sx_p), int(H * sy_p)), int(W * sr), (128, 122, 118), -1, cv2.LINE_AA)
                cv2.circle(img, (int(W * sx_p), int(H * sy_p)), int(W * sr), INK, lw, cv2.LINE_AA)
        else:
            for cx_l in (0.22, 0.52, 0.78):
                lv = np.array([[int(W * (cx_l - 0.08)), horizon], [int(W * cx_l), horizon - int(H * 0.05)], [int(W * (cx_l + 0.09)), horizon]], np.int32)
                cv2.polylines(img, [lv], False, (250, 126, 36), lw * 5, cv2.LINE_AA)

    elif place_key in ("snow_tundra", "ice_glacier"):
        if place_key == "ice_glacier":
            gl = np.array([[0, horizon], [0, int(H * 0.26)], [int(W * 0.22), int(H * 0.20)], [int(W * 0.48), int(H * 0.28)],
                           [int(W * 0.74), int(H * 0.18)], [W, int(H * 0.24)], [W, horizon]], np.int32)
            cv2.fillPoly(img, [gl], (208, 236, 250), cv2.LINE_AA)
            cv2.polylines(img, [gl], True, INK, lw + 1, cv2.LINE_AA)
        else:
            peaks = [
                [(int(W * 0.04), horizon), (int(W * 0.36), int(H * 0.22)), (int(W * 0.68), horizon)],
                [(int(W * 0.34), horizon), (int(W * 0.64), int(H * 0.26)), (int(W * 0.96), horizon)],
            ]
            for pk in peaks:
                cv2.fillPoly(img, [np.array(pk, np.int32)], (124, 134, 146), cv2.LINE_AA)
                cv2.polylines(img, [np.array(pk, np.int32)], True, INK, lw + 1, cv2.LINE_AA)
                tx, ty = pk[1]
                lx = int(tx - (tx - pk[0][0]) * 0.34)
                rx = int(tx + (pk[2][0] - tx) * 0.34)
                sy_c = int(ty + (horizon - ty) * 0.34)
                cap = np.array([[lx, sy_c], [tx, ty], [rx, sy_c], [int((tx + rx) / 2), sy_c + 14], [tx, sy_c - 6], [int((lx + tx) / 2), sy_c + 12]], np.int32)
                cv2.fillPoly(img, [cap], (250, 252, 255), cv2.LINE_AA)
                cv2.polylines(img, [cap], True, INK, lw, cv2.LINE_AA)
            # Pine trees stand BEHIND horizon so characters on the foreground snow trail never walk into them!
            for px_n, ph_n in ((0.06, 0.46), (0.76, 0.42), (0.94, 0.46)):
                _draw_pine(img, int(W * px_n), horizon, int(W * 0.13), int(H * ph_n), lw)

    elif place_key == "rocky_canyon":
        # Layered red-ochre canyon mesas on left & right behind horizon
        for m_pts in ([(0, horizon), (0, int(H * 0.22)), (int(W * 0.26), int(H * 0.22)), (int(W * 0.36), horizon)],
                      [(int(W * 0.62), horizon), (int(W * 0.72), int(H * 0.26)), (W, int(H * 0.26)), (W, horizon)]):
            cv2.fillPoly(img, [np.array(m_pts, np.int32)], (188, 106, 66), cv2.LINE_AA)
            cv2.polylines(img, [np.array(m_pts, np.int32)], True, INK, lw + 1, cv2.LINE_AA)

    elif place_key in ("night_sky", "camp_fire", "village_huts", "totem_plaza"):
        t_col = (26, 48, 54) if place_key == "night_sky" else (68, 114, 62)
        zig = [(0, horizon)] + [(int(W * kx / 25.0), horizon - int(H * (0.13 if kx % 2 == 0 else 0.04))) for kx in range(26)] + [(W, horizon)]
        cv2.fillPoly(img, [np.array(zig, np.int32)], t_col, cv2.LINE_AA)
        if place_key == "totem_plaza":
            # Mammoth-tusk ceremonial arch on center horizon
            cv2.ellipse(img, (W // 2, horizon), (int(W * 0.12), int(H * 0.26)), 0, 180, 360, BONE_COL, lw * 5, cv2.LINE_AA)
            cv2.ellipse(img, (W // 2, horizon), (int(W * 0.12), int(H * 0.26)), 0, 180, 360, INK, lw, cv2.LINE_AA)

    elif place_key == "swamp":
        wy0, wy1 = horizon - int(H * 0.12), horizon + int(H * 0.02)
        cv2.rectangle(img, (0, wy0), (W, wy1), (102, 158, 128), -1)
        cv2.line(img, (0, wy0), (W, wy0), INK, lw)
        for lx_p in (0.20, 0.36, 0.56, 0.78):
            cv2.ellipse(img, (int(W * lx_p), int((wy0 + wy1) * 0.5)), (int(W * 0.022), int(H * 0.010)), 0, 0, 360, (124, 178, 96), -1, cv2.LINE_AA)
            cv2.line(img, (int(W * lx_p), wy0 + 18), (int(W * lx_p), wy0 - int(H * 0.05)), INK, max(2, lw - 1))
            cv2.ellipse(img, (int(W * lx_p), wy0 - int(H * 0.04)), (5, 14), 0, 0, 360, (132, 76, 38), -1, cv2.LINE_AA)
        for tx_n in (0.04, 0.96):
            tx = int(W * tx_n)
            cv2.line(img, (tx, horizon), (tx, horizon - int(H * 0.32)), WOOD_DARK, lw * 4, cv2.LINE_AA)

    else:
        mt_col = (188, 146, 102) if info.get("family") == "plain" else (126, 152, 122)
        if is_custom:
            # Unique seeded mountain silhouette & distant trees for every custom bg key!
            mt_col = tuple(int(np.clip(c + int(rng_p.integers(-18, 19)), 40, 230)) for c in mt_col)
            mts = [(0, horizon)]
            for kx in range(1, 6):
                px_m = int(W * (kx / 6.0 + float(rng_p.uniform(-0.04, 0.04))))
                py_m = int(H * float(rng_p.uniform(0.38, 0.56)))
                mts.append((px_m, py_m))
            mts.append((W, horizon))
        else:
            mts = [(0, horizon), (int(W * 0.18), int(H * 0.48)), (int(W * 0.38), int(H * 0.56)),
                   (int(W * 0.58), int(H * 0.44)), (int(W * 0.76), int(H * 0.52)), (int(W * 0.90), int(H * 0.45)), (W, horizon)]
        cv2.fillPoly(img, [np.array(mts, np.int32)], mt_col, cv2.LINE_AA)
        cv2.polylines(img, [np.array(mts, np.int32)], False, INK, lw, cv2.LINE_AA)
        if is_custom and info.get("family") in ("forest", "village", "water"):
            leaf_c = (212, 118, 46) if eff_season == "autumn" else ((188, 212, 224) if eff_season == "winter" else (84, 142, 58))
            for tx_c in (float(rng_p.uniform(0.05, 0.14)), float(rng_p.uniform(0.86, 0.95))):
                _draw_lush_tree(img, int(W * tx_c), horizon + 4, int(W * 0.17), int(H * float(rng_p.uniform(0.42, 0.52))), lw, leaf_c)

    # Water band
    if info.get("water_y"):
        wy0 = int(H * (info["water_y"] - 0.15))
        wy1 = int(H * (info["water_y"] + 0.02))
        cv2.rectangle(img, (0, wy0), (W, wy1), (96, 174, 216), -1)
        cv2.line(img, (0, wy0), (W, wy0), INK, lw)
        for rx_w in range(40, W - 40, int(max(60, W * 0.09))):
            cv2.line(img, (rx_w, wy0 + int((wy1 - wy0) * 0.45)), (rx_w + 38, wy0 + int((wy1 - wy0) * 0.45)), (196, 234, 250), max(2, lw - 1), cv2.LINE_AA)
        if place_key in ("waterfall", "mountain_waterfall_cliff"):
            wx0_f = int(W * (0.54 if place_key == "mountain_waterfall_cliff" else 0.38))
            wx1_f = int(W * (0.74 if place_key == "mountain_waterfall_cliff" else 0.58))
            cv2.rectangle(img, (wx0_f, int(H * 0.14)), (wx1_f, wy1), (178, 228, 250), -1)
            cv2.line(img, (wx0_f, int(H * 0.14)), (wx0_f, wy1), INK, lw)
            cv2.line(img, (wx1_f, int(H * 0.14)), (wx1_f, wy1), INK, lw)

    # Special Tree-Branch Camp foreground (giant horizontal mossy bough for sleeping/sitting UP IN THE TREE!)
    if place_key == "tree_branch_camp":
        # Distant green treetop canopy below the branch!
        for cx_t in range(0, W + 120, int(max(90, W * 0.11))):
            cv2.circle(img, (cx_t, int(H * 0.72)), int(W * 0.09), (74, 126, 56), -1, cv2.LINE_AA)
            cv2.circle(img, (cx_t, int(H * 0.72)), int(W * 0.09), INK, lw, cv2.LINE_AA)
        # Giant sturdy horizontal tree branch spanning entire width at y = 0.76..0.94!
        by0, by1 = int(H * 0.76), int(H * 0.96)
        cv2.rectangle(img, (0, by0), (W, by1), (138, 88, 46), -1)
        cv2.line(img, (0, by0), (W, by0), INK, lw + 2)
        cv2.line(img, (0, by1), (W, by1), INK, lw + 2)
        for bx_l in range(40, W - 40, int(max(120, W * 0.14))):
            cv2.line(img, (bx_l, by0 + int(H * 0.07)), (bx_l + int(W * 0.08), by0 + int(H * 0.07)), WOOD_DARK, lw + 1)
            cv2.ellipse(img, (bx_l + 30, by0), (int(W * 0.04), int(H * 0.018)), 0, 0, 360, (96, 156, 62), -1, cv2.LINE_AA)
        # Leafy branches framing top corners
        for cx_top, cy_top in ((int(W * 0.06), int(H * 0.08)), (int(W * 0.94), int(H * 0.08))):
            cv2.circle(img, (cx_top, cy_top), int(W * 0.11), (82, 142, 58), -1, cv2.LINE_AA)
            cv2.circle(img, (cx_top, cy_top), int(W * 0.11), INK, lw + 1, cv2.LINE_AA)
        _add_paper_texture(img, 5)
        return img

    # ---------------- WALKABLE GROUND PLANE ----------------
    ground_col = (
        (238, 242, 246) if eff_season == "winter" else
        (92, 98, 92) if place_key == "night_forest" else
        (114, 102, 100) if place_key == "night_sky" else
        (146, 112, 92) if place_key in ("volcano", "lava_cracks") else
        (194, 126, 86) if place_key == "rocky_canyon" else
        (146, 134, 104) if place_key == "swamp" else
        (206, 176, 106) if info.get("family") == "plain" else
        (186, 142, 84) if eff_season == "autumn" else
        (166, 146, 98)
    )

    def h_fn(xn):
        return int((ground_y_at(place_key, xn) - 0.14) * H)

    g_pts = [(int(k_x / 12.0 * W), h_fn(k_x / 12.0)) for k_x in range(13)]
    cv2.fillPoly(img, [np.array(g_pts + [(W, H), (0, H)], np.int32)], ground_col, cv2.LINE_AA)
    cv2.polylines(img, [np.array(g_pts, np.int32)], False, INK, lw + 1, cv2.LINE_AA)

    _decorate_ground(
        img, h_fn, W, H, ground_col, lw,
        grass_tufts=info.get("family") in ("forest", "plain", "water", "village"),
        fg_blades=info.get("family") in ("forest", "water"),
        winter=(eff_season == "winter"),
        flowers=place_key in ("flower_meadow", "forest_clearing") or eff_season == "spring",
    )

    if place_key == "cave_mouth":
        mound = np.array([[int(W * 0.68), horizon + 8], [int(W * 0.72), int(H * 0.24)], [int(W * 0.86), int(H * 0.16)],
                          [W, int(H * 0.20)], [W, horizon + 12]], np.int32)
        cv2.fillPoly(img, [mound], (176, 144, 104), cv2.LINE_AA)
        cv2.polylines(img, [mound[:-1]], False, INK, lw + 2, cv2.LINE_AA)
        door = np.array([[int(W * 0.76), horizon + 10], [int(W * 0.78), int(H * 0.42)],
                         [int(W * 0.85), int(H * 0.34)], [int(W * 0.92), int(H * 0.44)], [int(W * 0.94), horizon + 10]], np.int32)
        cv2.fillPoly(img, [door], (36, 26, 20), cv2.LINE_AA)
        cv2.polylines(img, [door], True, INK, lw + 1, cv2.LINE_AA)

    _add_paper_texture(img, 5)
    return img
