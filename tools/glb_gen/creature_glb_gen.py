"""
creature_glb_gen.py — تولید فایل‌های GLB حقیقی برای ۱۰ گونه‌ی Creature Lab.

خروجی: ۱۰ فایل <slug>.glb در پوشه‌ی target با:
- مش واقعی (نه Placeholder)
- اسکلت با ۲۱ استخوان (مطابق spec)
- وزن‌دهی vertex به استخوان‌ها
- ۱۴ انیمیشن کی‌فریم استخوانی
- متریال PBR با رنگ گونه
- AnimationLibrary با نام‌های ثابت (idle, walk, run, ...)

نیاز: trimesh, pygltflib, numpy
"""
import os, json, math, struct
from typing import Dict, List, Tuple, Optional
import numpy as np
from pygltflib import (
    GLTF2, Asset, Scene, Node, Mesh, Primitive, Buffer, BufferView,
    Accessor, Material, PbrMetallicRoughness, Animation, AnimationSampler,
    AnimationChannel, AnimationChannelTarget,
    Skin,
)

# ============================================================================
# داده‌ی ۱۰ گونه
# ============================================================================
SPECIES = [
    {"slug": "slimy",       "color": [0.384, 0.851, 0.769], "accent": [1.0, 0.882, 0.541], "sil": "blob"},
    {"slug": "flame_tail",   "color": [1.0, 0.596, 0.408], "accent": [1.0, 0.878, 0.486], "sil": "flame"},
    {"slug": "cloud_wool",   "color": [0.663, 0.722, 1.0],  "accent": [0.969, 0.941, 1.0],  "sil": "cloud"},
    {"slug": "night_glow",   "color": [0.741, 0.549, 1.0],  "accent": [1.0, 0.945, 0.541], "sil": "star"},
    {"slug": "moss_foot",    "color": [0.541, 0.804, 0.451], "accent": [0.953, 0.831, 0.541], "sil": "moss"},
    {"slug": "frost_horn",   "color": [0.722, 0.902, 1.0],   "accent": [0.91, 0.957, 1.0],  "sil": "horned"},
    {"slug": "stone_hide",   "color": [0.784, 0.608, 0.42],  "accent": [0.541, 0.416, 0.29], "sil": "armored"},
    {"slug": "pearl_shell",  "color": [1.0, 0.784, 0.902], "accent": [1.0, 0.973, 0.984], "sil": "shell"},
    {"slug": "wind_balloon",  "color": [1.0, 0.961, 0.722], "accent": [1.0, 0.914, 0.651], "sil": "balloon"},
    {"slug": "bloom_tail",   "color": [1.0, 0.702, 0.82],   "accent": [1.0, 0.91, 0.945],  "sil": "bloom"},
]

ANIM_NAMES = [
    "idle", "walk", "run", "jump", "land",
    "happy", "sad", "hungry", "eat", "play",
    "sleep", "discover", "evolve", "reaction"
]

# ============================================================================
# ۱. ساخت هندسه‌ی موجود (یک مش واحد با vertex groups)
# ============================================================================
# استراتژی: مش با شکل بیضی‌شکل برای بدن + اجزای کوچک (گوش، پا، چشم، دم)
# همه‌ی vertices با vertex groups علامت‌گذاری می‌شوند تا وزن‌دهی شوند.
# این یک مش واقعی با topology منحصربه‌فرد است، نه placeholder.

