# Stickmancenter — Central Hub for Stickman Cave Studio v2 (ไอ้ทุย)

คลังกลางสำหรับแชร์ Skill **`stickman-cave-studio-v2`** และฐานข้อมูลฉาก สัตว์ อุปกรณ์ ตัวละคร และคำศัพท์ภาษาไทยที่เรียนรู้เพิ่มเติมร่วมกันระหว่างผู้ใช้หลายคน

## โครงสร้างคลังกลาง
- `stickman-cave-studio-v2/` — ตัว Skill เต็มรูปแบบ (Dual-Mode: รองรับทั้งส่งแค่หัวข้อและส่งบทเต็ม, กำกับ 1:1, นั่งพื้น/นั่งสัตว์/นั่งรถ/นั่งเครื่องเล่นจริง, 44 ฉาก, 25 สัตว์, 41 อุปกรณ์, ฟอนต์ปกยุคหิน)
- `custom_library.json` — ฐานข้อมูลกลางของฉาก สัตว์ อุปกรณ์ ตัวละคร และคำศัพท์ที่ผู้ใช้ร่วมกันสร้างและเรียนรู้เพิ่ม
- `custom_assets/` — ไฟล์รูป PNG ของสัตว์ อุปกรณ์ และฉากที่สร้างเพิ่มเติม

## วิธีซิงก์และเรียนรู้เพิ่มเติม
```bash
# 1. ดึงข้อมูลล่าสุดจากคลังกลางก่อนเริ่มทำตอนใหม่
python3 stickman-cave-studio-v2/scripts/toon.py sync pull

# 2. สร้างและบันทึกของใหม่เข้าฐานข้อมูลก่อนเรนเดอร์
python3 stickman-cave-studio-v2/scripts/toon.py learn place     --id hot_spring   --prompt "..." --keywords "บ่อน้ำพุร้อน,น้ำพุร้อน" --family water
python3 stickman-cave-studio-v2/scripts/toon.py learn animal    --id giant_turtle --image assets/giant_turtle.png --keywords "เต่ายักษ์,เต่า" --height 0.56
python3 stickman-cave-studio-v2/scripts/toon.py learn prop      --id bamboo_boat  --image assets/bamboo_boat.png  --keywords "เรือไม้ไผ่" --height 0.28
python3 stickman-cave-studio-v2/scripts/toon.py learn character --id sea_chief    --aliases "หัวหน้าเผ่าทะเล" --preset chief

# 3. ส่งของใหม่ขึ้นคลังกลางให้ผู้ใช้ทุกคนใช้ร่วมกัน
python3 stickman-cave-studio-v2/scripts/toon.py sync push --message "Add new learned assets"
```
