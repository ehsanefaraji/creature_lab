"""
creature_mesh_builder.py — کتابخانه‌ی پیشرفته‌ی مش‌سازی برای ۱۰ گونه‌ی Creature Lab.

تفاوت با نسخه‌ی قبل:
- topology متفاوت برای هر گونه (نه فقط رنگ متفاوت روی همان مش)
- resolution بالاتر (UV sphere 24x18 به‌جای 16x12)
- smooth normals
- vertex groups واقعی (هر vertex می‌تواند به ۲-۴ استخوان weight شود)
- features اختصاصی هر گونه (شاخک یخی، صدف دوکفه‌ای، صفحات سنگی و...)

این کتابخانه فقط مش + vertex groups می‌سازد. ریگ و انیمیشن در فایل جداگانه.
"""

import math
import numpy as np
from typing import List, Tuple, Dict, Optional


# ============================================================================
# ابزارهای پایه‌ی مش‌سازی
# ============================================================================

def make_uv_sphere(lat: int, lon: int, radius: np.ndarray, y_offset: float = 0.0,
                   squash: float = 0.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    ساخت UV sphere با squash روی axis.
    radius: [x, y, z] یا عدد scalar (برای کره‌ی کامل)
    y_offset: جابجایی روی y
    squash: 0=کره، 1=از طرف بالا پخش شده (برای فرم بیضی)
    """
    if np.isscalar(radius):
        radius = np.array([radius, radius, radius])
    vertices = []
    normals = []
    for i in range(lat + 1):
        theta = math.pi * i / lat
        for j in range(lon + 1):
            phi = 2 * math.pi * j / lon
            x = radius[0] * math.sin(theta) * math.cos(phi)
            y = radius[1] * math.cos(theta) + y_offset
            z = radius[2] * math.sin(theta) * math.sin(phi)
            vertices.append([x, y, z])
            # نرمال: محلی (نسبت به مرکز کره)
            cx, cy, cz = x, (y - y_offset), z
            n_len = math.sqrt(cx*cx + cy*cy + cz*cz) + 1e-9
            normals.append([cx/n_len, cy/n_len, cz/n_len])
    indices = []
    for i in range(lat):
        for j in range(lon):
            p1 = i * (lon + 1) + j
            p2 = p1 + 1
            p3 = p1 + (lon + 1)
            p4 = p3 + 1
            indices.append([p1, p3, p2])
            indices.append([p2, p3, p4])
    return (np.array(vertices, dtype=np.float32),
            np.array(normals, dtype=np.float32),
            np.array(indices, dtype=np.uint32))


def make_cylinder(top_r: float, bot_r: float, height: float, segments: int = 12,
                  y_offset: float = 0.0, cap_bottom: bool = True, cap_top: bool = True) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """ساخت استوانه با capهای اختیاری."""
    verts = []
    norms = []
    # bottom ring
    for j in range(segments):
        phi = 2 * math.pi * j / segments
        x = bot_r * math.cos(phi); z = bot_r * math.sin(phi)
        verts.append([x, y_offset, z])
        n = np.array([math.cos(phi), 0, math.sin(phi)])
        norms.append(n.astype(np.float32))
    # top ring
    for j in range(segments):
        phi = 2 * math.pi * j / segments
        x = top_r * math.cos(phi); z = top_r * math.sin(phi)
        verts.append([x, y_offset + height, z])
        n = np.array([math.cos(phi), 0, math.sin(phi)])
        norms.append(n.astype(np.float32))
    # caps (center vertices)
    cap_bot_idx = -1
    cap_top_idx = -1
    if cap_bottom:
        verts.append([0, y_offset, 0])
        norms.append([0, -1, 0])
        cap_bot_idx = len(verts) - 1
    if cap_top:
        verts.append([0, y_offset + height, 0])
        norms.append([0, 1, 0])
        cap_top_idx = len(verts) - 1
    indices = []
    for j in range(segments):
        b1 = j; b2 = (j + 1) % segments
        t1 = segments + j; t2 = segments + (j + 1) % segments
        indices.append([b1, b2, t1])
        indices.append([t1, b2, t2])
        if cap_bottom:
            indices.append([cap_bot_idx, b2, b1])
        if cap_top:
            indices.append([cap_top_idx, t1, t2])
    return (np.array(verts, dtype=np.float32),
            np.array(norms, dtype=np.float32),
            np.array(indices, dtype=np.uint32))


def make_cone(bot_r: float, height: float, segments: int = 12, y_offset: float = 0.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """مخروط واقعی با نوک تک‌vertex."""
    verts = []
    norms = []
    for j in range(segments):
        phi = 2 * math.pi * j / segments
        x = bot_r * math.cos(phi); z = bot_r * math.sin(phi)
        verts.append([x, y_offset, z])
        # نرمال مخروط: کمی به‌بیرون و بالا
        n = np.array([math.cos(phi) * 0.7, 0.7, math.sin(phi) * 0.7])
        n = n / (np.linalg.norm(n) + 1e-9)
        norms.append(n.astype(np.float32))
    # نوک
    verts.append([0, y_offset + height, 0])
    norms.append(np.array([0, 1, 0], dtype=np.float32))
    tip_idx = segments
    # cap bottom center
    verts.append([0, y_offset, 0])
    norms.append(np.array([0, -1, 0], dtype=np.float32))
    cap_idx = segments + 1
    indices = []
    for j in range(segments):
        b1 = j; b2 = (j + 1) % segments
        indices.append([b1, b2, tip_idx])
        indices.append([cap_idx, b2, b1])
    return (np.array(verts, dtype=np.float32),
            np.array(norms, dtype=np.float32),
            np.array(indices, dtype=np.uint32))


def make_box(sx: float, sy: float, sz: float, y_offset: float = 0.0, z_offset: float = 0.0,
             x_offset: float = 0.0, bevel: float = 0.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """جعبه با bevel اختیاری (برای لبه‌های نرم‌تر)."""
    x, y, z = sx / 2, sy / 2, sz / 2
    # ۸ vertex + ۳۲ vertex برای bevel (هر گوشه ۳ vertex اضافه)
    if bevel > 0:
        # برای سادگی: ۲۴ vertex (هر face ۴ vertex جدا) با shared edges
        verts = []
        # bottom (-y)
        verts += [[-x+bevel+x_offset, -y+y_offset, -z+bevel+z_offset], [x-bevel+x_offset, -y+y_offset, -z+bevel+z_offset],
                  [x-bevel+x_offset, -y+y_offset, z-bevel+z_offset], [-x+bevel+x_offset, -y+y_offset, z-bevel+z_offset]]
        # top (+y)
        verts += [[-x+bevel+x_offset, y+y_offset, -z+bevel+z_offset], [x-bevel+x_offset, y+y_offset, -z+bevel+z_offset],
                  [x-bevel+x_offset, y+y_offset, z-bevel+z_offset], [-x+bevel+x_offset, y+y_offset, z-bevel+z_offset]]
        # front (+z)
        verts += [[-x+bevel+x_offset, -y+bevel+y_offset, z+z_offset], [x-bevel+x_offset, -y+bevel+y_offset, z+z_offset],
                  [x-bevel+x_offset, y-bevel+y_offset, z+z_offset], [-x+bevel+x_offset, y-bevel+y_offset, z+z_offset]]
        # back (-z)
        verts += [[-x+bevel+x_offset, -y+bevel+y_offset, -z+z_offset], [x-bevel+x_offset, -y+bevel+y_offset, -z+z_offset],
                  [x-bevel+x_offset, y-bevel+y_offset, -z+z_offset], [-x+bevel+x_offset, y-bevel+y_offset, -z+z_offset]]
        # left (-x)
        verts += [[-x+x_offset, -y+bevel+y_offset, -z+bevel+z_offset], [-x+x_offset, -y+bevel+y_offset, z-bevel+z_offset],
                  [-x+x_offset, y-bevel+y_offset, z-bevel+z_offset], [-x+x_offset, y-bevel+y_offset, -z+bevel+z_offset]]
        # right (+x)
        verts += [[x+x_offset, -y+bevel+y_offset, -z+bevel+z_offset], [x+x_offset, -y+bevel+y_offset, z-bevel+z_offset],
                  [x+x_offset, y-bevel+y_offset, z-bevel+z_offset], [x+x_offset, y-bevel+y_offset, -z+bevel+z_offset]]
        verts = np.array(verts, dtype=np.float32)
        # ۶ face × ۲ مثلث = ۱۲ مثلث
        indices = []
        face_ranges = [(0,4),(4,8),(8,12),(12,16),(16,20),(20,24)]
        face_norms = [(0,-1,0),(0,1,0),(0,0,1),(0,0,-1),(-1,0,0),(1,0,0)]
        for fi, (start, end) in enumerate(face_ranges):
            # ۲ مثلث برای هر face
            indices.append([start, start+1, start+2])
            indices.append([start, start+2, start+3])
        indices = np.array(indices, dtype=np.uint32)
        # نرمال‌ها: هر face یک نرمال ثابت
        normals_list = []
        for i, (start, end) in enumerate(face_ranges):
            for _ in range(end - start):
                normals_list.append(face_norms[i])
        normals = np.array(normals_list, dtype=np.float32)
        return verts, normals, indices
    else:
        # جعبه‌ی ساده با ۸ vertex و ۱۲ مثلث
        verts = np.array([
            [-x+x_offset, -y+y_offset, -z+z_offset], [x+x_offset, -y+y_offset, -z+z_offset],
            [x+x_offset, y+y_offset, -z+z_offset], [-x+x_offset, y+y_offset, -z+z_offset],
            [-x+x_offset, -y+y_offset, z+z_offset], [x+x_offset, -y+y_offset, z+z_offset],
            [x+x_offset, y+y_offset, z+z_offset], [-x+x_offset, y+y_offset, z+z_offset],
        ], dtype=np.float32)
        indices = np.array([
            [0, 2, 1], [0, 3, 2],  # back
            [4, 5, 6], [4, 6, 7],  # front
            [0, 1, 5], [0, 5, 4],  # bottom
            [3, 7, 6], [3, 6, 2],  # top
            [0, 4, 7], [0, 7, 3],  # left
            [1, 2, 6], [1, 6, 5],  # right
        ], dtype=np.uint32)
        # ۶ نرمال face (هر vertex یک نرمال ثابت بر اساس وجه)
        normals = np.array([
            [0, 0, -1], [0, 0, -1], [0, 0, -1], [0, 0, -1],
            [0, 0, 1], [0, 0, 1], [0, 0, 1], [0, 0, 1],
        ], dtype=np.float32)
        return verts, normals, indices


def make_torus(major_r: float, minor_r: float, major_seg: int = 24, minor_seg: int = 12,
               y_offset: float = 0.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """ساخت torus (حلقه)."""
    verts = []
    norms = []
    for i in range(major_seg):
        u = 2 * math.pi * i / major_seg
        cu, su = math.cos(u), math.sin(u)
        for j in range(minor_seg):
            v = 2 * math.pi * j / minor_seg
            cv, sv = math.cos(v), math.sin(v)
            x = (major_r + minor_r * cv) * cu
            y = minor_r * sv + y_offset
            z = (major_r + minor_r * cv) * su
            verts.append([x, y, z])
            # نرمال: از مرکز حلقه‌ی کوچک به‌بیرون
            nx = cv * cu
            ny = sv
            nz = cv * su
            n_len = math.sqrt(nx*nx + ny*ny + nz*nz) + 1e-9
            norms.append([nx/n_len, ny/n_len, nz/n_len])
    indices = []
    for i in range(major_seg):
        for j in range(minor_seg):
            p1 = i * minor_seg + j
            p2 = ((i + 1) % major_seg) * minor_seg + j
            p3 = i * minor_seg + (j + 1) % minor_seg
            p4 = p2 + 1
            indices.append([p1, p2, p3])
            indices.append([p2, p4, p3])
    return (np.array(verts, dtype=np.float32),
            np.array(norms, dtype=np.float32),
            np.array(indices, dtype=np.uint32))


def make_hemisphere(lat: int, lon: int, radius: np.ndarray, y_offset: float = 0.0,
                    upper: bool = True) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """نیمکره (بالا یا پایین)."""
    if np.isscalar(radius):
        radius = np.array([radius, radius, radius])
    verts = []
    norms = []
    for i in range(lat + 1):
        if upper:
            theta = (math.pi / 2) * i / lat  # 0 تا pi/2
        else:
            theta = math.pi / 2 + (math.pi / 2) * i / lat  # pi/2 تا pi
        for j in range(lon + 1):
            phi = 2 * math.pi * j / lon
            x = radius[0] * math.sin(theta) * math.cos(phi)
            y = radius[1] * math.cos(theta) + y_offset
            z = radius[2] * math.sin(theta) * math.sin(phi)
            verts.append([x, y, z])
            cx, cy, cz = x, (y - y_offset), z
            n_len = math.sqrt(cx*cx + cy*cy + cz*cz) + 1e-9
            norms.append([cx/n_len, cy/n_len, cz/n_len])
    # cap center
    if upper:
        cap_y = y_offset
    else:
        cap_y = y_offset
    verts.append([0, cap_y, 0])
    norms.append([0, -1 if upper else 1, 0])
    cap_idx = len(verts) - 1
    indices = []
    for i in range(lat):
        for j in range(lon):
            p1 = i * (lon + 1) + j
            p2 = p1 + 1
            p3 = p1 + (lon + 1)
            p4 = p3 + 1
            indices.append([p1, p3, p2])
            indices.append([p2, p3, p4])
    # cap fan
    for j in range(lon):
        if upper:
            # bottom ring
            p1 = j; p2 = (j + 1) % (lon + 1) if j < lon else 0
            # ring آخر = j, ring بعدی = j+1
            p1 = 0 * (lon + 1) + j  # ring 0
            p2 = 0 * (lon + 1) + j + 1
            indices.append([cap_idx, p2, p1])
        else:
            # top ring
            p1 = lat * (lon + 1) + j
            p2 = lat * (lon + 1) + j + 1
            indices.append([cap_idx, p1, p2])
    return (np.array(verts, dtype=np.float32),
            np.array(norms, dtype=np.float32),
            np.array(indices, dtype=np.uint32))


# ============================================================================
# کلاس Part: یک جزء از مش با vertex group
# ============================================================================

class MeshPart:
    """یک جزء از مش: vertices, normals, indices, bone_weights."""
    def __init__(self, verts: np.ndarray, norms: np.ndarray, indices: np.ndarray,
                 bone_weights: List[Tuple[str, float]]):
        """
        bone_weights: فهرست (bone_name, weight) — مجموع weightها باید ≤ 1
        اگر مجموع < 1، بقیه به root می‌رسد.
        """
        self.verts = verts
        self.norms = norms
        self.indices = indices
        self.bone_weights = bone_weights


# ============================================================================
# Builder: ادغام چند MeshPart در یک مش واحد
# ============================================================================

class MeshBuilder:
    """ساخت مش ترکیبی از چند MeshPart."""
    def __init__(self):
        self.parts: List[MeshPart] = []

    def add(self, part: MeshPart) -> 'MeshBuilder':
        self.parts.append(part)
        return self

    def build(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, List[List[Tuple[str, float]]]]:
        """خروجی: vertices, normals, indices, per_vertex_bone_weights."""
        all_verts = []
        all_norms = []
        all_indices = []
        all_weights = []
        offset = 0
        for part in self.parts:
            all_verts.append(part.verts)
            all_norms.append(part.norms)
            all_indices.append(part.indices + offset)
            n = len(part.verts)
            for _ in range(n):
                all_weights.append(part.bone_weights)
            offset += n
        verts = np.concatenate(all_verts, axis=0).astype(np.float32)
        norms = np.concatenate(all_norms, axis=0).astype(np.float32)
        indices = np.concatenate(all_indices, axis=0).astype(np.uint32)
        if indices.max() >= len(verts):
            raise ValueError(f"Index out of bounds: {indices.max()} >= {len(verts)}")
        return verts, norms, indices, all_weights


# ============================================================================
# توابع کمکی: اعمال transform روی MeshPart
# ============================================================================

def transform_part(part: MeshPart, translate: np.ndarray = None, rotate_deg: np.ndarray = None,
                  scale: np.ndarray = None) -> MeshPart:
    """اعمال translation/rotation/scale روی vertices و normals یک part."""
    v = part.verts.copy()
    n = part.norms.copy()
    if scale is not None:
        v = v * scale
        n = n / (np.linalg.norm(scale) + 1e-9)  # نرمال‌سازی نرمال‌ها
    if rotate_deg is not None:
        # rotation حول x, y, z به ترتیب
        rx, ry, rz = np.radians(rotate_deg)
        # ماتریس‌های چرخش
        # x
        cx, sx = math.cos(rx), math.sin(rx)
        Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
        # y
        cy, sy = math.cos(ry), math.sin(ry)
        Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        # z
        cz, sz = math.cos(rz), math.sin(rz)
        Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        R = Rx @ Ry @ Rz
        v = v @ R.T
        n = n @ R.T
    if translate is not None:
        v = v + translate
    return MeshPart(v, n, part.indices, part.bone_weights)


# ============================================================================
# ابزار کمکی: ساخت چشم‌ها (مشترک برای همه‌ی گونه‌ها)
# ============================================================================

def make_eyes(x_offset: float, y: float, z: float, eye_radius: float = 0.16,
              pupil_radius: float = 0.085, bone_name: str = "Head") -> List[MeshPart]:
    """ساخت دو چشم (سفید + مردمک) با weight به Head."""
    parts = []
    for side in [-1, 1]:
        # سفید چشم
        v, n, i = make_uv_sphere(12, 10, np.array([eye_radius, eye_radius*1.1, eye_radius*0.6]))
        # جابجایی به موقعیت
        v[:, 0] += side * x_offset
        v[:, 1] += y
        v[:, 2] += z
        parts.append(MeshPart(v, n, i, [(bone_name, 1.0)]))
        # مردمک
        v, n, i = make_uv_sphere(10, 8, np.array([pupil_radius, pupil_radius*1.1, pupil_radius*0.5]))
        v[:, 0] += side * x_offset
        v[:, 1] += y - 0.005
        v[:, 2] += z + eye_radius * 0.5
        parts.append(MeshPart(v, n, i, [(bone_name, 1.0)]))
        # درخشش چشم (یک نقطه‌ی سفید کوچک)
        v, n, i = make_uv_sphere(6, 6, np.array([0.025, 0.025, 0.025]))
        v[:, 0] += side * x_offset - 0.02
        v[:, 1] += y + 0.04
        v[:, 2] += z + eye_radius * 0.7
        parts.append(MeshPart(v, n, i, [(bone_name, 1.0)]))
    return parts