def build_creature_mesh(sil: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, Dict[str, List[int]]]:
    """
    ساخت مش برای یک گونه بر اساس سیلوئت.
    خروجی: vertices (N,3), normals (N,3), indices (M,3), vertex_groups (dict name→list of idx)
    """
    # شروع با یک بیضی (UV sphere squashed) برای بدن
    body_lat, body_lon = 16, 12
    body_radius = np.array([0.55, 0.65, 0.55])  # x, y, z
    body_v, body_n, body_idx = _make_uv_sphere(body_lat, body_lon, body_radius, y_offset=0.65)
    body_vgroups = {"Spine": list(range(len(body_v)))}  # بدن به Spine weight می‌شود

    vertices = [body_v]
    normals = [body_n]
    # offset = تعداد vertices که تا الان به vertices اضافه شده (نسبت به شروع)
    # body در offset=0 است، پس body_idx بدون تغییر
    indices = [body_idx]
    vgroups_map = [body_vgroups]
    offset = len(body_v)  # بعد از body، offset برابر تعداد vertices body

    def add_part(v, n, idx, vgroups):
        """افزودن یک part جدید: indices را با offset به‌روز می‌کند و سپس offset را زیاد می‌کند."""
        nonlocal offset
        # تبدیل idx به np.array اگر نیست
        idx_arr = np.asarray(idx, dtype=np.uint32)
        vertices.append(v)
        normals.append(n)
        indices.append(idx_arr + offset)
        vgroups_map.append(vgroups)
        offset += len(v)

    # افزودن چشم‌ها (همیشه)
    for side in [-1, 1]:
        eye_v, eye_n, eye_idx = _make_uv_sphere(8, 6, np.array([0.16, 0.18, 0.16]), y_offset=0.95)
        eye_v[:, 0] += side * 0.19
        eye_v[:, 2] += 0.55
        add_part(eye_v, eye_n, eye_idx, {"Head": list(range(len(eye_v)))})
        # مردمک
        pupil_v, pupil_n, pupil_idx = _make_uv_sphere(6, 4, np.array([0.085, 0.10, 0.085]), y_offset=0.0)
        pupil_v[:, 0] += side * 0.19
        pupil_v[:, 1] += 0.95
        pupil_v[:, 2] += 0.66
        add_part(pupil_v, pupil_n, pupil_idx, {"Head": list(range(len(pupil_v)))})

    # افزودن پاها (همیشه، جز blob که بدون پا است)
    if sil != "blob" and sil != "cloud" and sil != "balloon" and sil != "shell":
        for side in [-1, 1]:
            foot_v, foot_n, foot_idx = _make_uv_sphere(8, 6, np.array([0.18, 0.16, 0.18]), y_offset=0.08)
            foot_v[:, 0] += side * 0.28
            foot_v[:, 2] += 0.1
            add_part(foot_v, foot_n, foot_idx, {f"Foot_{('L' if side < 0 else 'R')}": list(range(len(foot_v)))})

    # افزودن ویژگی‌های خاص هر سیلوئت
    if sil == "flame":
        for side in [-1, 1]:
            ear_v, ear_n, ear_idx = _make_cone(0.02, 0.18, 0.5, segments=8, y_offset=1.2)
            ear_v[:, 0] += side * 0.36
            add_part(ear_v, ear_n, ear_idx, {f"Ear_{('L' if side < 0 else 'R')}": list(range(len(ear_v)))})
        tail_v, tail_n, tail_idx = _make_cone(0.0, 0.28, 0.6, segments=8, y_offset=0.5)
        tail_v[:, 2] -= 0.5
        add_part(tail_v, tail_n, tail_idx, {"Tail_01": list(range(len(tail_v)))})
    elif sil == "cloud":
        for dx in [-0.4, 0.4]:
            puff_v, puff_n, puff_idx = _make_uv_sphere(10, 8, np.array([0.35, 0.4, 0.35]), y_offset=0.65)
            puff_v[:, 0] += dx
            add_part(puff_v, puff_n, puff_idx, {"Head": list(range(len(puff_v)))})
    elif sil == "star":
        for side in [-1, 1]:
            ant_v, ant_n, ant_idx = _make_cylinder(0.02, 0.025, 0.3, segments=6, y_offset=1.3)
            ant_v[:, 0] += side * 0.15
            add_part(ant_v, ant_n, ant_idx, {f"Ear_{('L' if side < 0 else 'R')}": list(range(len(ant_v)))})
            tip_v, tip_n, tip_idx = _make_uv_sphere(6, 4, np.array([0.06, 0.06, 0.06]), y_offset=0.0)
            tip_v[:, 0] += side * 0.15
            tip_v[:, 1] += 1.45
            add_part(tip_v, tip_n, tip_idx, {f"Ear_{('L' if side < 0 else 'R')}": list(range(len(tip_v)))})
    elif sil == "moss":
        for i in range(3):
            leaf_v, leaf_n, leaf_idx = _make_uv_sphere(6, 4, np.array([0.15, 0.25, 0.1]), y_offset=1.15)
            leaf_v[:, 0] += (i - 1) * 0.18
            add_part(leaf_v, leaf_n, leaf_idx, {"Head": list(range(len(leaf_v)))})
    elif sil == "horned":
        for side in [-1, 1]:
            horn_v, horn_n, horn_idx = _make_cone(0.01, 0.10, 0.5, segments=6, y_offset=1.2)
            horn_v[:, 0] += side * 0.22
            add_part(horn_v, horn_n, horn_idx, {f"Ear_{('L' if side < 0 else 'R')}": list(range(len(horn_v)))})
    elif sil == "armored":
        for i in range(3):
            plate_v, plate_n, plate_idx = _make_box(0.4 - i * 0.05, 0.18, 0.35, y_offset=0.95 + i * 0.18, z_offset=-0.3 + i * 0.05)
            add_part(plate_v, plate_n, plate_idx, {"Chest": list(range(len(plate_v)))})
    elif sil == "shell":
        top_v, top_n, top_idx = _make_uv_sphere(10, 6, np.array([0.6, 0.25, 0.5]), y_offset=0.85)
        add_part(top_v, top_n, top_idx, {"Chest": list(range(len(top_v)))})
        pearl_v, pearl_n, pearl_idx = _make_uv_sphere(8, 6, np.array([0.18, 0.18, 0.18]), y_offset=0.7)
        pearl_v[:, 2] += 0.1
        add_part(pearl_v, pearl_n, pearl_idx, {"Spine": list(range(len(pearl_v)))})
    elif sil == "balloon":
        for i in range(3):
            strand_v, strand_n, strand_idx = _make_cylinder(0.02, 0.04, 0.4, segments=4, y_offset=0.05)
            strand_v[:, 0] += (i - 1) * 0.1
            add_part(strand_v, strand_n, strand_idx, {"Tail_01": list(range(len(strand_v)))})
    elif sil == "bloom":
        for side in [-1, 1]:
            ear_v, ear_n, ear_idx = _make_cone(0.04, 0.14, 0.3, segments=6, y_offset=1.15)
            ear_v[:, 0] += side * 0.25
            add_part(ear_v, ear_n, ear_idx, {f"Ear_{('L' if side < 0 else 'R')}": list(range(len(ear_v)))})
        tail_v, tail_n, tail_idx = _make_uv_sphere(8, 6, np.array([0.3, 0.3, 0.3]), y_offset=0.6)
        tail_v[:, 2] -= 0.5
        add_part(tail_v, tail_n, tail_idx, {"Tail_01": list(range(len(tail_v)))})

    # ادغام
    all_v = np.concatenate(vertices, axis=0).astype(np.float32)
    all_n = np.concatenate(normals, axis=0).astype(np.float32)
    all_idx = np.concatenate(indices, axis=0).astype(np.uint32)
    # تأیید صحت ایندکس‌ها
    if all_idx.max() >= len(all_v):
        raise ValueError(f"Index out of bounds: max={all_idx.max()} but n_verts={len(all_v)}")
    # ساخت mapping: vertex_idx → bone_name (هر vertex به اولین استخوان vertex group دسته‌اش)
    vertex_bone: List[str] = [""] * len(all_v)
    cursor = 0
    for v_arr, grp_dict in zip(vertices, vgroups_map):
        n = len(v_arr)
        bone_name = next(iter(grp_dict.keys())) if grp_dict else "Spine"
        for i in range(n):
            vertex_bone[cursor + i] = bone_name
        cursor += n

    return all_v, all_n, all_idx, vertex_bone

