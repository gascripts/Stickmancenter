"""Cut a narration script into dynamic prehistoric beats featuring 'ทุย' (thui):
- Routes beats across 39 diverse prehistoric locations (including 11 distinct forest sub-scenes!)
- Smart Biome-Family Director: when a story stays in the forest (or cave, village, river, plain, mountain, snow),
  automatically progresses across distinct sub-locations so the video NEVER gets stuck on one single background!
- Collision-safe, border-safe default actor staging + automatic rig-matched character prompts.
"""
import json
import os
import re

from . import creatures, stick, text, world

CPS = 11.0
STYLE = (
    "prehistoric cave stickman cartoon, flat 2D vector-hand-drawn look, thick dark-brown/black outlines, "
    "large pure-white perfectly round heads with expressive eyes, brows and mouths, thin solid-black stick arms and legs, "
    "ragged spotted animal-hide tunics, warm earthy ochre, forest green and sky palette, full bleed, no text, no 3D"
)
MARKS = re.compile(r"[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E\s]")


def weight(s):
    return len(MARKS.sub("", s))


def clean(raw):
    keep = [ln.strip() for ln in raw.splitlines()]
    return "\n".join(ln for ln in keep if not ln.startswith("[") and not re.fullmatch(r"\(.*เว้นจังหวะ.*\)", ln))


