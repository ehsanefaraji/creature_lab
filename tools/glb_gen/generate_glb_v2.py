"""
generate_glb_v2.py — ساخت ۱۰ فایل GLB اختصاصی با ریگ، وزن‌دهی، انیمیشن و متریال PBR.

خروجی: ۱۰ فایل <slug>.glb در پوشه‌ی هدف.
هر فایل شامل:
- مش اختصاصی (از build_10_species.py)
- اسکلت ۲۱-استخوانی با rest position
- وزن‌دهی vertex به استخوان‌ها (هر vertex به ۱-۲ استخوان)
- ۱۴ انیمیشن کی‌فریم استخانی (مطابق AnimNames پروژه)
- متریال PBR با رنگ گونه
"""

import os, sys, json, struct, math
import numpy as np
from typing import List, Tuple, Dict, Optional

# اضافه کردن مسیر برای import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_10_species import SPECIES_BUILDERS

# ============================================================================
# داده‌ی گونه‌ها (رنگ‌ها از species_catalog.gd)
# ============================================================================
SPECIES_DATA = {
    "slimy":        {"color": [0.384, 0.851, 0.769], "accent": [1.0, 0.882, 0.541]},
    "flame_tail":   {"color": [1.0, 0.596, 0.408], "accent": [1.0, 0.878, 0.486]},
    "cloud_wool":   {"color": [0.663, 0.722, 1.0],  "accent": [0.969, 0.941, 1.0]},
    "night_glow":   {"color": [0.741, 0.549, 1.0],  "accent": [1.0, 0.945, 0.541]},
    "moss_foot":    {"color": [0.541, 0.804, 0.451], "accent": [0.953, 0.831, 0.541]},
    "frost_horn":   {"color": [0.722, 0.902, 1.0],   "accent": [0.910, 0.957, 1.0]},
    "stone_hide":   {"color": [0.784, 0.608, 0.420], "accent": [0.541, 0.416, 0.290]},
    "pearl_shell":  {"color": [1.0, 0.784, 0.902],  "accent": [1.0, 0.973, 0.984]},
    "wind_balloon": {"color": [1.0, 0.961, 0.722],  "accent": [1.0, 0.914, 0.651]},
    "bloom_tail":   {"color": [1.0, 0.702, 0.820],   "accent": [1.0, 0.910, 0.945]},
}

# ============================================================================
# اسکلت ۲۱ استخوانی (مطابق spec)
# ============================================================================
BONES_DEF = [
    ("Root",     -1, [0.0, 0.0, 0.0]),
    ("Spine",    0,  [0.0, 0.4, 0.0]),
    ("Chest",    1,  [0.0, 0.7, 0.0]),
    ("Neck",     2,  [0.0, 0.95, 0.0]),
    ("Head",     3,  [0.0, 1.15, 0.0]),
    ("Eye_L",    4,  [-0.20, 1.30, 0.45]),
    ("Eye_R",    4,  [0.20, 1.30, 0.45]),
    ("Jaw",      4,  [0.0, 1.05, 0.55]),
    ("Ear_L",    4,  [-0.35, 1.45, 0.0]),
    ("Ear_R",    4,  [0.35, 1.45, 0.0]),
    ("Arm_L",    2,  [-0.50, 0.70, 0.0]),
    ("Arm_R",    2,  [0.50, 0.70, 0.0]),
    ("Hand_L",   10, [-0.60, 0.40, 0.0]),
    ("Hand_R",   11, [0.60, 0.40, 0.0]),
    ("Leg_L",    0,  [-0.25, 0.0, 0.10]),
    ("Leg_R",    0,  [0.25, 0.0, 0.10]),
    ("Foot_L",   14, [-0.25, -0.15, 0.10]),
    ("Foot_R",   15, [0.25, -0.15, 0.10]),
    ("Tail_01",  0,  [0.0, 0.30, -0.40]),
    ("Tail_02",  18, [0.0, 0.40, -0.60]),
    ("Tail_03",  19, [0.0, 0.40, -0.85]),
]
BONE_NAMES = [b[0] for b in BONES_DEF]
BONE_PARENTS = [b[1] for b in BONES_DEF]
BONE_REST_POS = [np.array(b[2], dtype=np.float32) for b in BONES_DEF]

# ============================================================================
# ۱۴ انیمیشن کی‌فریم استخانی (مطابق AnimNames پروژه)
# ============================================================================
ANIM_NAMES = [
    "idle", "walk", "run", "jump", "land",
    "happy", "sad", "hungry", "eat", "play",
    "sleep", "discover", "evolve", "reaction"
]