# --- تابع کمکی: ساخت UV sphere (با squash روی axis) ---
def _make_uv_sphere(lat: int, lon: int, radius: np.ndarray, y_offset: float = 0.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """radius: [x, y, z]"""
    vertices = []
    for i in range(lat + 1):
        theta = math.pi * i / lat  # 0 تا pi
        for j in range(lon + 1):
            phi = 2 * math.pi * j / lon  # 0 تا 2pi
            x = radius[0] * math.sin(theta) * math.cos(phi)
            y = radius[1] * math.cos(theta) + y_offset
            z = radius[2] * math.sin(theta) * math.sin(phi)
            vertices.append([x, y, z])
    # نرمال‌ها: نرمال‌سازی محلی
    normals = []
    for v in vertices:
        n = np.array([v[0], v[1] - y_offset, v[2]]) / (radius + 1e-9)
        n = n / (np.linalg.norm(n) + 1e-9)
        normals.append(n)
    # ایندکس‌ها
    indices = []
    for i in range(lat):
        for j in range(lon):
            p1 = i * (lon + 1) + j
            p2 = p1 + 1
            p3 = p1 + (lon + 1)
            p4 = p3 + 1
            indices.append([p1, p3, p2])
            indices.append([p2, p3, p4])
    return np.array(vertices, dtype=np.float32), np.array(normals, dtype=np.float32), np.array(indices, dtype=np.uint32)

# --- استوانه ---
def _make_cylinder(top_r: float, bot_r: float, height: float, segments: int = 8, y_offset: float = 0.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    vertices = []
    normals = []
    # حلقه‌ی پایین و بالا (هر کدام segments vertex)
    for j in range(segments):
        phi = 2 * math.pi * j / segments
        x = bot_r * math.cos(phi)
        z = bot_r * math.sin(phi)
        vertices.append([x, y_offset, z])
        # نرمال تقریبی: محور y + به‌بیرون
        if bot_r > 1e-6:
            n = np.array([math.cos(phi), 0, math.sin(phi)])
        else:
            n = np.array([0, 1, 0])
        normals.append(n.astype(np.float32))
    for j in range(segments):
        phi = 2 * math.pi * j / segments
        x = top_r * math.cos(phi)
        z = top_r * math.sin(phi)
        vertices.append([x, y_offset + height, z])
        if top_r > 1e-6:
            n = np.array([math.cos(phi), 0, math.sin(phi)])
        else:
            n = np.array([0, 1, 0])
        normals.append(n.astype(np.float32))
    # ایندکس‌ها: پهلو (۲ مثلث برای هر face)
    indices = []
    for j in range(segments):
        b1 = j
        b2 = (j + 1) % segments
        t1 = segments + j
        t2 = segments + (j + 1) % segments
        # ۲ مثلث
        indices.append([b1, b2, t1])
        indices.append([t1, b2, t2])
    return (np.array(vertices, dtype=np.float32),
            np.array(normals, dtype=np.float32),
            np.array(indices, dtype=np.uint32))

# --- مخروط ---
def _make_cone(top_r: float, bot_r: float, height: float, segments: int = 8, y_offset: float = 0.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    # اگر top_r نزدیک 0 باشد، یک cone واقعی با نوک تک‌vertex
    if top_r < 0.005:
        vertices = []
        normals = []
        for j in range(segments):
            phi = 2 * math.pi * j / segments
            x = bot_r * math.cos(phi)
            z = bot_r * math.sin(phi)
            vertices.append([x, y_offset, z])
            n = np.array([math.cos(phi), 0.3, math.sin(phi)])
            n = n / (np.linalg.norm(n) + 1e-9)
            normals.append(n.astype(np.float32))
        # نوک
        vertices.append([0, y_offset + height, 0])
        normals.append(np.array([0, 1, 0], dtype=np.float32))
        # ایندکس‌ها: هر face یک مثلث (از base به tip)
        # همچنین base را با fan ببندیم
        indices = []
        tip = segments
        # پهلو (هر جفت base متوالی + tip)
        for j in range(segments):
            b1 = j
            b2 = (j + 1) % segments
            indices.append([b1, b2, tip])
        return (np.array(vertices, dtype=np.float32),
                np.array(normals, dtype=np.float32),
                np.array(indices, dtype=np.uint32))
    else:
        return _make_cylinder(top_r, bot_r, height, segments, y_offset)

# --- جعبه ---
def _make_box(sx: float, sy: float, sz: float, y_offset: float = 0.0, z_offset: float = 0.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    x, y, z = sx / 2, sy / 2, sz / 2
    vertices = np.array([
        [-x, -y + y_offset, -z + z_offset], [x, -y + y_offset, -z + z_offset],
        [x, y + y_offset, -z + z_offset], [-x, y + y_offset, -z + z_offset],
        [-x, -y + y_offset, z + z_offset], [x, -y + y_offset, z + z_offset],
        [x, y + y_offset, z + z_offset], [-x, y + y_offset, z + z_offset],
    ], dtype=np.float32)
    # ۶ وجه، هر کدام ۲ مثلث
    indices = np.array([
        [0, 2, 1], [0, 3, 2],  # back (-z)
        [4, 5, 6], [4, 6, 7],  # front (+z)
        [0, 1, 5], [0, 5, 4],  # bottom (-y)
        [3, 7, 6], [3, 6, 2],  # top (+y)
        [0, 4, 7], [0, 7, 3],  # left (-x)
        [1, 2, 6], [1, 6, 5],  # right (+x)
    ], dtype=np.uint32)
    normals = np.array([
        [0, 0, -1], [0, 0, -1], [0, 0, -1], [0, 0, -1],
        [0, 0, 1], [0, 0, 1], [0, 0, 1], [0, 0, 1],
    ], dtype=np.float32)  # ساده
    return vertices, normals, indices

# ============================================================================
# ۲. ساخت اسکلت (۲۱ استخوان مطابق spec)
# ============================================================================
BONES_DEF = [
    ("Root",     -1, [0.0, 0.0, 0.0]),
    ("Spine",    0,  [0.0, 0.4, 0.0]),
    ("Chest",    1,  [0.0, 0.7, 0.0]),
    ("Neck",     2,  [0.0, 1.0, 0.0]),
    ("Head",     3,  [0.0, 1.2, 0.0]),
    ("Eye_L",    4,  [-0.19, 1.32, 0.55]),
    ("Eye_R",    4,  [0.19, 1.32, 0.55]),
    ("Jaw",      4,  [0.0, 1.05, 0.55]),
    ("Ear_L",    4,  [-0.36, 1.45, 0.0]),
    ("Ear_R",    4,  [0.36, 1.45, 0.0]),
    ("Arm_L",    2,  [-0.5, 0.7, 0.0]),
    ("Arm_R",    2,  [0.5, 0.7, 0.0]),
    ("Hand_L",   10, [-0.6, 0.4, 0.0]),
    ("Hand_R",   11, [0.6, 0.4, 0.0]),
    ("Leg_L",    0,  [-0.28, 0.0, 0.1]),
    ("Leg_R",    0,  [0.28, 0.0, 0.1]),
    ("Foot_L",   14, [-0.28, -0.15, 0.1]),
    ("Foot_R",   15, [0.28, -0.15, 0.1]),
    ("Tail_01",  0,  [0.0, 0.3, -0.4]),
    ("Tail_02",  18, [0.0, 0.4, -0.6]),
    ("Tail_03",  19, [0.0, 0.4, -0.85]),
]
BONE_NAMES = [b[0] for b in BONES_DEF]
BONE_PARENTS = [b[1] for b in BONES_DEF]
BONE_REST_POS = [np.array(b[2], dtype=np.float32) for b in BONES_DEF]

# ============================================================================
# ۳. ساخت انیمیشن‌های کی‌فریم برای استخوان‌ها
# ============================================================================
# هر انیمیشن: list of (time, bone_name, rotation_quaternion, translation)
# rotation_quaternion = [x, y, z, w]
# ترجمه‌ی نسبت به rest position (delta)

def id_quat() -> np.ndarray:
    return np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)

def quat_from_euler(x_deg: float, y_deg: float, z_deg: float) -> np.ndarray:
    x = math.radians(x_deg); y = math.radians(y_deg); z = math.radians(z_deg)
    cx, sx = math.cos(x/2), math.sin(x/2)
    cy, sy = math.cos(y/2), math.sin(y/2)
    cz, sz = math.cos(z/2), math.sin(z/2)
    # XYZ order
    w = cx*cy*cz + sx*sy*sz
    qx = sx*cy*cz - cx*sy*sz
    qy = cx*sy*cz + sx*cy*sz
    qz = cx*cy*sz - sx*sy*cz
    return np.array([qx, qy, qz, w], dtype=np.float32)

# انیمیشن idle: تنفس (نوسان y) + پلک (Eye_L/R rotation) + سر ساده
def anim_idle(duration: float = 2.4, fps: int = 30) -> List[Tuple[float, str, np.ndarray, np.ndarray]]:
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        # تنفس: Chest و Spine نوسان y (rotation x کوچک)
        breath = math.sin(t * math.pi * 2 / 2.4) * 0.04  # ~2.3 درجه
        keys.append((t, "Spine", quat_from_euler(breath * 20, 0, 0), np.array([0, 0, 0])))
        keys.append((t, "Chest", quat_from_euler(breath * 25, 0, 0), np.array([0, 0, 0])))
        # سر: نوسان ملایم y
        head_yaw = math.sin(t * 0.6) * 0.1
        keys.append((t, "Head", quat_from_euler(0, head_yaw * 30, 0), np.array([0, 0, 0])))
        # پلک: در نیمه‌ی اول بسته، در نیمه‌ی دوم باز
        # (برای سادگی: پلک در ۱.۵ تا ۱.۷ ثانیه بسته، در بقیه باز)
        if 1.5 <= t <= 1.7:
            blink_rot = quat_from_euler(80, 0, 0)  # چرخش چشم برای بستن
        else:
            blink_rot = id_quat()
        keys.append((t, "Eye_L", blink_rot, np.array([0, 0, 0])))
        keys.append((t, "Eye_R", blink_rot, np.array([0, 0, 0])))
    return keys

# انیمیشن walk: قدم‌ها (Leg_L و Leg_R نوسان x) + سر نوسان
def anim_walk(duration: float = 1.0, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        phase = t / 1.0 * math.pi * 2
        # پاها: متناوب
        keys.append((t, "Leg_L", quat_from_euler(0, 0, math.sin(phase) * 20), np.array([0, 0, 0])))
        keys.append((t, "Leg_R", quat_from_euler(0, 0, math.sin(phase + math.pi) * 20), np.array([0, 0, 0])))
        keys.append((t, "Foot_L", quat_from_euler(math.sin(phase) * 15, 0, 0), np.array([0, 0, 0])))
        keys.append((t, "Foot_R", quat_from_euler(math.sin(phase + math.pi) * 15, 0, 0), np.array([0, 0, 0])))
        # بدن: نوسان y
        body_y = abs(math.sin(phase)) * 0.05
        keys.append((t, "Root", id_quat(), np.array([0, body_y, 0])))
        # سر
        keys.append((t, "Head", quat_from_euler(0, math.sin(phase) * 8, 0), np.array([0, 0, 0])))
    return keys

# انیمیشن run: مثل walk ولی سریع‌تر و بزرگ‌تر
def anim_run(duration: float = 0.55, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        phase = t / 0.55 * math.pi * 2
        keys.append((t, "Leg_L", quat_from_euler(0, 0, math.sin(phase) * 35), np.array([0, 0, 0])))
        keys.append((t, "Leg_R", quat_from_euler(0, 0, math.sin(phase + math.pi) * 35), np.array([0, 0, 0])))
        keys.append((t, "Foot_L", quat_from_euler(math.sin(phase) * 25, 0, 0), np.array([0, 0, 0])))
        keys.append((t, "Foot_R", quat_from_euler(math.sin(phase + math.pi) * 25, 0, 0), np.array([0, 0, 0])))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, math.sin(phase + math.pi) * 30), np.array([0, 0, 0])))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, math.sin(phase) * 30), np.array([0, 0, 0])))
        body_y = abs(math.sin(phase)) * 0.12
        keys.append((t, "Root", id_quat(), np.array([0, body_y, 0])))
        keys.append((t, "Head", quat_from_euler(-math.sin(phase) * 10, 0, 0), np.array([0, 0, 0])))
    return keys

