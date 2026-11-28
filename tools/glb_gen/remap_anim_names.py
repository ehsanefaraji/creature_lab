"""
remap_anim_names.py — تغییر نام انیمیشن‌ها در فایل‌های GLB به نام‌های ثابت پروژه.

گیرنده: فایل‌های GLB از Vuena با نام‌های: idle, idle_alt, walk, run, jump, eat, sit,
sleep, attack, call, hit, death (و برای owl: fly به‌جای run).

خروجی: فایل‌های GLB با نام‌های: idle, walk, run, jump, land, happy, sad, hungry, eat,
play, sleep, discover, evolve, reaction (مطابق AnimNames در پروژه).

روش: تجزیه‌ی GLB (header + JSON chunk + BIN chunk)، ویرایش فیلد animations[].name
در JSON chunk با نگاشت، و بازنویسی GLB با byte lengths جدید.

نیاز: فقط stdlib پایتون (json, struct).
"""

import json, struct, sys, os
from typing import Dict

# نگاشت نام انیمیشن Vuena → نام ثابت پروژه
# اولین تطابق در جدول اولویت دارد.
ANIM_REMAP: Dict[str, str] = {
    "idle":      "idle",       # مستقیم
    "walk":      "walk",       # مستقیم
    "run":       "run",        # مستقیم
    "fly":       "run",        # owl: fly به‌جای run
    "jump":      "jump",       # مستقیم
    "idle_alt":  "happy",      # idle متناوب = خوشحال
    "eat":       "eat",        # مستقیم
    "sit":       "sad",        # نشستن = غم
    "sleep":     "sleep",      # مستقیم
    "attack":    "play",       # حمله = بازی (شاد)
    "call":      "discover",   # صدا = کشف
    "hit":       "reaction",   # ضربه = واکنش
    "death":     "evolve",     # مرگ = تحول (برای placeholder)
}

# انیمیشن‌های مورد نیاز پروژه که در Vuena نیستند:
#   land → reuse jump
#   hungry → reuse eat
# پس یک انیمیشن منبع می‌تواند به چندین نام پروژه نگاشت شود.
# برای این، باید انیمیشن منبع را دو بار در فایل GLB قرار دهیم (با نام‌های مختلف).
# ترتیب نگاشت (اولویت):
#   - idle: idle
#   - walk: walk
#   - run: run
#   - jump: jump
#   - land: از jump کپی شود
#   - happy: idle_alt
#   - sad: sit
#   - hungry: از eat کپی شود
#   - eat: eat
#   - play: attack
#   - sleep: sleep
#   - discover: call
#   - evolve: از death کپی شود
#   - reaction: hit

def build_remapped_anim_list(src_anims: list) -> list:
    """
    ساخت فهرست انیمیشن‌های جدید بر اساس نگاشت.
    هر انیمیشن جدید: (نام جدید, ایندکس انیمیشن منبع در فایل GLB)
    برای هر نام هدف، اولین انیمیشن منبع موجود در فهرست fallback استفاده می‌شود.
    """
    src_by_name = {a["name"]: i for i, a in enumerate(src_anims) if a.get("name")}
    new_anims = []
    # برای هر نام هدف، فهرست کاندیداهای منبع به‌ترتیب اولویت
    target_to_src_candidates = {
        "idle":     ["idle"],
        "walk":     ["walk"],
        "run":      ["run", "fly"],          # owl: run ندارد، fly به‌جای آن
        "jump":     ["jump"],
        "land":     ["jump"],                # کپی از jump
        "happy":    ["idle_alt", "idle"],    # اگر idle_alt نبود، idle
        "sad":      ["sit", "idle"],
        "hungry":   ["eat"],                 # کپی از eat
        "eat":      ["eat"],
        "play":     ["attack", "call", "hit"],
        "sleep":    ["sleep", "sit"],
        "discover": ["call", "attack"],
        "evolve":   ["death", "hit", "attack"],
        "reaction": ["hit", "attack", "death"],
    }
    for target_name, candidates in target_to_src_candidates.items():
        for cand in candidates:
            if cand in src_by_name:
                new_anims.append((target_name, src_by_name[cand]))
                break
        else:
            # هیچ کاندیدایی پیدا نشد — از idle استفاده کن (آخرین fallback)
            if "idle" in src_by_name and target_name not in ["idle"]:
                new_anims.append((target_name, src_by_name["idle"]))
    return new_anims


