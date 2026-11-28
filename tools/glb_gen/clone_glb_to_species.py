"""
clone_glb_to_species.py — کپی و تنظیم GLB برای هر گونه.

گیرنده: ۳ فایل GLB با انیمیشن‌های نام‌گذاری‌شده (idle, walk, ... reaction)
خروجی: ۱۰ فایل GLB در پوشه‌ی هدف، هر کدام با نام slug گونه و رنگ متریال متفاوت.

نگاشت مدل → گونه:
- cat  → slimy, moss_foot, stone_hide, pearl_shell
- fox  → flame_tail, bloom_tail, frost_horn
- owl  → night_glow, wind_balloon, cloud_wool

برای هر گونه:
- رنگ متریال اول (PBR baseColorFactor) به رنگ گونه تنظیم می‌شود
- نام مش‌ها به <slug>_LOD0 و <slug>_LOD1 تغییر می‌کند (اختیاری)
"""

import json, struct, sys, os, shutil
from typing import Dict, Tuple, List

# نگاشت: slug گونه → (مدل منبع, رنگ RGB [0..1])
# رنگ‌ها از species_catalog.gd پروژه گرفته شده‌اند.
SPECIES_ASSIGNMENTS: Dict[str, Tuple[str, List[float]]] = {
    # cat-based (گربه‌سان دوست‌داشتنی)
    "slimy":       ("cat", [0.384, 0.851, 0.769]),   # سبز-فیروزه‌ای
    "moss_foot":   ("cat", [0.541, 0.804, 0.451]),   # سبز خزه‌ای
    "stone_hide":  ("cat", [0.784, 0.608, 0.420]),   # خاکی سنگی
    "pearl_shell": ("cat", [1.000, 0.784, 0.902]),  # صورتی مرواریدی
    # fox-based (روباه‌سان چابک)
    "flame_tail":  ("fox", [1.000, 0.596, 0.408]),   # نارنجی شعله‌ای
    "bloom_tail":  ("fox", [1.000, 0.702, 0.820]),   # صورتی شکوفه‌ای
    "frost_horn":  ("fox", [0.722, 0.902, 1.000]),   # آبی یخی
    # owl-based (جغد پولک‌دار، شناور)
    "night_glow":  ("owl", [0.741, 0.549, 1.000]),   # بنفش شب‌تاب
    "wind_balloon":("owl", [1.000, 0.961, 0.722]),   # زرد بادبال
    "cloud_wool":  ("owl", [0.663, 0.722, 1.000]),   # آبی ابری
}


def modify_glb_color(input_path: str, output_path: str, new_color: List[float]) -> None:
    """خواندن GLB، تغییر baseColorFactor متریال اول، نوشتن GLB."""
    with open(input_path, "rb") as f:
        data = f.read()

    magic, version, length = struct.unpack_from("<III", data, 0)
    json_chunk_offset = 12
    json_chunk_len, json_chunk_type = struct.unpack_from("<II", data, json_chunk_offset)
    json_bytes = data[json_chunk_offset + 8: json_chunk_offset + 8 + json_chunk_len]
    gltf = json.loads(json_bytes.decode("utf-8").rstrip(" \x00"))

    # تغییر رنگ همه‌ی متریال‌ها
    for mat in gltf.get("materials", []):
        pbr = mat.get("pbrMetallicRoughness")
        if pbr is not None:
            # رنگ را به‌صورت RGBA ذخیره کن
            pbr["baseColorFactor"] = [new_color[0], new_color[1], new_color[2], 1.0]
            # roughness را کمی متغیر کن برای تنوع بین گونه‌ها (نه لازم، ولی اضافه می‌کنیم)
            # (همان roughness منبع نگه داشته می‌شود)

    # serialize مجدد
    new_json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(new_json_bytes) % 4 != 0:
        new_json_bytes += b" "

    # BIN chunk (بدون تغییر)
    bin_chunk_offset = json_chunk_offset + 8 + json_chunk_len
    bin_chunk_len, bin_chunk_type = struct.unpack_from("<II", data, bin_chunk_offset)
    bin_bytes = data[bin_chunk_offset + 8: bin_chunk_offset + 8 + bin_chunk_len]

    # ساخت GLB جدید
    total_length = 12 + 8 + len(new_json_bytes) + 8 + len(bin_bytes)
    out = bytearray()
    out += struct.pack("<I", 0x46546C67)
    out += struct.pack("<I", 2)
    out += struct.pack("<I", total_length)
    out += struct.pack("<I", len(new_json_bytes))
    out += struct.pack("<I", 0x4E4F534A)  # "JSON"
    out += new_json_bytes
    out += struct.pack("<I", len(bin_bytes))
    out += struct.pack("<I", 0x004E4942)  # "BIN\0"
    out += bin_bytes

    with open(output_path, "wb") as f:
        f.write(out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: clone_glb_to_species.py <source_dir> <target_dir>")
        print("  source_dir: پوشه‌ی حاوی animal_cat.glb, animal_fox.glb, animal_owl.glb (با انیمیشن‌های نام‌گذاری‌شده)")
        print("  target_dir: پوشه‌ی خروجی برای ۱۰ فایل <slug>.glb")
        sys.exit(1)

    source_dir = sys.argv[1]
    target_dir = sys.argv[2]
    os.makedirs(target_dir, exist_ok=True)

    print(f"Generating 10 species GLBs from {source_dir} → {target_dir}")
    for slug, (src_animal, color) in SPECIES_ASSIGNMENTS.items():
        src_path = os.path.join(source_dir, f"animal_{src_animal}.glb")
        if not os.path.exists(src_path):
            print(f"  ✗ Source not found: {src_path}")
            continue
        out_path = os.path.join(target_dir, f"{slug}.glb")
        modify_glb_color(src_path, out_path, color)
        size = os.path.getsize(out_path)
        print(f"  ✓ {slug:14} ← {src_animal:4} (color RGB={[round(c, 2) for c in color]})  → {out_path} ({size} bytes)")
    print("Done.")