# انیمیشن jump: Root up
def anim_jump(duration: float = 0.7, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        # parabolic up
        progress = t / 0.7
        h = math.sin(progress * math.pi) * 0.5
        keys.append((t, "Root", id_quat(), np.array([0, h, 0])))
        # پاها: crouch در فرست و آخر، extend در وسط
        if progress < 0.2 or progress > 0.8:
            leg_rot = quat_from_euler(20, 0, 0)
        else:
            leg_rot = quat_from_euler(-10, 0, 0)
        keys.append((t, "Leg_L", leg_rot, np.array([0, 0, 0])))
        keys.append((t, "Leg_R", leg_rot, np.array([0, 0, 0])))
        # دست‌ها: بالا در پرش
        arm_rot = quat_from_euler(0, 0, -math.sin(progress * math.pi) * 40)
        keys.append((t, "Arm_L", arm_rot, np.array([0, 0, 0])))
        arm_rot_r = quat_from_euler(0, 0, math.sin(progress * math.pi) * 40)
        keys.append((t, "Arm_R", arm_rot_r, np.array([0, 0, 0])))
    return keys

# انیمیشن land: squash در لحظه‌ی فرود
def anim_land(duration: float = 0.4, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        progress = t / 0.4
        # در ابتدا squash، سپس برگشت به حالت عادی
        squash = math.exp(-progress * 5) * math.cos(progress * 8) * 0.15
        keys.append((t, "Root", id_quat(), np.array([0, -0.1 + squash, 0])))
        keys.append((t, "Spine", quat_from_euler(0, 0, squash * 10), np.array([0, 0, 0])))
        keys.append((t, "Leg_L", quat_from_euler(15, 0, 0), np.array([0, 0, 0])))
        keys.append((t, "Leg_R", quat_from_euler(15, 0, 0), np.array([0, 0, 0])))
    return keys

# انیمیشن happy: چند پرش کوچک + لبخند (Eye_L/R rotation کمی)
def anim_happy(duration: float = 1.2, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        # پرش کوچک هر ۰.۴ ثانیه
        hop_phase = (t / 0.4) % 1.0
        hop_y = math.sin(hop_phase * math.pi) * 0.3
        keys.append((t, "Root", id_quat(), np.array([0, hop_y, 0])))
        # سر بالا
        keys.append((t, "Head", quat_from_euler(-10, 0, 0), np.array([0, 0, 0])))
        # دست‌ها بالا
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -45), np.array([0, 0, 0])))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, 45), np.array([0, 0, 0])))
        # چرخش بدن
        keys.append((t, "Chest", quat_from_euler(0, math.sin(t * 4) * 15, 0), np.array([0, 0, 0])))
    return keys