def remap_glb(input_path: str, output_path: str) -> None:
    """خواندن GLB، تغییر نام انیمیشن‌ها (و کپی برای مواردی که چند نام به یک منبع نگاشت می‌شوند)، نوشتن GLB."""
    with open(input_path, "rb") as f:
        data = f.read()

    if len(data) < 12:
        raise ValueError("File too small")

    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67:
        raise ValueError(f"Bad magic: {hex(magic)}")

    # JSON chunk
    json_chunk_offset = 12
    json_chunk_len, json_chunk_type = struct.unpack_from("<II", data, json_chunk_offset)
    if json_chunk_type != 0x4E4F534A:  # "JSON"
        raise ValueError(f"Bad JSON chunk type: {hex(json_chunk_type)}")

    json_bytes = data[json_chunk_offset + 8: json_chunk_offset + 8 + json_chunk_len]
    gltf = json.loads(json_bytes.decode("utf-8").rstrip(" \x00"))

    src_anims = gltf.get("animations", [])
    print(f"  Source animations: {[a.get('name', '<unnamed>') for a in src_anims]}")

    # ساخت نگاشت جدید
    new_anim_list = build_remapped_anim_list(src_anims)
    print(f"  Target → Source mapping: {new_anim_list}")

    # ساخت فهرست جدید انیمیشن‌ها
    new_anims_json = []
    for new_name, src_idx in new_anim_list:
        # کپی عمیق انیمیشن منبع
        src_anim = src_anims[src_idx]
        new_anim = json.loads(json.dumps(src_anim))  # deep copy
        new_anim["name"] = new_name
        new_anims_json.append(new_anim)

    gltf["animations"] = new_anims_json

    # serialize مجدد JSON
    new_json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    # pad to 4-byte alignment با space
    while len(new_json_bytes) % 4 != 0:
        new_json_bytes += b" "

    # BIN chunk (بدون تغییر)
    bin_chunk_offset = json_chunk_offset + 8 + json_chunk_len
    bin_chunk_len, bin_chunk_type = struct.unpack_from("<II", data, bin_chunk_offset)
    if bin_chunk_type != 0x004E4942:  # "BIN\0"
        raise ValueError(f"Bad BIN chunk type: {hex(bin_chunk_type)}")
    bin_bytes = data[bin_chunk_offset + 8: bin_chunk_offset + 8 + bin_chunk_len]

    # ساخت GLB جدید
    total_length = 12 + 8 + len(new_json_bytes) + 8 + len(bin_bytes)
    out = bytearray()
    out += struct.pack("<I", 0x46546C67)  # magic
    out += struct.pack("<I", 2)          # version
    out += struct.pack("<I", total_length)
    out += struct.pack("<I", len(new_json_bytes))
    out += struct.pack("<I", 0x4E4F534A)  # "JSON"
    out += new_json_bytes
    out += struct.pack("<I", len(bin_bytes))
    out += struct.pack("<I", 0x004E4942)  # "BIN\0"
    out += bin_bytes

    with open(output_path, "wb") as f:
        f.write(out)
    print(f"  Output: {output_path} ({len(out)} bytes)")


if __name__ == "__main__":
    inputs = sys.argv[1:]
    if not inputs:
        print("Usage: remap_anim_names.py <input.glb> [<input2.glb> ...]")
        sys.exit(1)
    for inp in inputs:
        out = inp  # overwrite
        print(f"Processing {inp}...")
        remap_glb(inp, out)
    print("Done.")