def _pieces(line, limit):
    for part in line.split():
        if weight(part) <= limit:
            yield part, " "
            continue
        toks, n = text.tokens(part), -(-weight(part) // int(limit * 0.75))
        size, cur = weight(part) / n, ""
        for tok in toks:
            if cur and weight(cur + tok) > size:
                yield cur, ""
                cur = tok
            else:
                cur += tok
        yield cur, " "


def beats(line, lo=2.0, hi=4.0):
    out, cur, sep = [], "", ""
    for piece, after in _pieces(line, hi * CPS):
        if cur and weight(cur + piece) > hi * CPS and weight(cur) >= lo * CPS * 0.7:
            out.append(cur)
            cur, sep = "", ""
        cur, sep = cur + sep + piece, after
        if weight(cur) >= (lo + hi) / 2 * CPS * 0.85:
            out.append(cur)
            cur, sep = "", ""
    if cur:
        if out and weight(cur) < lo * CPS and weight(out[-1] + cur) <= hi * CPS * 1.1:
            out[-1] += " " + cur
        else:
            out.append(cur)
    return out


ROLES = {
    "narrator": (
        "Orus", "narrator",
        "นักเล่าเรื่องอารมณ์ดีมีลูกเล่น เล่าเรื่องไอ้ทุยมนุษย์ถ้ำให้เพื่อนฟังข้างกองไฟ จังหวะกระชับ ทำเสียงสงสัย ตกใจ ประชดเบาๆ ตามเนื้อหา "
        "หยุดหนึ่งจังหวะที่ ... ก่อนปล่อยมุกหรือเฉลย ห้ามอ่านราบเรียบแบบอ่านข่าว ถ้าเนื้อหาจริงจังให้ลดความขำลง",
    ),
    "thui": ("Fenrir", "village", "ไอ้ทุย ตัวเอกหนุ่มยุคหิน มีหนวดบางๆ คาดผ้าแดง กวนๆ ซื่อปนฉลาด ตื่นเต้นง่าย โวยวายตลกเป็นธรรมชาติ"),
    "hero": ("Fenrir", "village", "ไอ้ทุย ตัวเอกหนุ่มยุคหิน มีหนวดบางๆ คาดผ้าแดง กวนๆ ซื่อปนฉลาด ตื่นเต้นง่าย"),
    "elder": ("Charon", "village", "ปู่ผู้เฒ่าประจำเผ่า เสียงแหบ พูดช้า ท่าทางรู้ดีไปทุกเรื่อง"),
    "grandpa": ("Charon", "village", "ปู่ไอ้ทุย เสียงแหบ อบอุ่น"),
    "grandma": ("Aoede", "village", "ย่าไอ้ทุย ใจดี ขี้บ่นน่ารัก"),
    "dad": ("Orus", "village", "พ่อไอ้ทุย เสียงทุ้ม แข็งแรง"),
    "mom": ("Kore", "village", "แม่ไอ้ทุย เสียงอบอุ่น รักครอบครัว"),
    "man": ("Enceladus", "village", "พรานหนุ่มเพื่อนไอ้ทุย พูดโผงผาง ขี้สงสัย"),
    "woman": ("Kore", "village", "เมียไอ้ทุย ฉลาด ทันคน แซวไอ้ทุยเก่ง"),
    "wife": ("Kore", "village", "เมียไอ้ทุย ฉลาด ทันคน แซวเก่ง"),
    "boy": ("Puck", "village", "ลูกชายไอ้ทุย ซน ช่างถาม ตื่นเต้น"),
    "son": ("Puck", "village", "ลูกชายไอ้ทุย ซน ช่างถาม"),
    "girl": ("Leda", "village", "ลูกสาวไอ้ทุย เสียงใส ช่างสังเกต"),
    "daughter": ("Leda", "village", "ลูกสาวไอ้ทุย เสียงใส"),
    "baby": ("Leda", "village", "เบบี้ยุคหิน เสียงอ้อแอ้สดใส"),
    "chief": ("Charon", "village", "หัวหน้าเผ่า เสียงกังวาน น่าเกรงขาม"),
    "shaman": ("Charon", "ghost", "หมอผีประจำเผ่า เสียงลึกลับ"),
    "rival_chief": ("Fenrir", "village", "หัวหน้าเผ่าคู่แข่ง ดุดัน ท้าทาย"),
    "rival_warrior": ("Enceladus", "village", "นักรบต่างเผ่า เสียงห้าว"),
    "forest_tribe": ("Kore", "village", "ชนเผ่าป่า รักธรรมชาติ"),
    "ice_tribe": ("Enceladus", "village", "ชนเผ่าหิมะ เสียงเข้ม"),
    "trader": ("Puck", "village", "พ่อค้าต่างเผ่า ช่างเจรจา ขายของเก่ง"),
    "ghost": ("Aoede", "ghost", "เสียงลึกลับก้องถ้ำ กระซิบช้า"),
}
ROLE_ALIASES = {
    "ผู้เล่าเรื่อง": "narrator", "ผู้บรรยาย": "narrator",
    "ไอ้ทุย": "thui", "ทุย": "thui", "ไอ้ถุย": "thui", "ถุย": "thui",
    "เมีย": "wife", "ญา": "wife", "ภรรยา": "wife",
    "พ่อ": "dad", "พ่อทุย": "dad", "แม่": "mom", "แม่ทุย": "mom",
    "ปู่": "elder", "ปู่ผู้เฒ่า": "elder", "ผู้เฒ่า": "elder",
    "ลูก": "son", "ลูกชาย": "son", "เจ้าปุ๊": "son", "ปุ๊": "son",
    "ลูกสาว": "daughter", "เจ้าปิ๋ว": "daughter", "ปิ๋ว": "daughter",
    "หัวหน้าเผ่า": "chief", "หมอผี": "shaman",
}
TAG = re.compile(r"^@([\w\u0E00-\u0E7F]+)\s*:?\s*")
SPEAKER_HEADER = re.compile(r"^([\w\u0E00-\u0E7F]+)\s*:\s*$")
EPISODE_HEADER = re.compile(r"^EP\.?\s*\d+", re.IGNORECASE)

CAST = ("thui", "man", "woman", "elder", "boy", "girl")

# Wide 26-scene journey rotation across all biomes
JOURNEY_PLACES = (
    "cave_mouth", "forest", "forest_clearing", "river", "camp_fire",
    "plain", "forest_deep", "mountain_trail", "village_huts", "forest_stream",
    "mammoth_steppe", "bamboo_grove", "waterfall", "cave_in", "flower_meadow",
    "rocky_canyon", "hollow_log_woods", "lake", "cliff_peak", "craft_yard",
    "giant_mushroom_woods", "river_stepping_stones", "sunset_ridge", "vine_bridge_jungle",
    "beach_coast", "night_sky",
)

# Activity-only default places: ONLY used if no location is active yet!
# Never teleports characters OUT of their current biome (e.g. drumming in a cave stays in the cave, NOT totem_plaza!).
ACTIVITY_DEFAULT_PLACES = (
    (("ทำอาหาร", "ทำกับข้าว", "ต้มซุป", "คนหม้อ", "ย่างเนื้อ", "ปิ้งย่าง", "ปรุงอาหาร", "ปรุงรส", "หั่นเนื้อ", "เตรียมวัตถุดิบ", "หุงข้าว", "ผัด", "แกง", "ก่อไฟ", "ปั่นไฟ"), "camp_fire"),
    (("ลับขวาน", "ทำอาวุธ", "โต๊ะหิน", "กะเทาะหิน", "ประดิษฐ์"), "craft_yard"),
    (("ตีกลอง", "ดวล"), "totem_plaza"),
)

# Exact geographic sub-location keywords (ONLY real places!)
EXACT_PLACE_KEYWORDS = (
    (("สร้างบ้าน", "ต่อบ้าน", "โครงบ้าน", "ตอกไม้"), "home_construction"),
    (("บ้านไม้", "ออกจากถ้ำ", "บ้านใหม่", "หมู่บ้านใหม่", "ที่อยู่อาศัย"), "new_village"),
    (("ปลูกพืช", "ปลูกผัก", "ทำนา", "ไร่นา", "แปลงผัก", "พรวนดิน", "รดน้ำ", "เก็บเกี่ยว", "เกี่ยวข้าว", "หยอดเมล็ด"), "farm_field"),
    (("เครื่องเล่น", "ชิงช้า", "ไม้กระดก", "สไลเดอร์", "สนามเด็กเล่น"), "playground"),
    (("น้ำท่วม", "น้ำหลาก", "ท่วม"), "flooded_valley"),
    (("ในครัว", "ครัวหน้าถ้ำ", "ลานก่อไฟ", "รอบกองไฟ"), "camp_fire"),
    (("นอนบนต้นไม้", "นอนบนกิ่งไม้", "บนกิ่งไม้", "กิ่งไม้ใหญ่", "ยอดไม้ใหญ่", "บ้านบนต้นไม้"), "tree_branch_camp"),
    (("บ่อน้ำพุร้อน", "น้ำพุร้อน", "ออนเซ็น"), "hot_spring_oasis"),
    (("น้ำตกบนเขา", "น้ำตกภูเขา", "ผาน้ำตก"), "mountain_waterfall_cliff"),
    (("ออกเดินทาง", "เดินทางไกล", "ข้ามหุบเขา", "เส้นทางเดิน"), "travel_valley_road"),
    (("ปีนต้นไม้", "บนต้นไม้", "กิ่งไม้"), "jungle_canopy"),
    (("ป่าไผ่", "กอไผ่", "ไม้ไผ่", "ยอดไผ่"), "bamboo_grove"),
    (("เห็ด", "ดงเห็ด"), "giant_mushroom_woods"),
    (("สะพานเถาวัลย์", "เถาวัลย์", "หุบเหว"), "vine_bridge_jungle"),
    (("โพรงไม้", "โพรงซุง", "ขอนไม้", "ซุงล้ม"), "hollow_log_woods"),
    (("ลำธาร", "ห้วย"), "forest_stream"),
    (("ป่ามืด", "ป่ากลางคืน"), "night_forest"),
    (("ป่าลึก", "ดงดิบ", "ป่าทึบ", "หลงป่า"), "forest_deep"),
    (("ลานป่า", "ชายป่า", "ทุ่งในป่า", "ป่าโปร่ง"), "forest_clearing"),
    (("ใบไม้ร่วง", "ฤดูใบไม้ร่วง", "ใบไม้เปลี่ยนสี"), "autumn_woods"),
    (("น้ำตก",), "waterfall"),
    (("ข้ามแม่น้ำ", "แก่งหิน", "โขดหินในน้ำ"), "river_stepping_stones"),
    (("ทะเลสาบ",), "lake"),
    (("หนองน้ำ", "บึง"), "swamp"),
    (("ทะเล", "ชายหาด", "คลื่น"), "beach_coast"),
    (("สระในถ้ำ", "น้ำใต้ดิน", "สระน้ำมรกต"), "cave_underground_pool"),
    (("น้ำตกในถ้ำ", "ถ้ำน้ำตก"), "cave_waterfall_cavern"),
    (("ถ้ำคริสตัล", "ผลึกคริสตัล", "คริสตัล"), "cave_crystal_grotto"),
    (("ห้องนอนในถ้ำ", "ปูเสื่อฟาง", "ผ้าห่มหนังสัตว์", "มุมนอนในถ้ำ"), "cave_sleeping_chamber"),
    (("ครัวในถ้ำ", "ต้มซุปในถ้ำ", "ก่อไฟในถ้ำ", "โถงถ้ำที่พัก"), "cave_kitchen_hearth"),
    (("ห้องเก็บเสบียงในถ้ำ", "ชั้นวางหอก", "เก็บของในถ้ำ"), "cave_storage_vault"),
    (("ระเบียงถ้ำ", "ชมวิวปากถ้ำ", "มองเห็นหุบเขา"), "cave_lookout_ledge"),
    (("วาดผนัง", "ภาพวาดผนังถ้ำ", "กำแพงถ้ำ"), "cave_painting_wall"),
    (("ถ้ำลึก", "หินงอก"), "cave_deep"),
    (("หน้าถ้ำ", "ปากถ้ำ"), "cave_mouth"),
    (("ธารน้ำแข็ง", "กำแพงน้ำแข็ง"), "ice_glacier"),
    (("หุบผา", "หุบเขาหิน", "แคนยอน", "แผ่นดินไหว"), "rocky_canyon"),
    (("ทุ่งดอกไม้", "ดอกไม้บาน"), "flower_meadow"),
    (("ยอดเขา", "หน้าผา", "ยอดผา"), "cliff_peak"),
    (("อาทิตย์ตก", "เย็นย่ำ", "พลบค่ำ"), "sunset_ridge"),
    (("รอยแยก", "แผ่นดินแยก"), "lava_cracks"),
    (("เก็บเสบียง", "กองเสบียง"), "food_storage_camp"),
    (("ลานพิธี", "ชนเผ่าคู่แข่ง"), "totem_plaza"),
)

# Biome-family keywords: rotates across sub-scenes of that family ONLY when exploring/traveling!
FAMILY_KEYWORDS = (
    (("ป่า", "ดง", "พุ่มไม้", "ต้นไม้", "เดินป่า", "ของป่า", "เก็บผลไม้", "เบอร์รี่"), "forest"),
    (("ว่ายน้ำ", "จมน้ำ", "ดำน้ำ", "แม่น้ำ", "ริมน้ำ", "จับปลา", "ตกปลา", "แทงปลา"), "water"),
    (("ในถ้ำ", "ถ้ำ", "นอนกรน", "นอนหลับ", "เข้านอน", "ตื่นนอน", "ผี"), "cave"),
    (("หมู่บ้าน", "เผ่า", "รอบกองไฟ", "แคมป์", "กระโจม"), "village"),
    (("หิมะ", "หนาว", "น้ำแข็ง", "ฤดูหนาว"), "winter"),
    (("ภูเขาไฟ", "ลาวา"), "volcano"),
    (("ขึ้นเขา", "ปีนเขา", "ภูเขา", "ทางชัน"), "mountain"),
    (("ดาว", "กลางคืน", "ดึก", "พระจันทร์"), "night"),
    (("ทุ่ง", "ล่า", "แมมมอธ"), "plain"),
)

TRAVEL_CUES = ("ออกเดินทาง", "เดินทาง", "เดินต่อไป", "เดินไปถึง", "ไปถึง", "มาถึง", "วันต่อมา", "ต่อมา", "เช้าวันรุ่งขึ้น", "ตกเย็น", "ตกค่ำ")

CONTINUOUS_ACTIVITIES = (
    "cook", "stir_pot", "grill", "eat", "drink", "sleep", "build", "plant", "water_plant",
    "hoe", "harvest", "fish", "fish_catch", "knap", "paint", "firemake", "sew", "drum",
    "warm_hands", "fight", "duel", "ride", "drive", "swing_play", "seesaw_play", "slide_play",
)

MENTIONED_CAST = (
    (("ญา", "เมีย", "ภรรยา"), "wife"),
    (("พ่อทุย", "พ่อของ", "คุณพ่อ", "พ่อ"), "dad"),
    (("แม่ทุย", "แม่ของ", "คุณแม่", "แม่"), "mom"),
    (("เจ้าปิ๋ว", "ปิ๋ว", "ลูกสาว"), "daughter"),
    (("เจ้าปุ๊", "ปุ๊", "ลูกชาย", "ลูกๆ"), "son"),
    (("ปู่ผู้เฒ่า", "ปู่", "ผู้เฒ่า", "ลุง"), "elder"),
    (("คุณย่า", "คุณยาย", "ย่าทุย", "ยายทุย"), "grandma"),
    (("หัวหน้าเผ่าคู่แข่ง", "ชนเผ่าคู่แข่ง", "ศัตรู"), "rival_chief"),
    (("นักรบต่างเผ่า",), "rival_warrior"),
    (("ชนเผ่าป่า", "ต่างถิ่น"), "forest_tribe"),
    (("หัวหน้าเผ่า",), "chief"),
    (("หมอผี",), "shaman"),
    (("พ่อค้า",), "trader"),
)

GROUP_CUES = (
    "ทุกคน", "ครอบครัว", "ทั้งครอบครัว", "ล้อมวง", "ด้วยกัน", "พร้อมหน้า",
    "พวกเรา", "เรียงแถว", "ช่วยกัน", "กอดกัน", "ทั้งสองฝ่าย", "เจ็ดคน",
)
GIANT_ANIMAL_CUES = (
    "ตัวมหึมา", "มหึมา", "ยักษ์", "ตัวใหญ่", "อย่างกับภูเขา", "เบ้อเริ่ม",
    "ใหญ่กว่า", "ดึกดำบรรพ์", "ร่างยักษ์", "ตัวโต", "คำราม", "กระโจน",
)
CHILD_IDS = ("son", "daughter", "boy", "girl", "baby")
CUSTOM_ACTION_KEYWORDS = []
CUSTOM_HOLD_KEYWORDS = []

# Safe neutral sub-scenes for automatic rotation (NEVER injects unmentioned specialty props like
# fallen logs, campfires, giant mushrooms, bamboo, crystals, or totem plazas unless the script mentions them!)
FAMILY_ROTATION = {
    "forest": ["forest", "forest_clearing", "forest_deep"],
    "cave": ["cave_in", "cave_lookout_ledge", "cave_mouth"],
    "village": ["village_huts", "new_village"],
    "water": ["river", "lake"],
    "plain": ["plain", "travel_valley_road", "flower_meadow"],
    "mountain": ["mountain_trail", "cliff_peak", "sunset_ridge"],
    "volcano": ["volcano", "lava_cracks"],
    "winter": ["snow_tundra", "ice_glacier"],
    "night": ["night_sky", "night_forest"],
}

SEASON_KEYWORDS = (
    (("หิมะ", "ฤดูหนาว", "หนาวสั่น", "น้ำแข็ง"), "winter"),
    (("ใบไม้ร่วง", "ฤดูใบไม้ร่วง", "ใบไม้เปลี่ยนสี"), "autumn"),
    (("ดอกไม้", "ฤดูใบไม้ผลิ", "ผลิบาน"), "spring"),
    (("ฝนตก", "พายุ", "หน้าฝน", "ฤดูฝน"), "rainy"),
    (("แล้ง", "ร้อนจัด", "แห้งแล้ง"), "dry"),
    (("ฤดูร้อน", "แดดจ้า"), "summer"),
)

ANIMAL_KEYWORDS = (
    (("แมมมอธ", "ช้าง"), "mammoth"),
    (("เสือ", "เขี้ยวดาบ"), "sabertooth"),
    (("แรด",), "woolly_rhino"),
    (("ไดโนเสาร์", "ทีเร็กซ์"), "trex"),
    (("คอยาว",), "bronto"),
    (("นกยักษ์",), "pterosaur"),
    (("หมูป่า", "หมู"), "boar"),
    (("กวาง",), "deer"),
    (("หมาป่า", "หมา"), "wolf"),
    (("หมี",), "bear"),
    (("ลิงป่า", "ฝูงลิง", "เจ้าลิง", "ลิงตัว"), "monkey"),
    (("กระต่าย",), "rabbit"),
    (("จระเข้",), "crocodile"),
    (("งู",), "snake"),
    (("กบ",), "frog"),
    (("ค้างคาว",), "bat"),
    (("นกแก้ว", "นกเลี้ยง"), "pet_bird"),
    (("เจ้าด่าง", "หมาถ้ำ", "หมาเลี้ยง", "หมาคู่ใจ", "ลูกหมา", "สัตว์เลี้ยง"), "cave_dog"),
    (("ลูกไดโนเสาร์",), "baby_dino"),
    (("ลูกหมู",), "pet_boar"),
    (("ลูกช้าง", "ลูกแมมมอธ"), "pet_mammoth"),
    (("นกป่า", "ฝูงนก", "นกบน", "นกบิน"), "bird"),
)


class _SceneDirector:
    """Stateful 1:1 narration-to-scene director: keeps scene & activity continuity while varying outdoor exploration."""

    def __init__(self):
        self.cur_family = None
        self.cur_season = None
        self.cursors = {fam: 0 for fam in FAMILY_ROTATION}
        self.journey_idx = 0
        self.last_place = None
        self.streak = 0
        self.last_activity = None
        self.last_hold = None
        self.activity_ttl = 0

    def _next_in_family(self, fam):
        pool = FAMILY_ROTATION[fam]
        for _ in range(len(pool)):
            pick = pool[self.cursors[fam] % len(pool)]
            self.cursors[fam] += 1
            if pick != self.last_place or len(pool) == 1:
                return pick
        return pool[0]

    def pick(self, t, n):
        chosen = None
        travel_cue = any(w in t for w in TRAVEL_CUES)
        # Strip negated places ("ไม่มีถ้ำ", "ไม่มีบ้านไม้", "ไม่มีบ้าน") & "ครอบครัว" so they don't false-match!
        t_pos = re.sub(r"ไม่มี(ถ้ำ|บ้านไม้|บ้าน|หลังคา|กำแพงหิน)", "", t).replace("ครอบครัว", "")

        # 1. Exact sub-scene / activity-place match (1:1 with narration!)
        for words, pl in EXACT_PLACE_KEYWORDS:
            if any(w in t_pos for w in words):
                chosen = pl
                self.cur_family = world.PLACES[pl].get("family", "village")
                break

        # 2. Broad biome-family match (strip compound animal names like หมูป่า/หมาป่า so they don't false-match ป่า!)
        if chosen is None:
            t_loc = t_pos.replace("หมูป่า", "").replace("หมาป่า", "").replace("เนื้อป่า", "")
            for words, fam in FAMILY_KEYWORDS:
                if any(w in t_loc for w in words):
                    self.cur_family = fam
                    # Stay on same sub-scene if it's already in this family & < 2 beats, else advance inside SAME family
                    if self.last_place and world.PLACES.get(self.last_place, {}).get("family") == fam and self.streak < 2 and not travel_cue:
                        chosen = self.last_place
                    else:
                        chosen = self._next_in_family(fam)
                    break

        # 3. Stay in the CURRENT scene for strict 1:1 continuity!
        #    Only switch to another neutral angle of the SAME family when the script signals travel or stays 4+ beats.
        if chosen is None and self.last_place is not None:
            if travel_cue and self.cur_family in FAMILY_ROTATION:
                chosen = self._next_in_family(self.cur_family)
            elif self.cur_family in ("forest", "plain", "mountain") and self.streak >= 4:
                chosen = self._next_in_family(self.cur_family)
            else:
                chosen = self.last_place

        # 4. Very first shot with no location keyword yet -> check activity default place or cave_mouth
        if chosen is None:
            for words, pl in ACTIVITY_DEFAULT_PLACES:
                if any(w in t_pos for w in words):
                    chosen = pl
                    self.cur_family = world.PLACES[pl].get("family", "village")
                    break
        if chosen is None:
            chosen = "cave_mouth"
            self.cur_family = "cave"

        if chosen == self.last_place:
            self.streak += 1
        else:
            self.last_place = chosen
            self.streak = 1
            self.last_activity = None
            self.activity_ttl = 0
        return chosen


def _detect_season(t):
    for words, sn in SEASON_KEYWORDS:
        if any(w in t for w in words):
            return sn
    return None


def _detect_action_mood_hold(t, n):
    action, mood, hold, sfx, fx = None, "flat", None, [], []

    if any(w in t for w in ("หัวเราะ", "ขำ", "ฮ่าๆ", "ตลก")):
        mood, action = "laugh", "laugh"
    elif any(w in t for w in ("รัก", "หลง", "หัวใจ", "สวยจัง")):
        mood = "love"
    elif any(w in t for w in ("แหวะ", "เหม็น", "ขยะแขยง")):
        mood = "disgust"
    elif any(w in t for w in ("ตื่นเต้น", "ว้าว", "แจ๋ว")):
        mood = "excited"
    elif any(w in t for w in ("ร้องไห้", "น้ำตา", "ฟูมฟาย")):
        mood, action = "cry", "cry"
    elif any(w in t for w in ("เศร้า", "เสียใจ", "น้อยใจ", "โดนดุ")):
        mood = "sad"
    elif any(w in t for w in ("กลัว", "สั่น", "ขนลุก")):
        mood = "scared"
    elif any(w in t for w in ("ตกใจ", "ช็อก", "เฮ้ย", "ซวย", "ผี", "ระวัง")):
        mood, action, fx = "shock", "panic", ["comic_impact"]
    elif any(w in t for w in ("โกรธ", "โมโห", "เดือด", "ด่า", "โกง")):
        mood = "angry"
    elif any(w in t for w in ("เหนื่อย", "เพลีย", "ถอนหายใจ")):
        mood = "tired"
    elif any(w in t for w in ("เครียด", "ปวดหัว", "หนี้", "ท้อ")):
        mood = "stress"
    elif any(w in t for w in ("งง", "สงสัย", "ทำไม", "อะไรนะ")):
        mood = "confused"
    elif any(w in t for w in ("ดีใจ", "สำเร็จ", "รวย", "เย้", "สุดยอด")):
        mood = "happy"
    elif any(w in t for w in ("ยิ้ม", "สบาย", "ชิล")):
        mood = "smile"

    # Check custom learned Thai keywords first!
    for ck in CUSTOM_ACTION_KEYWORDS:
        if any(w in t for w in ck.get("words", [])):
            action = ck.get("action") or action
            if ck.get("hold"):
                hold = ck["hold"]
            break

    # Explicit 1:1 activity detection (ordered from most specific to general!)
    t_no_q = t.replace("ทำอะไรกิน", "").replace("อะไรกิน", "").replace("หลังกิน", "")
    t_no_yang = t.replace("อย่าง", "")
    if action is not None:
        pass
    elif "วาดภาพ" in t or "วาดรูป" in t or "แปรง" in t:
        action, hold = "paint", "brush"
    elif "เต้นรำ" in t or "เต้น" in t:
        action = "dance"
    elif "แล่" in t or "หั่น" in t or "เตรียมวัตถุดิบ" in t:
        action, hold = "cut", "knife"
    elif any(w in t for w in ("ทำอาหาร", "ทำกับข้าว", "ต้มซุป", "ต้ม", "คนหม้อ", "ปรุง", "หุงข้าว", "ผัด", "แกง")):
        action, hold = "stir_pot", "ladle"
    elif any(w in t_no_q for w in ("กิน", "ทาน", "เคี้ยว", "อร่อย", "ชิม", "อิ่ม")):
        action, hold = "eat", ("fish" if "ปลา" in t else "berries" if "ผลไม้" in t or "เบอร์รี่" in t else "meat")
    elif any(w in t_no_yang for w in ("ปิ้ง", "ย่าง", "ทอด")):
        action, hold = "grill", ("fish" if "ปลา" in t else "meat")
    elif "ขยี้ตาตื่น" in t or "ขยี้ตา" in t:
        action = "rub_eyes"
    elif "ตื่นนอน" in t or "ตื่น" in t or "บิดขี้เกียจ" in t:
        action = "stretch" if "บิดขี้เกียจ" in t else "wake_up"
    elif any(w in t for w in ("นอน", "หลับ", "กรน", "ฝัน")):
        action = "sleep"
    elif "หาว" in t or "ง่วง" in t:
        action = "yawn"
    elif "ล้างหน้า" in t or "อาบน้ำ" in t:
        action = "wash"
    elif "กุมขมับ" in t or "เซ็ง" in t:
        action = "facepalm"
    elif any(w in t for w in ("ดื่ม", "ซด", "หิวน้ำ")):
        action, hold = "drink", ("waterskin" if "ถุงน้ำ" in t else "bowl")
    elif "ปั่นไฟ" in t or "จุดไฟ" in t or "ก่อไฟ" in t:
        action = "firemake"
    elif "เย็บ" in t:
        action = "sew"
    elif "ตีกลอง" in t or "กลอง" in t:
        action = "drum"
    elif "ตกปลา" in t or "เบ็ด" in t:
        action, hold = "fish", "rod"
    elif "ลับขวาน" in t or "กะเทาะหิน" in t or "ประดิษฐ์" in t:
        action, hold = "knap", "hammer"
    elif "แทง" in t and "ปลา" not in t:
        action, hold = "stab", "spear"
    elif "ว่ายน้ำ" in t or "จมน้ำ" in t:
        action = "swim"
    elif "ปีนต้นไม้" in t or "ขึ้นต้นไม้" in t:
        action = "climb_tree"
    elif any(w in t for w in ("ปีนเขา", "ขึ้นเขา", "ขึ้นภูเขา", "ทางชัน")):
        action, hold = "climb_mountain", "stick"
    elif "คลาน" in t:
        action = "crawl"
    elif "ซ่อน" in t or "แอบ" in t:
        action = "hide"
    elif any(w in t for w in ("หมอบ", "ย่อง")):
        action = "sneak"
    elif "ส่ายหัว" in t or "ไม่เอา" in t or "ไม่ใช่" in t:
        action = "shake_head"
    elif "หัน" in t or "เหลียว" in t:
        action = "look_back"
    elif "กระโดด" in t:
        action = "jump"
    elif "เต้น" in t:
        action = "dance"
    elif "แบก" in t or "ขนซุง" in t:
        action, hold = "carry", "log"
    elif any(w in t for w in ("ขวาน", "ตัดไม้", "ฟัน")):
        action, hold = "chop", "axe"
    elif "ค้อน" in t:
        action, hold = "knap", "hammer"
    elif "มีด" in t:
        hold = "knife"
    elif "ธนู" in t:
        action, hold = "shoot", "bow"
    elif any(w in t for w in ("หอก", "ล่า", "พุ่ง")):
        action, hold = "throw", "spear"
    elif "ฉมวก" in t or "แทงปลา" in t:
        action, hold = "fish_catch", "harpoon"
    elif any(w in t for w in ("สะดุด", "ล้มหน้าทิ่ม", "หล่นตุ๊บ", "ตกต้นไม้", "ชนพุ่มไม้")):
        action, mood, fx = "trip", "shock", ["comic_impact"]
    elif any(w in t for w in ("โบกคบเพลิง", "แกว่งไฟ", "ไล่สัตว์ร้าย", "โบกไปมา")):
        action, hold, mood = "wave_torch", "torch", "determined"
    elif any(w in t for w in ("ไม้พาย", "พายแพ", "จ้วงพาย", "คัดท้าย")):
        action, hold = "paddle", "stick"
    elif any(w in t for w in ("กอดอก",)):
        action, mood = "arms_crossed", "determined"
    elif any(w in t for w in ("เท้าสะเอว", "มั่นใจเกินร้อย")):
        action, mood = "hands_on_hips", "proud"
    elif any(w in t for w in ("กอดกัน", "กอดแม่", "กอดคอ", "โอบ")):
        action = "hug"
    elif any(w in t for w in ("หนาวสั่น", "ตัวสั่น", "ฟันกระทบ")):
        action, mood = "shiver", "scared"
    elif any(w in t for w in ("ยักไหล่",)):
        action, mood = "shrug", "confused"
    elif any(w in t for w in ("ปรบมือ", "ตบมือ")):
        action, mood = "clap", "happy"
    elif any(w in t for w in ("ไหว้", "ขอบคุณ", "ขอร้อง")):
        action, mood = "wai", "smile"
    elif any(w in t for w in ("ยื่นมือดึง", "ประคอง", "ส่งมือดึง")):
        action = "reach"
    elif any(w in t for w in ("แบกคน", "แบกปู่", "แบกเพื่อน", "ขึ้นหลัง", "ขี่หลัง")):
        action = "carry_person"
    elif any(w in t for w in ("อุ้มลูก", "อุ้มเจ้า", "อุ้มเด็ก", "อุ้ม")):
        action = "carry_child"
    elif any(w in t for w in ("แบก", "ขนซุง", "ขนฟืน", "ขนของ")):
        action = "carry"
        hold = "firewood" if "ฟืน" in t else ("rock" if "หิน" in t else ("basket" if "ตะกร้า" in t else "log"))
    elif any(w in t for w in ("ปาดเหงื่อ", "หอบหายใจ", "เหนื่อยแทบขาดใจ")):
        action, mood = "wipe_sweat", "tired"
    elif any(w in t for w in ("ชูปลาอวด", "อวด", "ภาคภูมิใจ")):
        action, mood = "present", "proud"
    elif any(w in t for w in ("กระซิบ",)):
        action = "whisper"
    elif any(w in t for w in ("แหงนมอง", "มองขึ้น", "ชี้ขึ้น", "ดูบนฟ้า")):
        action = "point_up"
    elif "กระบอง" in t or "ทุบ" in t:
        action, hold = "swing_club", "club"
    elif "คบเพลิง" in t:
        hold = "torch"
        if "ตีกลอง" in t or "กลอง" in t:
            action = "drum"
    elif "กิ่งไม้" in t or "ท่อนไม้" in t or "ฟืน" in t:
        hold = "firewood" if "ฟืน" in t else "stick"
    elif "ตะกร้า" in t or "เก็บผลไม้" in t or "เก็บเบอร์รี่" in t or "เก็บเห็ด" in t:
        action, hold = action or "gather", ("basket" if "ตะกร้า" in t or "เห็ด" in t else "berries")
    elif "วาด" in t:
        action, hold = "paint", "brush"
    elif "ผิงไฟ" in t:
        action = "warm_hands"
    elif "สร้างบ้าน" in t or "สร้างเพิง" in t or "ตอกไม้" in t or "ตอกหลัก" in t or "ซ่อม" in t:
        action, hold, sfx = "build", "hammer", ["hammer"]
    elif "ปลูก" in t or "หยอดเมล็ด" in t:
        action, hold = "plant", "seed_pouch"
    elif "รดน้ำ" in t:
        action, hold = "water_plant", "waterskin"
    elif "เก็บเกี่ยว" in t or "เกี่ยวข้าว" in t:
        action, hold = "harvest", "wheat"
    elif "พรวนดิน" in t or "จอบ" in t:
        action, hold = "hoe", "hoe"
    elif any(w in t for w in ("ต่อสู้", "ชก", "ต่อย", "สู้กัน", "ดวล")):
        action, mood, fx, sfx = ("duel" if "ดวล" in t else "fight"), "angry", ["comic_impact"], ["punch"]
    elif "เตะ" in t or "ถีบ" in t:
        action, mood, fx, sfx = "kick", "angry", ["comic_impact"], ["punch"]
    elif "แผ่นดินไหว" in t or "แผ่นดินสั่น" in t or "หินถล่ม" in t:
        action, mood, fx, sfx = "panic", "shock", ["earthquake"], ["earthquake"]
    elif "น้ำท่วม" in t or "น้ำหลาก" in t or "น้ำป่า" in t:
        fx, sfx = ["flood", "rain"], ["flood"]
    elif any(w in t for w in ("วิ่งหนี", "วิ่ง", "รีบหนี", "หนีตาย", "ไล่ตาม")):
        action = "run"
        if "หนี" in t and mood == "flat":
            mood = "scared"
    elif any(w in t for w in ("ออกเดินทาง", "เดินทาง", "เดินป่า", "เดินเข้า", "เดินไป", "เดินมา", "เดินข้าม", "เดินเล่น", "เดินเรียงแถว", "เดินนำ", "เดิน")):
        action = "walk"
    elif any(w in t for w in ("นั่งคุย", "นั่งพัก", "นั่งกอด", "นั่ง")):
        action = "sit"
    elif any(w in t for w in ("คิดออก", "วางแผน", "ปิ๊งไอเดีย", "คิด")):
        action = "think"
    elif any(w in t for w in ("ชี้", "ดูนั่น", "มองดู")):
        action = "point"
    elif any(w in t for w in ("ทักทาย", "โบกมือ", "สวัสดี", "บ๊ายบาย")):
        action = "wave"

    # Check custom learned named held items FIRST (e.g. "ค้อนฟ้าผ่า" -> hold="hammer_faapha"!)
    for ck_words, ck_iid in CUSTOM_HOLD_KEYWORDS:
        if any(w in t for w in ck_words):
            hold = ck_iid
            break

    # 1:1 Explicit Held-Item Detection (overrides generic tool when user explicitly says "หยิบ/ถือ/ชู + สิ่งของ"!)
    explicit_pick = any(w in t for w in ("หยิบ", "ถือ", "ชู", "คว้า"))
    if not hold or (explicit_pick and hold in ("ladle", "stick")):
        has_meat = any(w in t for w in ("เนื้อสัตว์", "เนื้อหมู", "เนื้อย่าง", "เนื้อกวาง", "เนื้อแมมมอธ", "ชิ้นเนื้อ", "เนื้อ"))
        has_fish = "ปลา" in t
        if has_meat and (not has_fish or t.find("เนื้อ") < t.find("ปลา")):
            hold = "meat"
            if explicit_pick and action == "stir_pot":
                action = "cook"
        elif has_fish:
            hold = "fish"
        elif any(w in t for w in ("เบอร์รี่", "ผลไม้")):
            hold = "berries"
        elif "ตะกร้า" in t or "เห็ด" in t:
            hold = "basket"
        elif "คบเพลิง" in t or ("ไฟ" in t and "คบ" in t):
            hold = "torch"
        elif "ขวาน" in t:
            hold = "axe"
        elif "ฉมวก" in t:
            hold = "harpoon"
        elif "หอก" in t:
            hold = "spear"
        elif "กระบอง" in t:
            hold = "club"
        elif "โล่" in t:
            hold = "shield"
        elif "มีด" in t:
            hold = "knife"
        elif "ไม้เท้า" in t:
            hold = "stick"
        elif "หินเรืองแสง" in t or "มือถือ" in t:
            hold, fx = "glowing_stone", ["idea_sparkle"]
    if not action and hold and any(w in t for w in ("หยิบ", "ถือ", "จับ", "คว้า", "เอา")):
        action = "present" if any(w in t for w in ("อวด", "ชู")) else "talk"

    if any(w in t for w in ("น้ำท่วม", "น้ำหลาก", "น้ำป่า")):
        for ef in ("flood", "rain"):
            if ef not in fx:
                fx.append(ef)
        if "flood" not in sfx:
            sfx.append("flood")
    if any(w in t for w in ("พายุฝน", "ฟ้าแลบ", "ฟ้าร้อง", "พายุ")):
        for ef in ("rain", "lightning"):
            if ef not in fx:
                fx.append(ef)
    elif "ฝนตก" in t and "rain" not in fx:
        fx.append("rain")
    if ("หิ่งห้อย" in t or "แสงจันทร์" in t) and "fireflies" not in fx:
        fx.append("fireflies")

    # Kill boring deadpan "flat" monotony: infer lively storytelling mood from punctuation & beat energy!
    if mood == "flat":
        if "!" in t:
            mood = "excited"
        elif "?" in t or "ไหม" in t or "เหรอ" in t:
            mood = "confused"
        elif "..." in t:
            mood = "determined"
        else:
            mood = ("smile", "determined", "happy", "proud", "smile", "confused")[n % 6]

    return action, mood, hold, sfx, fx


def _actor_entry(cid, action, x, mood="flat", hold=None, flip=False, to_x=None, vehicle=None, mount=None, toy=None):
    ent = {"id": cid, "action": action, "x": round(x, 3), "mood": mood}
    if cid in CHILD_IDS:
        ent["height"] = 0.34
    if hold:
        ent["hold"] = hold
    if flip:
        ent["flip"] = True
    if to_x is not None:
        ent["to_x"] = round(to_x, 3)
    if vehicle:
        ent["vehicle"] = vehicle
    if mount:
        ent["mount"] = mount
    if toy:
        ent["toy"] = toy
    return ent


def _shot(n, role, t, director):
    """1:1 narration-matched, multi-actor family/group, giant-beast, zero-walk-in-place staging."""
    who = "thui" if role in ("narrator", "ghost", "hero", "thui") else role
    place = director.pick(t, n)
    det_season = _detect_season(t)
    if det_season:
        director.cur_season = det_season
    season = director.cur_season
    act_override, mood, hold, sfx, cg_fx = _detect_action_mood_hold(t, n)

    # Collect ALL explicitly mentioned characters in this beat (strip longer titles first so หัวหน้าเผ่าคู่แข่ง != chief!)
    mentioned = []
    t_cast = t
    for words, cid in MENTIONED_CAST:
        if cid != who and cid not in mentioned and any(w in t_cast for w in words):
            mentioned.append(cid)
            for w in words:
                t_cast = t_cast.replace(w, "")
    is_group = any(w in t for w in GROUP_CUES) or len(mentioned) >= 2
    if is_group:
        # Fill out the core family roster (4 actors cleanly spaced) when narration says "ทุกคน/ครอบครัว/ล้อมวง/ด้วยกัน"!
        for fam_id in ("wife", "dad", "son", "daughter", "mom", "elder"):
            if len(mentioned) >= 3:
                break
            if fam_id != who and fam_id not in mentioned:
                mentioned.append(fam_id)
    mentioned = mentioned[:4]  # max 5 total actors (who + 4) so nobody crowds!

    # Respect biome walkable horizontal corridor so nobody spawns near cliff walls or edge trees
    wx_lo, wx_hi = world.PLACES.get(place, {}).get("walk_x", [0.16, 0.84])
    left_slot = max(0.22, wx_lo + 0.06)
    right_slot = min(0.76, wx_hi - 0.06)
    mid_slot = 0.5 * (left_slot + right_slot)

    # Detect DIY vehicles, animal riding, and playground toys! (strip กำแพง so it never false-matches แพ!)
    t_veh = t.replace("กำแพง", "").replace("แพง", "")
    vehicle = None
    if any(w in t_veh for w in ("รถเข็น", "รถประดิษฐ์", "รถล้อหิน")):
        vehicle = "stone_bike" if "จักรยาน" in t_veh else "stone_cart"
    elif "แพซุง" in t_veh or "ล่องแพ" in t_veh or "บนแพ" in t_veh or "สร้างเป็นแพ" in t_veh or "แพ" in t_veh:
        vehicle = "log_raft"
    elif "เครื่องร่อน" in t_veh or "ร่อน" in t_veh:
        vehicle = "glider_wings"

    mount = None
    if "ขี่" in t and not vehicle:
        for words, kind in ANIMAL_KEYWORDS:
            if any(w in t for w in words) and kind in ("mammoth", "boar", "deer", "wolf", "sabertooth", "bear", "bronto", "woolly_rhino", "cave_dog"):
                mount = kind
                break

    toy = None
    if "ชิงช้า" in t:
        toy, act_override = "vine_swing", "swing_play"
    elif "ไม้กระดก" in t:
        toy, act_override = "log_seesaw", "seesaw_play"
    elif "สไลเดอร์" in t:
        toy, act_override = "rock_slide", "slide_play"
    elif place == "playground" and not act_override:
        toy = ("vine_swing", "log_seesaw", "rock_slide")[n % 3]
        act_override = {"vine_swing": "swing_play", "log_seesaw": "seesaw_play", "rock_slide": "slide_play"}[toy]

    # Activity continuity: keep the same actor performing ongoing activity when narration continues in same scene
    inherited_activity = None
    if act_override in CONTINUOUS_ACTIVITIES:
        director.last_activity = act_override
        director.last_hold = hold
        director.last_actor = who
        director.activity_ttl = 2
    elif act_override is None and not vehicle and not mount and not toy and director.last_activity and director.activity_ttl > 0:
        if getattr(director, "last_actor", who) == who:
            act_override = director.last_activity
            if not hold and director.last_hold:
                hold = director.last_hold
        else:
            inherited_activity = (director.last_actor, director.last_activity, director.last_hold)
        director.activity_ttl -= 1

    # Detect animals FIRST so we know whether to reserve the right side for a GIANT predator!
    animals = []
    has_big_beast = False
    if not mount:
        t_anim = re.sub(r"เนื้อ(หมูป่า|หมู|กวาง|แมมมอธ|ช้าง|หมี|จระเข้|กระต่าย|งู)", "", t)
        giant_hit = any(w in t for w in GIANT_ANIMAL_CUES)
        for words, kind in ANIMAL_KEYWORDS:
            if any(w in t_anim for w in words):
                base_h = creatures.DEFAULT_HEIGHT.get(kind, 0.35)
                is_pred = kind in ("bear", "sabertooth", "mammoth", "trex", "woolly_rhino", "bronto", "crocodile", "wolf")
                is_pet = kind in ("cave_dog", "baby_dino", "pet_boar", "pet_mammoth", "pet_bird")
                is_fly = kind in ("pterosaur", "bird", "bat", "pet_bird")
                if is_pet and any(a["kind"] == kind for a in animals):
                    continue
                an_h = min(0.82, round(base_h * (1.32 if (giant_hit and is_pred) else 1.0), 3))
                an_act = (
                    "fly" if is_fly else
                    "swim" if kind == "crocodile" and (vehicle == "log_raft" or "น้ำ" in t) else
                    "play" if is_pet else
                    "roar" if (is_pred and (giant_hit or mood in ("shock", "scared"))) else
                    "idle"
                )
                an_x = left_slot + 0.08 if is_pet else right_slot
                animals.append({"kind": kind, "action": an_act, "x": round(an_x, 3), "height": an_h, "flip": not is_pet})
                if is_pred and an_h >= 0.48:
                    has_big_beast = True
                if len(animals) >= 2:
                    break

    # Trim human cast slightly when a giant beast takes up the right half of the frame,
    # and NEVER let characters calmly wave/talk at a roaring giant predator!
    if has_big_beast:
        mentioned = mentioned[:2]
        human_right = min(0.54, right_slot - 0.22)
        if act_override is None and not vehicle and not mount and not toy:
            act_override = "point" if hold in ("torch", "spear", "club") else "panic"
            mood = "determined" if hold in ("torch", "spear", "club") else "shock"
    else:
        human_right = right_slot

    extra_props = []
    bg_prop_kinds = {p.get("kind") for p in world.PLACES.get(place, {}).get("props", [])}
    check_act = act_override or (inherited_activity[1] if inherited_activity else None)
    if check_act in ("cook", "stir_pot", "grill") and not (bg_prop_kinds & {"cooking_pot", "stone_grill", "campfire"}):
        extra_props.append({"kind": "stone_grill" if check_act == "grill" else "cooking_pot", "x": round(mid_slot + 0.08, 3)})
        if "campfire" not in bg_prop_kinds and check_act != "grill":
            extra_props.append({"kind": "campfire", "x": round(mid_slot + 0.16, 3)})

    # Group-shared actions where EVERYONE in the family participates together (ZERO frozen idle clones!)
    GROUP_SHARED = (
        "eat", "drink", "dance", "drum", "cheer", "wave", "warm_hands", "sit", "panic", "crouch",
        "walk", "run", "climb_mountain", "wake_up", "stretch", "sleep", "rub_eyes", "hug", "shiver",
        "clap", "wai", "wave_torch", "wash", "gather", "build", "plant", "water_plant", "harvest",
        "hoe", "cook", "grill", "stir_pot", "firemake", "sew", "carry", "dig", "chop", "fish",
        "paddle", "look_up", "point_up", "reach", "tiptoe", "hide", "sneak", "swim", "climb_tree", "yawn",
    )

    def _reactive_pose(gi_idx, scene_mood):
        """Give EVERY supporting/listening character a natural, varied, expressive pose (never stiff idle!)."""
        if scene_mood in ("shock", "scared"):
            return ("panic", "crouch", "hug", "shiver")[(gi_idx + n) % 4], "scared"
        if scene_mood in ("happy", "excited", "laugh", "proud"):
            return ("clap", "cheer", "hands_on_hips", "wave")[(gi_idx + n) % 4], "happy"
        if scene_mood in ("sad", "cry", "stress", "tired"):
            return ("comfort", "facepalm", "arms_crossed", "shrug")[(gi_idx + n) % 4], "sad"
        if scene_mood == "angry":
            return ("arms_crossed", "point", "hands_on_hips", "shrug")[(gi_idx + n) % 4], "angry"
        return ("nod", "arms_crossed", "hands_on_hips", "think", "shrug", "point")[(gi_idx + n) % 6], "smile" if gi_idx % 2 else "flat"

    if vehicle:
        stage = [_actor_entry(who, "drive", left_slot, mood if mood != "flat" else "happy", to_x=human_right, vehicle=vehicle)]
        if mentioned and vehicle != "stone_bike":
            stage.append(_actor_entry(mentioned[0], "cheer" if mood != "shock" else "panic", min(human_right, left_slot + 0.28), mood, flip=True))
    elif mount:
        stage = [_actor_entry(who, "ride", left_slot, mood if mood != "flat" else "excited", to_x=human_right, mount=mount)]
    elif toy:
        stage = [_actor_entry(who, act_override, mid_slot, mood if mood != "flat" else "laugh", toy=toy)]
    elif act_override in ("walk", "run", "climb_mountain"):
        group_ids = [who] + mentioned[:2] if is_group else [who]
        span = max(0.18, (human_right - left_slot) * 0.45)
        stage = []
        for gi, gid in enumerate(group_ids):
            gx = left_slot + gi * 0.14
            g_to = min(human_right, gx + span)
            stage.append(_actor_entry(gid, act_override, gx, mood, hold=(hold if gi == 0 else ("stick" if act_override == "climb_mountain" else None)), to_x=g_to))
    elif act_override in ("swim", "climb_tree", "crawl"):
        stage = [_actor_entry(who, act_override, mid_slot if not has_big_beast else left_slot + 0.08, mood)]
    elif act_override:
        cast_ids = [who] + mentioned
        if len(cast_ids) == 1:
            stage = [_actor_entry(who, act_override, left_slot + 0.08 if has_big_beast else mid_slot - 0.04, mood, hold=hold)]
        else:
            stage = []
            k_n = len(cast_ids)
            for gi, gid in enumerate(cast_ids):
                gx = left_slot + (human_right - left_slot) * (gi / max(1, k_n - 1))
                face_left = (gi >= k_n // 2) and not has_big_beast
                if gi == 0:
                    c_act, c_hold, c_mood = act_override, hold, mood
                elif act_override in GROUP_SHARED:
                    # Role-varied choreography: each person in a multi-character scene performs a distinct complementary sub-action!
                    if act_override in ("cook", "stir_pot", "grill"):
                        roles_ck = [("stir_pot", "ladle"), ("grill", "fish" if "ปลา" in t else "meat"), ("cut", "knife"), ("firemake", None)]
                        c_act, c_hold = roles_ck[gi % len(roles_ck)]
                    elif act_override == "eat":
                        roles_eat = [("eat", "meat"), ("eat", "fish"), ("drink", "bowl"), ("eat", "berries")]
                        c_act, c_hold = roles_eat[gi % len(roles_eat)]
                    elif act_override == "dance":
                        roles_dn = [("dance", None), ("drum", None), ("clap", None), ("cheer", None)]
                        c_act, c_hold = roles_dn[gi % len(roles_dn)]
                    elif act_override == "build":
                        roles_bd = [("build", "hammer"), ("carry", "log"), ("chop", "axe"), ("gather", "stick")]
                        c_act, c_hold = roles_bd[gi % len(roles_bd)]
                    elif act_override in ("plant", "hoe", "water_plant", "harvest"):
                        roles_fm = [("hoe", "hoe"), ("plant", "seed_pouch"), ("water_plant", "waterskin"), ("harvest", "wheat")]
                        c_act, c_hold = roles_fm[gi % len(roles_fm)]
                    elif act_override == "gather":
                        roles_gt = [("gather", "basket"), ("gather", "berries"), ("point_up", None), ("carry", "firewood")]
                        c_act, c_hold = roles_gt[gi % len(roles_gt)]
                    elif act_override == "wash":
                        roles_ws = [("wash", None), ("drink", "bowl"), ("wash", None), ("drink", "waterskin")]
                        c_act, c_hold = roles_ws[gi % len(roles_ws)]
                    else:
                        c_act = act_override
                        c_hold = hold if c_act in ("wave_torch", "chop", "fish") else ("torch" if hold == "torch" else None)
                    mood_cycle = ("happy", "smile", "excited", "laugh")
                    c_mood = mood if mood != "flat" else (mood_cycle[gi % len(mood_cycle)] if c_act in ("eat", "drink", "dance", "drum", "cheer", "wave", "clap") else "flat")
                elif act_override in ("fight", "duel", "kick") and gid in ("rival_chief", "rival_warrior", "forest_tribe"):
                    c_act, c_hold, c_mood = "block", "shield", "angry"
                elif hold == "torch":
                    c_act, c_hold, c_mood = ("drum" if ("กลอง" in t and gi >= 2) else "wave_torch"), ("torch" if gi < 2 else None), "determined"
                else:
                    if "หัวเราะ" in t:
                        c_act, c_mood = "laugh", "laugh"
                    elif "กุมขมับ" in t:
                        c_act, c_mood = "facepalm", "sad"
                    else:
                        c_act, c_mood = _reactive_pose(gi, mood)
                    c_hold = None
                stage.append(_actor_entry(gid, c_act, gx, c_mood, hold=c_hold, flip=face_left))
    elif inherited_activity:
        ia_id, ia_act, ia_hold = inherited_activity
        stage = [
            _actor_entry(ia_id, ia_act, left_slot + 0.06, hold=ia_hold),
            _actor_entry(who, "talk", human_right - 0.04, mood if mood != "flat" else "happy", flip=True),
        ]
    else:
        cast_ids = [who] + (mentioned if mentioned else (["wife" if who == "thui" else "thui"] if role not in ("narrator", "ghost") else []))
        if len(cast_ids) >= 2:
            stage = []
            k_n = len(cast_ids)
            for gi, gid in enumerate(cast_ids):
                gx = left_slot + (human_right - left_slot) * (gi / max(1, k_n - 1))
                face_left = (gi >= k_n // 2) and not has_big_beast
                if gi == 0:
                    c_act, c_mood = "talk", mood
                else:
                    c_act, c_mood = _reactive_pose(gi, mood)
                c_hold = hold if (gi == 0 or hold == "torch") else None
                stage.append(_actor_entry(gid, c_act, gx, c_mood, hold=c_hold, flip=face_left))
        else:
            calm_actions = ("talk", "hands_on_hips", "present", "point_up", "shrug", "arms_crossed", "think", "wave", "clap")
            stage = [_actor_entry(who, calm_actions[n % len(calm_actions)], left_slot + 0.08 if has_big_beast else mid_slot, mood, hold=hold)]

    # Dynamic punch camera on shock/panic/trip/duel beats so dramatic moments POP!
    dramatic = (mood == "shock" or act_override in ("panic", "trip", "duel", "fight", "kick") or has_big_beast)
    cam_mode = (
        "shake_in" if ("earthquake" in cg_fx or act_override == "trip" or dramatic) else
        "pan_right" if place == "mountain_trail" else
        ("push_in" if n % 3 != 1 else "handheld")
    )
    row = {
        "bg": place,
        "actors": stage,
        "text": t,
        "en": "",
        "camera": cam_mode,
        "camera_amount": 0.65 if dramatic else 0.38,
        "zoom": (1.14 if dramatic else [1.0, 1.08, 1.0, 1.12, 1.04, 1.08][n % 6]),
        "focus": [0.5, 0.52],
    }
    if extra_props:
        row["props"] = extra_props
    if season:
        row["season"] = season
    if animals:
        row["animals"] = animals

    # Dynamic atmosphere / time-of-day grading so scenes never look flat or repetitive!
    if any(w in t for w in ("ตกเย็น", "ยามเย็น", "พลบค่ำ", "อาทิตย์ตก")):
        row["grade"] = "sunset"
    elif any(w in t for w in ("กลางคืน", "ตกค่ำ", "มืดสนิท", "คืนนี้", "แสงจันทร์")):
        row["grade"] = "night"
    elif any(w in t for w in ("รุ่งเช้า", "เช้าวัน", "แสงแดดส่อง", "ยามเช้า")):
        row["grade"] = "warm"

    place_cg = world.PLACES.get(place, {}).get("cg_fx", [])
    if cg_fx:
        row["fx"] = cg_fx
    elif n % 3 == 0 and place_cg:
        row["fx"] = [place_cg[0]]
    elif any(w in t for w in ("คิดออก", "ไอเดีย", "ปิ๊ง", "ค้นพบ", "วิเศษ")):
        row["fx"] = ["idea_sparkle"]

    if sfx:
        row["sfx"] = sfx
    if role not in ("narrator", "ghost"):
        row["speaker"] = "thui" if role in ("thui", "hero") else role
    return row


def build(script_path, out_path, slug="episode", chapter_seconds=150):
    with open(script_path, encoding="utf-8") as f:
        source = clean(f.read())
    chapters, secs, act, said = [], 0.0, 1, []
    cur_role = "narrator"
    for line in filter(None, source.split("\n")):
        if EPISODE_HEADER.match(line):
            continue
        mh = SPEAKER_HEADER.match(line)
        if mh:
            raw_role = mh.group(1).lower()
            cur_role = ROLE_ALIASES.get(raw_role, raw_role)
            if cur_role not in ROLES:
                cur_role = "narrator"
            continue
        m = TAG.match(line)
        if m:
            raw_role = m.group(1).lower()
            role = ROLE_ALIASES.get(raw_role, raw_role)
            if role not in ROLES:
                raise SystemExit(f"ไม่รู้จักบทบาท @{raw_role} (เลือก: {', '.join((*ROLES, 'ทุย', 'ญา', 'ปู่ผู้เฒ่า'))})")
            line = line[m.end():]
        else:
            role = cur_role
        said.append(line)
        first = True
        for b in beats(line):
            if not chapters or chapters[-1][1] != role or chapters[-1][0] != act:
                chapters.append((act, role, [], []))
            chapters[-1][2].append(b)
            if first or not chapters[-1][3]:
                chapters[-1][3].append(b)
            else:
                chapters[-1][3][-1] += " " + b
            first = False
            secs += max(2.0, weight(b) / CPS)
        if secs >= chapter_seconds:
            act, secs = act + 1, 0.0
    spoken = "".join("".join(c[2]) for c in chapters)
    assert re.sub(r"\s", "", "".join(said)) == re.sub(r"\s", "", spoken), "split lost text"

    out, plan, n = [], [], 0
    used_places = []
    director = _SceneDirector()
    root = os.path.dirname(os.path.abspath(out_path))
    for c, (act, role, shots, lines) in enumerate(chapters, 1):
        voice, style, direction = ROLES[role]
        rows = []
        for t in shots:
            sh = _shot(n, role, t, director)
            if sh["bg"] not in used_places:
                used_places.append(sh["bg"])
            rows.append(sh)
            n += 1
        if c > 1:
            rows[0]["transition"] = "cut"
        out.append({"title": "", "audio": f"ch{c:02d}.wav", "voice": style, "role": role, "pause_after": 0.25, "shots": rows})
        with open(os.path.join(root, f"tts_ch{c:02d}.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        plan.append(f"ch{c:02d}.wav\tvoice={voice}\t{direction}\ttext=tts_ch{c:02d}.txt")

    with open(os.path.join(root, "tts_plan.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(plan) + "\n")

    if not used_places:
        used_places = ["cave_mouth", "forest", "forest_clearing", "river", "cave_in"]
    bgs = {}
    for k in used_places:
        pinfo = world.PLACES[k]
        bgs[k] = {
            "file": f"{k}.png",
            "prompt": pinfo["prompt"],
            "ground_y": pinfo["ground_y"],
            "motion": pinfo["motion"],
            "obstacles": pinfo.get("obstacles", []),
            "props": pinfo.get("props", []),
        }

    used_chars = list((*CAST, "hero"))
    for ch in out:
        for sh in ch["shots"]:
            for a in sh.get("actors", []):
                if a["id"] not in used_chars:
                    used_chars.append(a["id"])
            sp = sh.get("speaker")
            if sp and sp not in used_chars:
                used_chars.append(sp)

    chars = {}
    for k in used_chars:
        rig_cfg = {"preset": k if k in stick.PRESETS else "man"}
        chars[k] = {
            "rig": rig_cfg,
            "prompt": stick.describe_rig(rig_cfg, k),
        }

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "slug": slug,
            "hud_right": "ไอ้ทุย",
            "season": "summer",
            "bgm": "cave",
            "theme": {"bg": [46, 28, 15], "border": [244, 180, 80]},
            "english_sub": True,
            "style": STYLE,
            "backgrounds": bgs,
            "images": {},
            "characters": chars,
            "chapters": out,
        }, f, ensure_ascii=False, indent=1)
    return n, len(chapters)