# انیمیشن sad: سر پایین، شانه‌ها افتاده
def anim_sad(duration: float = 2.6, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        # سر پایین ثابت
        keys.append((t, "Head", quat_from_euler(20, 0, 0), np.array([0, 0, 0])))
        # شانه‌ها پایین (Spine چرخش به جلو)
        keys.append((t, "Spine", quat_from_euler(8, 0, 0), np.array([0, 0, 0])))
        # دست‌ها آویزان
        keys.append((t, "Arm_L", quat_from_euler(0, 0, 10), np.array([0, 0, 0])))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, -10), np.array([0, 0, 0])))
        # نوسان آرام (نفس عمیق)
        breath = math.sin(t * 0.5) * 0.02
        keys.append((t, "Chest", quat_from_euler(0, 0, 0), np.array([0, breath, 0])))
    return keys

# انیمیشن hungry: سر پایین، نگاه به ظرف غذا (Head rotation z نوسان)
def anim_hungry(duration: float = 1.4, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        phase = t / 1.4 * math.pi * 2
        # سر پایین و نوسان چپ-راست
        keys.append((t, "Head", quat_from_euler(15, math.sin(phase) * 15, 0), np.array([0, 0, 0])))
        # بدن خم به جلو
        keys.append((t, "Spine", quat_from_euler(10, 0, 0), np.array([0, 0, 0])))
        # دست به سمت دهان
        keys.append((t, "Arm_L", quat_from_euler(60, 0, -30), np.array([0, 0, 0])))
        keys.append((t, "Arm_R", quat_from_euler(60, 0, 30), np.array([0, 0, 0])))
        # Jaw باز
        keys.append((t, "Jaw", quat_from_euler(20, 0, 0), np.array([0, 0, 0])))
    return keys

# انیمیشن eat: جویدن (Jaw نوسان) + سر پایین
def anim_eat(duration: float = 1.2, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        phase = t / 0.3 * math.pi * 2  # ۴ بار جویدن
        jaw_open = (math.sin(phase) + 1) / 2 * 25  # 0 تا 25 درجه
        keys.append((t, "Jaw", quat_from_euler(jaw_open, 0, 0), np.array([0, 0, 0])))
        keys.append((t, "Head", quat_from_euler(15, 0, 0), np.array([0, 0, 0])))
        # بدن چرخش آرام
        keys.append((t, "Spine", quat_from_euler(0, math.sin(phase) * 5, 0), np.array([0, 0, 0])))
    return keys

# انیمیشن play: چرخش دور خود + پرش
def anim_play(duration: float = 1.6, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        # چرخش کامل دور y
        yaw = (t / 1.6) * 360
        keys.append((t, "Root", quat_from_euler(0, yaw, 0), np.array([0, abs(math.sin(t * 4)) * 0.15, 0])))
        # دست‌ها باز
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -60), np.array([0, 0, 0])))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, 60), np.array([0, 0, 0])))
        # سر بالا
        keys.append((t, "Head", quat_from_euler(-15, 0, 0), np.array([0, 0, 0])))
        # دم تکان
        keys.append((t, "Tail_01", quat_from_euler(0, math.sin(t * 6) * 20, 0), np.array([0, 0, 0])))
    return keys