def id_quat() -> np.ndarray:
    return np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)

def quat_from_euler(x_deg: float, y_deg: float, z_deg: float) -> np.ndarray:
    x = math.radians(x_deg); y = math.radians(y_deg); z = math.radians(z_deg)
    cx, sx = math.cos(x/2), math.sin(x/2)
    cy, sy = math.cos(y/2), math.sin(y/2)
    cz, sz = math.cos(z/2), math.sin(z/2)
    w = cx*cy*cz + sx*sy*sz
    qx = sx*cy*cz - cx*sy*sz
    qy = cx*sy*cz + sx*cy*sz
    qz = cx*cy*sz - sx*sy*cz
    return np.array([qx, qy, qz, w], dtype=np.float32)

# --- انیمیشن‌ها ---
def anim_idle(duration: float = 2.4, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        breath = math.sin(t * math.pi * 2 / 2.4) * 0.04
        keys.append((t, "Spine", quat_from_euler(breath * 20, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Chest", quat_from_euler(breath * 25, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        head_yaw = math.sin(t * 0.6) * 0.1
        keys.append((t, "Head", quat_from_euler(0, head_yaw * 30, 0), np.array([0, 0, 0], dtype=np.float32)))
        if 1.5 <= t <= 1.7:
            blink = quat_from_euler(80, 0, 0)
        else:
            blink = id_quat()
        keys.append((t, "Eye_L", blink, np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Eye_R", blink, np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_walk(duration: float = 1.0, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        phase = t / 1.0 * math.pi * 2
        keys.append((t, "Leg_L", quat_from_euler(0, 0, math.sin(phase) * 20), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Leg_R", quat_from_euler(0, 0, math.sin(phase + math.pi) * 20), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Foot_L", quat_from_euler(math.sin(phase) * 15, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Foot_R", quat_from_euler(math.sin(phase + math.pi) * 15, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, math.sin(phase + math.pi) * 15), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, math.sin(phase) * 15), np.array([0, 0, 0], dtype=np.float32)))
        body_y = abs(math.sin(phase)) * 0.04
        keys.append((t, "Root", id_quat(), np.array([0, body_y, 0], dtype=np.float32)))
        keys.append((t, "Head", quat_from_euler(0, math.sin(phase) * 8, 0), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_run(duration: float = 0.55, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        phase = t / 0.55 * math.pi * 2
        keys.append((t, "Leg_L", quat_from_euler(0, 0, math.sin(phase) * 35), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Leg_R", quat_from_euler(0, 0, math.sin(phase + math.pi) * 35), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Foot_L", quat_from_euler(math.sin(phase) * 25, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Foot_R", quat_from_euler(math.sin(phase + math.pi) * 25, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, math.sin(phase + math.pi) * 30), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, math.sin(phase) * 30), np.array([0, 0, 0], dtype=np.float32)))
        body_y = abs(math.sin(phase)) * 0.10
        keys.append((t, "Root", id_quat(), np.array([0, body_y, 0], dtype=np.float32)))
        keys.append((t, "Head", quat_from_euler(-math.sin(phase) * 10, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_jump(duration: float = 0.7, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        progress = t / 0.7
        h = math.sin(progress * math.pi) * 0.5
        keys.append((t, "Root", id_quat(), np.array([0, h, 0], dtype=np.float32)))
        if progress < 0.2 or progress > 0.8:
            leg_rot = quat_from_euler(20, 0, 0)
        else:
            leg_rot = quat_from_euler(-10, 0, 0)
        keys.append((t, "Leg_L", leg_rot, np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Leg_R", leg_rot, np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -math.sin(progress * math.pi) * 40), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, math.sin(progress * math.pi) * 40), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_land(duration: float = 0.4, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        progress = t / 0.4
        squash = math.exp(-progress * 5) * math.cos(progress * 8) * 0.15
        keys.append((t, "Root", id_quat(), np.array([0, -0.10 + squash, 0], dtype=np.float32)))
        keys.append((t, "Spine", quat_from_euler(0, 0, squash * 10), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Leg_L", quat_from_euler(15, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Leg_R", quat_from_euler(15, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_happy(duration: float = 1.2, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        hop_phase = (t / 0.4) % 1.0
        hop_y = math.sin(hop_phase * math.pi) * 0.3
        keys.append((t, "Root", id_quat(), np.array([0, hop_y, 0], dtype=np.float32)))
        keys.append((t, "Head", quat_from_euler(-10, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -45), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, 45), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Chest", quat_from_euler(0, math.sin(t * 4) * 15, 0), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_sad(duration: float = 2.6, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        keys.append((t, "Head", quat_from_euler(20, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Spine", quat_from_euler(8, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, 10), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, -10), np.array([0, 0, 0], dtype=np.float32)))
        breath = math.sin(t * 0.5) * 0.02
        keys.append((t, "Chest", quat_from_euler(0, 0, 0), np.array([0, breath, 0], dtype=np.float32)))
    return keys

def anim_hungry(duration: float = 1.4, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        phase = t / 1.4 * math.pi * 2
        keys.append((t, "Head", quat_from_euler(15, math.sin(phase) * 15, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Spine", quat_from_euler(10, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(60, 0, -30), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(60, 0, 30), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Jaw", quat_from_euler(20, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_eat(duration: float = 1.2, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        phase = t / 0.3 * math.pi * 2
        jaw_open = (math.sin(phase) + 1) / 2 * 25
        keys.append((t, "Jaw", quat_from_euler(jaw_open, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Head", quat_from_euler(15, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Spine", quat_from_euler(0, math.sin(phase) * 5, 0), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_play(duration: float = 1.6, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        yaw = (t / 1.6) * 360
        keys.append((t, "Root", quat_from_euler(0, yaw, 0), np.array([0, abs(math.sin(t * 4)) * 0.15, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -60), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, 60), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Head", quat_from_euler(-15, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Tail_01", quat_from_euler(0, math.sin(t * 6) * 20, 0), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_sleep(duration: float = 3.0, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        keys.append((t, "Root", quat_from_euler(-90, 0, 0), np.array([0, -0.20, 0], dtype=np.float32)))
        keys.append((t, "Spine", quat_from_euler(0, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        breath = math.sin(t * 0.8) * 0.05
        keys.append((t, "Chest", id_quat(), np.array([0, breath, 0], dtype=np.float32)))
        keys.append((t, "Head", quat_from_euler(0, 20, 10), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, 30), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, -30), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Eye_L", quat_from_euler(80, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Eye_R", quat_from_euler(80, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_discover(duration: float = 1.0, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        progress = t / 1.0
        head_pitch = -25 + math.sin(progress * math.pi) * 5
        keys.append((t, "Head", quat_from_euler(head_pitch, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Eye_L", id_quat(), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Eye_R", id_quat(), np.array([0, 0, 0], dtype=np.float32)))
        lift = math.sin(progress * math.pi) * 0.08
        keys.append((t, "Root", id_quat(), np.array([0, lift, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -20), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, 20), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_evolve(duration: float = 2.0, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        yaw = (t / 2.0) * 720
        lift = math.sin(t * math.pi) * 0.3
        keys.append((t, "Root", quat_from_euler(0, yaw, 0), np.array([0, lift, 0], dtype=np.float32)))
        arm_angle = math.sin(t * math.pi) * 60
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -arm_angle), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, arm_angle), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Head", quat_from_euler(-15, 0, 0), np.array([0, 0, 0], dtype=np.float32)))
    return keys

def anim_reaction(duration: float = 0.6, fps: int = 30):
    keys = []
    n = int(duration * fps)
    for i in range(n + 1):
        t = i / fps
        shake = math.sin(t * 30) * 0.05
        keys.append((t, "Root", id_quat(), np.array([shake, 0, 0], dtype=np.float32)))
        keys.append((t, "Spine", quat_from_euler(0, shake * 20, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Head", quat_from_euler(-15, shake * 30, 0), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_L", quat_from_euler(0, 0, -60), np.array([0, 0, 0], dtype=np.float32)))
        keys.append((t, "Arm_R", quat_from_euler(0, 0, 60), np.array([0, 0, 0], dtype=np.float32)))
    return keys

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
# ساخت فایل GLB
# ============================================================================
def build_glb(slug: str, output_path: str) -> None:
    species = SPECIES_DATA[slug]
    color = species["color"]
    sil_builder = SPECIES_BUILDERS[slug]

    # ۱) مش
    mb = sil_builder()
    vertices, normals, indices, per_vertex_weights = mb.build()
    n_vertices = len(vertices)
    n_indices = indices.size

    # ۲) اسکلت: rest positions و inverse bind matrices
    n_bones = len(BONE_NAMES)
    world_rest = [np.eye(4, dtype=np.float32) for _ in range(n_bones)]
    for i, (name, parent, local_pos) in enumerate(BONES_DEF):
        local = np.eye(4, dtype=np.float32)
        local[:3, 3] = local_pos
        if parent < 0:
            world_rest[i] = local
        else:
            world_rest[i] = world_rest[parent] @ local
    inv_bind_mats = [np.linalg.inv(world_rest[i]) for i in range(n_bones)]
    inv_bind_flat = np.array([m for m in inv_bind_mats], dtype=np.float32).flatten()

    # ۳) وزن‌دهی vertex (هر vertex به ۱-۲ استخوان)
    joints = np.zeros((n_vertices, 4), dtype=np.uint16)
    weights = np.zeros((n_vertices, 4), dtype=np.float32)
    for i, vw in enumerate(per_vertex_weights):
        # فقط ۴ استخوان اول (با توجه به محدودیت موبایل)
        for k, (bone_name, w) in enumerate(vw[:4]):
            if bone_name in BONE_NAMES:
                joints[i, k] = BONE_NAMES.index(bone_name)
                weights[i, k] = w

    # ۴) ساخت GLB
    bin_data = bytearray()
    buffer_views = []
    accessors = []

    def add_buffer(data: bytes, target: Optional[int] = None) -> int:
        while len(bin_data) % 4 != 0:
            bin_data.append(0)
        offset = len(bin_data)
        bin_data.extend(data)
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data)})
        if target is not None:
            buffer_views[-1]["target"] = target
        return bv_idx

    def add_acc_float3(bv_idx, count, min_v=None, max_v=None):
        a = {"bufferView": bv_idx, "componentType": 5126, "count": count, "type": "VEC3"}
        if min_v is not None:
            a["min"] = list(min_v); a["max"] = list(max_v)
        accessors.append(a)
        return len(accessors) - 1

    def add_acc_float4(bv_idx, count):
        accessors.append({"bufferView": bv_idx, "componentType": 5126, "count": count, "type": "VEC4"})
        return len(accessors) - 1

    def add_acc_ushort(bv_idx, count, type_str):
        accessors.append({"bufferView": bv_idx, "componentType": 5123, "count": count, "type": type_str})
        return len(accessors) - 1

    def add_acc_uint(bv_idx, count):
        accessors.append({"bufferView": bv_idx, "componentType": 5125, "count": count, "type": "SCALAR"})
        return len(accessors) - 1

    def add_acc_float(bv_idx, count, min_v=None, max_v=None):
        a = {"bufferView": bv_idx, "componentType": 5126, "count": count, "type": "SCALAR"}
        if min_v is not None:
            a["min"] = list(min_v); a["max"] = list(max_v)
        accessors.append(a)
        return len(accessors) - 1

    def add_acc_mat4(bv_idx, count):
        accessors.append({"bufferView": bv_idx, "componentType": 5126, "count": count, "type": "MAT4"})
        return len(accessors) - 1

    # POSITION
    bv = add_buffer(vertices.tobytes(), target=34962)
    v_min = vertices.min(axis=0).tolist()
    v_max = vertices.max(axis=0).tolist()
    pos_acc = add_acc_float3(bv, n_vertices, v_min, v_max)
    # NORMAL
    bv = add_buffer(normals.tobytes(), target=34962)
    norm_acc = add_acc_float3(bv, n_vertices)
    # INDEX (flatten شده)
    indices_flat = indices.astype(np.uint32).flatten()
    bv = add_buffer(indices_flat.tobytes(), target=34963)
    idx_acc = add_acc_uint(bv, n_indices)
    # JOINTS_0
    bv = add_buffer(joints.tobytes(), target=34962)
    joints_acc = add_acc_ushort(bv, n_vertices, "VEC4")
    # WEIGHTS_0
    bv = add_buffer(weights.tobytes(), target=34962)
    weights_acc = add_acc_float4(bv, n_vertices)
    # INV_BIND_MATRICES
    bv = add_buffer(inv_bind_flat.tobytes())
    inv_bind_acc = add_acc_mat4(bv, n_bones)

    # ۵) انیمیشن‌ها
    animations = []
    for anim_name in ANIM_NAMES:
        builder, duration = ANIM_BUILDERS[anim_name]
        keys = builder(duration)
        # گروه‌بندی keys بر اساس (bone, type)
        groups: Dict[Tuple[int, str], List[Tuple[float, np.ndarray]]] = {}
        for t, bone, rot, trans in keys:
            if bone in BONE_NAMES:
                bone_idx = BONE_NAMES.index(bone)
                if (bone_idx, "rotation") not in groups:
                    groups[(bone_idx, "rotation")] = []
                groups[(bone_idx, "rotation")].append((t, rot))
                if (bone_idx, "translation") not in groups:
                    groups[(bone_idx, "translation")] = []
                rest_pos = BONE_REST_POS[bone_idx]
                delta = trans - rest_pos
                if np.any(np.abs(delta) > 1e-6):
                    groups[(bone_idx, "translation")].append((t, delta.astype(np.float32)))
        # ساخت samplers و channels
        anim_samplers = []
        anim_channels = []
        for (bone_idx, attr), key_list in groups.items():
            times = sorted(set(t for t, _ in key_list))
            times_arr = np.array(times, dtype=np.float32)
            bv = add_buffer(times_arr.tobytes())
            times_acc = add_acc_float(bv, len(times), [times[0]], [times[-1]])
            values_list = []
            for t in times:
                val = None
                for kt, kv in key_list:
                    if abs(kt - t) < 1e-6:
                        val = kv
                        break
                if val is None:
                    if attr == "rotation":
                        val = id_quat()
                    else:
                        val = np.array([0, 0, 0], dtype=np.float32)
                values_list.append(val)
            values_arr = np.array(values_list, dtype=np.float32)
            bv = add_buffer(values_arr.tobytes())
            if attr == "rotation":
                values_acc = add_acc_float4(bv, len(times))
            else:
                values_acc = add_acc_float3(bv, len(times))
            sampler_idx = len(anim_samplers)
            anim_samplers.append({"input": times_acc, "output": values_acc, "interpolation": "LINEAR"})
            anim_channels.append({"sampler": sampler_idx, "target": {"node": bone_idx, "path": attr}})
        animations.append({"name": anim_name, "samplers": anim_samplers, "channels": anim_channels})

    # ۶) Material
    material = {
        "name": f"{slug}_mat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [color[0], color[1], color[2], 1.0],
            "metallicFactor": 0.05,
            "roughnessFactor": 0.5,
        },
    }

    # ۷) Mesh
    mesh = {
        "name": f"{slug}_mesh",
        "primitives": [{
            "attributes": {"POSITION": pos_acc, "NORMAL": norm_acc, "JOINTS_0": joints_acc, "WEIGHTS_0": weights_acc},
            "indices": idx_acc,
            "material": 0,
            "mode": 4,
        }],
    }

    # ۸) Nodes: node 0 = mesh, nodes 1..21 = bones
    nodes = [{"mesh": 0, "skin": 0, "name": "Creature"}]
    for i, (name, parent, pos) in enumerate(BONES_DEF):
        pos_arr = np.array(pos, dtype=np.float32)
        nodes.append({"name": name, "translation": pos_arr.tolist(), "children": []})
    for i, (name, parent, pos) in enumerate(BONES_DEF):
        if parent >= 0:
            nodes[parent + 1]["children"].append(i + 1)

    # ۹) Skin
    skin = {"inverseBindMatrices": inv_bind_acc, "joints": list(range(1, 1 + n_bones)), "name": f"{slug}_skin"}

    # ۱۰) Scene
    scene = {"nodes": [0]}

    # ۱۱) GLTF JSON
    gltf = {
        "asset": {"version": "2.0", "generator": "Creature Lab GLB Generator v2"},
        "scenes": [scene],
        "scene": 0,
        "nodes": nodes,
        "meshes": [mesh],
        "materials": [material],
        "skins": [skin],
        "animations": animations,
        "buffers": [{"byteLength": len(bin_data)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    # ۱۲) GLB
    total_length = 12 + 8 + len(json_bytes) + 8 + len(bin_data)
    out = bytearray()
    out += struct.pack("<I", 0x46546C67)
    out += struct.pack("<I", 2)
    out += struct.pack("<I", total_length)
    out += struct.pack("<I", len(json_bytes))
    out += struct.pack("<I", 0x4E4F534A)
    out += json_bytes
    out += struct.pack("<I", len(bin_data))
    out += struct.pack("<I", 0x004E4942)
    out += bin_data

    with open(output_path, "wb") as f:
        f.write(out)
    print(f"  Generated: {output_path} ({len(out)} bytes, {n_vertices} verts, {n_bones} bones, {len(animations)} animations)")


if __name__ == "__main__":
    target_dir = sys.argv[1] if len(sys.argv) > 1 else "/home/z/my-project/creature_lab_v0.3/assets/creatures/models/"
    os.makedirs(target_dir, exist_ok=True)
    print(f"Generating 10 species-specific GLB files in {target_dir}")
    for slug in SPECIES_DATA:
        out = os.path.join(target_dir, slug + ".glb")
        build_glb(slug, out)
    print("Done.")