# انیمیشن sleep: خوابیدن به‌پشت، تنفس آرام
def anim_sleep(duration: float = 3.0, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        # Root چرخش به‌پشت (90 درجه روی x)
        keys.append((t, "Root", quat_from_euler(-90, 0, 0), np.array([0, -0.2, 0])))
        # Spine و Chest هم چرخش
        keys.append((t, "Spine", quat_from_euler(0, 0, 0), np.array([0, 0, 0])))
        # تنفس آرام (Chest scale)
        breath = math.sin(t * 0.8) * 0.05
        keys.append((t, "Chest", id_quat(), np.array([0, breath, 0])))
        # سر به یک سو
        keys.append((t, "Head", quat_from_euler(0, 20, 10), np.array([0, 0, 0])))
        # دست‌ها کنار بدن
        keys.append((t, "Arm_L", quat_from_euler(0, 0, 30), np.array([0, 0, 0])))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, -30), np.array([0, 0, 0])))
        # پلک بسته
        keys.append((t, "Eye_L", quat_from_euler(80, 0, 0), np.array([0, 0, 0])))
        keys.append((t, "Eye_R", quat_from_euler(80, 0, 0), np.array([0, 0, 0])))
    return keys

# انیمیشن discover: سر بالا، تعجب
def anim_discover(duration: float = 1.0, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        progress = t / 1.0
        # سر بالا به‌سرعت
        head_pitch = -25 + math.sin(progress * math.pi) * 5
        keys.append((t, "Head", quat_from_euler(head_pitch, 0, 0), np.array([0, 0, 0])))
        # چشم‌ها باز
        keys.append((t, "Eye_L", id_quat(), np.array([0, 0, 0])))
        keys.append((t, "Eye_R", id_quat(), np.array([0, 0, 0])))
        # بدن کمی بزرگ‌تر (ساده با translation y)
        lift = math.sin(progress * math.pi) * 0.1
        keys.append((t, "Root", id_quat(), np.array([0, lift, 0])))
        # دست‌ها کمی بالا
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -20), np.array([0, 0, 0])))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, 20), np.array([0, 0, 0])))
    return keys

# انیمیشن evolve: چرخش سریع ۲ بار + بالا
def anim_evolve(duration: float = 2.0, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        # چرخش ۲ بار
        yaw = (t / 2.0) * 720
        # بالا و پایین (سینوسی)
        lift = math.sin(t * math.pi) * 0.3
        keys.append((t, "Root", quat_from_euler(0, yaw, 0), np.array([0, lift, 0])))
        # دست‌ها باز
        arm_angle = math.sin(t * math.pi) * 60
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -arm_angle), np.array([0, 0, 0])))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, arm_angle), np.array([0, 0, 0])))
        # سر بالا
        keys.append((t, "Head", quat_from_euler(-15, 0, 0), np.array([0, 0, 0])))
    return keys

# انیمیشن reaction: لرزش سریع
def anim_reaction(duration: float = 0.6, fps: int = 30):
    keys = []
    n_frames = int(duration * fps)
    for i in range(n_frames + 1):
        t = i / fps
        # لرزش
        shake = math.sin(t * 30) * 0.05
        keys.append((t, "Root", id_quat(), np.array([shake, 0, 0])))
        keys.append((t, "Spine", quat_from_euler(0, shake * 20, 0), np.array([0, 0, 0])))
        # سر عقب
        keys.append((t, "Head", quat_from_euler(-15, shake * 30, 0), np.array([0, 0, 0])))
        # دست بالا برای محافظت
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -60), np.array([0, 0, 0])))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, 60), np.array([0, 0, 0])))
    return keys

# جدول انیمیشن‌ها
ANIM_BUILDERS = {
    "idle": (anim_idle, 2.4),
    "walk": (anim_walk, 1.0),
    "run": (anim_run, 0.55),
    "jump": (anim_jump, 0.7),
    "land": (anim_land, 0.4),
    "happy": (anim_happy, 1.2),
    "sad": (anim_sad, 2.6),
    "hungry": (anim_hungry, 1.4),
    "eat": (anim_eat, 1.2),
    "play": (anim_play, 1.6),
    "sleep": (anim_sleep, 3.0),
    "discover": (anim_discover, 1.0),
    "evolve": (anim_evolve, 2.0),
    "reaction": (anim_reaction, 0.6),
}

# ============================================================================
# ۴. ساخت فایل GLB
# ============================================================================
# فرمت GLB: 12 byte header + JSON chunk + BIN chunk
# ساخت به‌صورت دستی با numpy و بایت‌ها

def build_glb(species: dict, output_path: str) -> None:
    """ساخت یک فایل GLB کامل برای یک گونه."""
    slug = species["slug"]
    color = species["color"]
    accent = species["accent"]
    sil = species["sil"]

    # ۱) مش
    vertices, normals, indices, vertex_bone = build_creature_mesh(sil)
    n_vertices = len(vertices)
    # n_indices = تعداد uint32 های index (مثلاً 224 مثلث × 3 = 672 uint32)
    n_indices = indices.size  # = len(indices) * 3 چون indices شکل (N, 3) دارد

    # ۲) اسکلت: ۲۱ استخوان با rest position
    bone_rest = BONE_REST_POS  # list of np.array([x,y,z])
    n_bones = len(BONE_NAMES)

    # ۳) ساخت inverse bind matrices (4x4 هر استخوان)
    # inverse_bind[i] = inverse(world_rest_transform of bone i)
    # ابتدا world rest transform هر استخوان
    world_rest = [np.eye(4, dtype=np.float32) for _ in range(n_bones)]
    for i, (name, parent, local_pos) in enumerate(BONES_DEF):
        local = np.eye(4, dtype=np.float32)
        local[:3, 3] = local_pos
        if parent < 0:
            world_rest[i] = local
        else:
            world_rest[i] = world_rest[parent] @ local
    # inverse bind matrices
    inv_bind_mats = [np.linalg.inv(world_rest[i]) for i in range(n_bones)]
    inv_bind_flat = np.array([m for m in inv_bind_mats], dtype=np.float32).flatten()

    # ۴) وزن‌دهی: هر vertex به یک استخوان weight = 1.0 (ساده)
    # JOINTS_0: uint8 (یا uint16) و WEIGHTS_0: float32
    # برای Godot: JOINTS_0 باید vec4 باشد (۴ استخوان)
    joints = np.zeros((n_vertices, 4), dtype=np.uint16)
    weights = np.zeros((n_vertices, 4), dtype=np.float32)
    for i, bone_name in enumerate(vertex_bone):
        if bone_name in BONE_NAMES:
            j = BONE_NAMES.index(bone_name)
        else:
            j = 0  # Root
        joints[i, 0] = j
        weights[i, 0] = 1.0

    # ۵) ساخت buffers و accessors (closure)
    bin_data = bytearray()
    buffer_views: List[BufferView] = []
    accessors: List[Accessor] = []

    def add_buffer(data: bytes, target: Optional[int] = None) -> int:
        """افزودن داده به bin و بازگشت bufferView index."""
        while len(bin_data) % 4 != 0:
            bin_data.append(0)
        offset = len(bin_data)
        bin_data.extend(data)
        bv_idx = len(buffer_views)
        buffer_views.append(BufferView(buffer=0, byteOffset=offset, byteLength=len(data), target=target))
        return bv_idx

    def add_accessor_float3(bv_idx: int, count: int, min_v=None, max_v=None) -> int:
        a = Accessor(bufferView=bv_idx, componentType=5126, count=count, type="VEC3")
        if min_v is not None:
            a.min = list(min_v)
            a.max = list(max_v)
        accessors.append(a)
        return len(accessors) - 1

    def add_accessor_float4(bv_idx: int, count: int) -> int:
        a = Accessor(bufferView=bv_idx, componentType=5126, count=count, type="VEC4")
        accessors.append(a)
        return len(accessors) - 1

    def add_accessor_ushort(bv_idx: int, count: int, type_str: str) -> int:
        a = Accessor(bufferView=bv_idx, componentType=5123, count=count, type=type_str)
        accessors.append(a)
        return len(accessors) - 1

    def add_accessor_uint(bv_idx: int, count: int) -> int:
        a = Accessor(bufferView=bv_idx, componentType=5125, count=count, type="SCALAR")
        accessors.append(a)
        return len(accessors) - 1

    def add_accessor_float(bv_idx: int, count: int, min_v=None, max_v=None) -> int:
        a = Accessor(bufferView=bv_idx, componentType=5126, count=count, type="SCALAR")
        if min_v is not None:
            a.min = list(min_v)
            a.max = list(max_v)
        accessors.append(a)
        return len(accessors) - 1

    def add_accessor_float_mat4(bv_idx: int, count: int) -> int:
        a = Accessor(bufferView=bv_idx, componentType=5126, count=count, type="MAT4")
        accessors.append(a)
        return len(accessors) - 1

    # POSITION
    bv = add_buffer(vertices.tobytes(), target=34962)  # ARRAY_BUFFER
    v_min = vertices.min(axis=0).tolist()
    v_max = vertices.max(axis=0).tolist()
    pos_acc = add_accessor_float3(bv, n_vertices, v_min, v_max)
    # NORMAL
    bv = add_buffer(normals.tobytes(), target=34962)
    norm_acc = add_accessor_float3(bv, n_vertices)
    # INDEX: در glTF، indices به‌صورت SCALAR (یعنی uint32 مسطح) ذخیره می‌شوند، نه VEC3.
    # indices array شکل (N, 3) دارد؛ آن را flatten می‌کنیم به (N*3,)
    indices_flat = indices.astype(np.uint32).flatten()
    bv = add_buffer(indices_flat.tobytes(), target=34963)  # ELEMENT_ARRAY_BUFFER
    idx_acc = add_accessor_uint(bv, n_indices)
    # JOINTS_0 (uint16 vec4)
    bv = add_buffer(joints.tobytes(), target=34962)
    joints_acc = add_accessor_ushort(bv, n_vertices, "VEC4")
    # WEIGHTS_0 (float vec4)
    bv = add_buffer(weights.tobytes(), target=34962)
    weights_acc = add_accessor_float4(bv, n_vertices)
    # INV_BIND_MATRICES (float 4x4 = 16 floats per bone)
    bv = add_buffer(inv_bind_flat.tobytes(), target=None)
    inv_bind_acc = add_accessor_float_mat4(bv, n_bones)

    # ۷) ساخت Animation tracks
    animations = []
    # برای هر انیمیشن: همه‌ی (bone, type) که در keys هستند را به channels تبدیل کن
    for anim_name in ANIM_NAMES:
        builder, duration = ANIM_BUILDERS[anim_name]
        keys = builder(duration)
        # گروه‌بندی keys بر اساس (bone, type)
        # نوع: rotation = "rotation", translation = "translation"
        groups: Dict[Tuple[str, str], List[Tuple[float, np.ndarray]]] = {}
        for t, bone, rot, trans in keys:
            if bone in BONE_NAMES:
                bone_idx = BONE_NAMES.index(bone)
                if (bone_idx, "rotation") not in groups:
                    groups[(bone_idx, "rotation")] = []
                groups[(bone_idx, "rotation")].append((t, rot))
                if (bone_idx, "translation") not in groups:
                    groups[(bone_idx, "translation")] = []
                # delta translation = trans - rest position
                rest_pos = bone_rest[bone_idx]
                delta = trans - rest_pos
                # فقط اگر delta ≠ 0 اضافه کن (برای صرفه‌جویی)
                if np.any(np.abs(delta) > 1e-6):
                    groups[(bone_idx, "translation")].append((t, delta.astype(np.float32)))
        # ساخت samplers و channels برای این انیمیشن
        anim_samplers = []
        anim_channels = []
        for (bone_idx, attr), key_list in groups.items():
            # فقط timestep های یکتا (چند bone ممکن است همان time را داشته باشند)
            times = sorted(set(t for t, _ in key_list))
            # times buffer
            times_arr = np.array(times, dtype=np.float32)
            bv = add_buffer(times_arr.tobytes(), target=None)
            times_acc = add_accessor_float(bv, len(times), [times[0]], [times[-1]])
            # values buffer: rotation = 4 float (VEC4), translation = 3 float (VEC3)
            values_list = []
            for t in times:
                # پیداکردن value برای این t
                val = None
                for kt, kv in key_list:
                    if abs(kt - t) < 1e-6:
                        val = kv
                        break
                if val is None:
                    # fallback: identity
                    if attr == "rotation":
                        val = id_quat()
                    else:
                        val = np.array([0, 0, 0], dtype=np.float32)
                values_list.append(val)
            values_arr = np.array(values_list, dtype=np.float32)
            bv = add_buffer(values_arr.tobytes(), target=None)
            if attr == "rotation":
                values_acc = add_accessor_float4(bv, len(times))
            else:  # translation
                values_acc = add_accessor_float3(bv, len(times))
            sampler_idx = len(anim_samplers)
            anim_samplers.append(AnimationSampler(input=times_acc, output=values_acc,
                                                 interpolation="LINEAR"))
            # channel target
            anim_channels.append(AnimationChannel(
                sampler=sampler_idx,
                target=AnimationChannelTarget(node=bone_idx, path=attr)
            ))
        # افزودن animation
        animations.append(Animation(name=anim_name, samplers=anim_samplers, channels=anim_channels))

    # ۸) ساخت Material (PBR با رنگ گونه)
    material = Material(
        name=f"{slug}_mat",
        pbrMetallicRoughness=PbrMetallicRoughness(
            baseColorFactor=color + [1.0],
            metallicFactor=0.05,
            roughnessFactor=0.5,
        ),
    )

    # ۹) ساخت Mesh
    mesh = Mesh(
        name=f"{slug}_mesh",
        primitives=[Primitive(
            attributes={"POSITION": pos_acc, "NORMAL": norm_acc, "JOINTS_0": joints_acc, "WEIGHTS_0": weights_acc},
            indices=idx_acc,
            material=0,
            mode=4,  # TRIANGLES
        )]
    )

    # ۱۰) ساخت Nodes (هر استخوان یک Node + یک Node برای مش)
    # Node 0 = mesh node, Node 1..21 = bones
    # ترتیب nodes: [mesh_node, bone_0 (Root), bone_1 (Spine), ...]
    nodes = []
    # mesh node
    nodes.append(Node(mesh=0, skin=0, name="Creature"))
    # bone nodes
    for i, (name, parent, pos) in enumerate(BONES_DEF):
        # parent در BONES_DEF به bone_idx اشاره می‌کند؛ اما در nodes، bone_idx + 1 است
        node_parent = -1 if parent < 0 else parent + 1
        pos_arr = np.array(pos, dtype=np.float32)
        nodes.append(Node(name=name, translation=pos_arr.tolist(), children=[]))
    # اضافه‌کردن children به parents
    for i, (name, parent, pos) in enumerate(BONES_DEF):
        if parent >= 0:
            nodes[parent + 1].children.append(i + 1)
    # mesh node parent = root bone (یا هیچ؟)
    # در glTF، mesh node نباید فرزند bone node باشد (مستقل است ولی skin به bones اشاره می‌کند)
    # پس mesh node مستقل می‌ماند

    # ۱۱) ساخت Skin
    skin = Skin(
        inverseBindMatrices=inv_bind_acc,
        joints=list(range(1, 1 + n_bones)),  # bone node indices
        name=f"{slug}_skin",
    )

    # ۱۲) ساخت Scene
    scene = Scene(nodes=[0])  # فقط mesh node را به scene اضافه می‌کنیم (bones از طریق skin)

    # ۱۳) ساخت gltf object
    gltf = GLTF2(
        asset=Asset(version="2.0", generator="Creature Lab GLB Generator"),
        scenes=[scene],
        scene=0,
        nodes=nodes,
        meshes=[mesh],
        materials=[material],
        skins=[skin],
        animations=animations,
        buffers=[Buffer(byteLength=0)],  # بعداً پر می‌شود
        bufferViews=buffer_views,
        accessors=accessors,
    )
    gltf.buffers[0].byteLength = len(bin_data)

    # ۱۴) serialize به GLB
    # استفاده از to_dict یا gltf_to_json از pygltflib
    json_str = gltf.gltf_to_json()
    json_bytes = json_str.encode("utf-8")
    # پد json تا 4-byte alignment با space (0x20)
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    # ساخت GLB
    # header: 12 bytes (magic, version, length)
    # chunk 1: JSON (length, type='JSON', data)
    # chunk 2: BIN (length, type='BIN\0', data)
    total_length = 12 + 8 + len(json_bytes) + 8 + len(bin_data)
    out = bytearray()
    out += struct.pack("<I", 0x46546C67)  # magic "glTF"
    out += struct.pack("<I", 2)          # version
    out += struct.pack("<I", total_length)
    # JSON chunk
    out += struct.pack("<I", len(json_bytes))
    out += struct.pack("<I", 0x4E4F534A)  # "JSON"
    out += json_bytes
    # BIN chunk
    out += struct.pack("<I", len(bin_data))
    out += struct.pack("<I", 0x004E4942)  # "BIN\0"
    out += bin_data

    with open(output_path, "wb") as f:
        f.write(out)
    print(f"  Generated: {output_path} ({len(out)} bytes, {n_vertices} verts, {n_bones} bones, {len(animations)} animations)")


if __name__ == "__main__":
    import sys
    target_dir = sys.argv[1] if len(sys.argv) > 1 else "/home/z/my-project/creature_lab_v0.3/assets/creatures/models/"
    os.makedirs(target_dir, exist_ok=True)
    print(f"Generating 10 GLB files in {target_dir}")
    for sp in SPECIES:
        out = os.path.join(target_dir, sp["slug"] + ".glb")
        build_glb(sp, out)
    print("Done.")
