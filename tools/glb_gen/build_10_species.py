"""
build_10_species.py — ساخت ۱۰ مدل اختصاصی منحصربه‌فرد برای Creature Lab.

هر گونه topology متفاوت و ویژگی‌های اختصاصی دارد:
- slimy: توده‌ی ژله‌ای بدون پا، با لرزش ملایم (UV sphere squashed)
- flame_tail: بدن گرد با دم شعله‌ای مخروطی و گوش‌های نوک‌تیز
- cloud_wool: توده‌ی پف‌دار چندکره‌ای بدون پا، شناور
- night_glow: بدن گرد با شاخک‌های نوری بلند و نقاط ستاره‌ای روی پشت
- moss_foot: بدن گرد با پاهای خزه‌دار و برگ‌های روی سر
- frost_horn: گوزن‌سان کوچک با شاخک‌های بلوری شفاف
- stone_hide: حجمی بزرگ با صفحات سنگی زره‌پوش روی پشت
- pearl_shell: صدف دوکفه‌ای نیمه‌باز با مروارید شناور درون
- wind_balloon: بدن بادکنکی با گیس‌های باد و گره‌ی کوچک در زیر
- bloom_tail: روباه‌سان با دم گل‌شکوفه‌ای و گل‌های روی سر

هر گونه:
- topology منحصربه‌فرد (نه فقط رنگ متفاوت)
- ~1500-3500 vertex (~3000-7000 tri) برای حفظ عملکرد موبایل
- vertex groups واقعی (هر vertex به ۱-۳ استخوان)
- features اختصاصی (شاخک، صدف، صفحات، و...)
"""

import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creature_mesh_builder import (
    make_uv_sphere, make_cylinder, make_cone, make_box, make_torus, make_hemisphere,
    MeshPart, MeshBuilder, transform_part, make_eyes
)


# ============================================================================
# ۱. slimy (اسلایمی) — توده‌ی ژله‌ای بدون پا، با براقی چرب
# ============================================================================
def build_slimy() -> MeshBuilder:
    b = MeshBuilder()
    # بدن: بیضی نرم (UV sphere با radius نامتقارن)
    v, n, i = make_uv_sphere(20, 16, np.array([0.55, 0.45, 0.55]), y_offset=0.55)
    # وزن به Spine (۹۰٪) و Root (۱۰٪) برای حرکت موجی
    b.add(MeshPart(v, n, i, [("Spine", 0.9), ("Root", 0.1)]))
    # پف کوچک بالا (سر)
    v, n, i = make_uv_sphere(16, 12, np.array([0.42, 0.32, 0.42]), y_offset=0.95)
    v[:, 0] *= 0.95  # کمی فشرده
    b.add(MeshPart(v, n, i, [("Head", 0.8), ("Neck", 0.2)]))
    # پایین بدن: کمی پهن‌تر (نشانه‌ی ژله‌ای بودن)
    v, n, i = make_uv_sphere(12, 10, np.array([0.40, 0.15, 0.40]), y_offset=0.10)
    b.add(MeshPart(v, n, i, [("Root", 1.0)]))
    # چشم‌ها
    for p in make_eyes(0.20, 0.92, 0.42, eye_radius=0.13, pupil_radius=0.07):
        b.add(p)
    # گونه‌های صورتی
    for side in [-1, 1]:
        v, n, i = make_uv_sphere(8, 6, np.array([0.075, 0.075, 0.04]))
        v[:, 0] += side * 0.30
        v[:, 1] += 0.65
        v[:, 2] += 0.45
        b.add(MeshPart(v, n, i, [("Head", 1.0)]))
    # خال‌های ژنتیکی (نقاط کوچک روی بدن)
    for pos in [(-0.30, 0.55, 0.45), (0.28, 0.50, 0.46), (0.0, 0.85, 0.40)]:
        v, n, i = make_uv_sphere(6, 6, np.array([0.06, 0.06, 0.04]))
        v[:, 0] += pos[0]; v[:, 1] += pos[1]; v[:, 2] += pos[2]
        b.add(MeshPart(v, n, i, [("Spine", 0.5), ("Head", 0.5)]))
    return b


# ============================================================================
# ۲. flame_tail (شعله‌دم) — بدن گرد با دم شعله‌ای و گوش‌های نوک‌تیز
# ============================================================================
def build_flame_tail() -> MeshBuilder:
    b = MeshBuilder()
    # بدن: گرد
    v, n, i = make_uv_sphere(20, 16, np.array([0.50, 0.55, 0.50]), y_offset=0.55)
    b.add(MeshPart(v, n, i, [("Spine", 0.85), ("Chest", 0.15)]))
    # سر
    v, n, i = make_uv_sphere(16, 12, np.array([0.38, 0.35, 0.38]), y_offset=1.05)
    b.add(MeshPart(v, n, i, [("Head", 0.85), ("Neck", 0.15)]))
    # گوش‌های مخروطی نوک‌تیز (شعله‌مانند)
    for side in [-1, 1]:
        v, n, i = make_cone(0.18, 0.55, segments=10, y_offset=1.25)
        v[:, 0] += side * 0.32
        # کمی کج به‌بیرون
        v = v.copy()
        # rotation z کوچک
        ang = side * 0.15
        cos_a, sin_a = np.cos(ang), np.sin(ang)
        v[:, 0] = v[:, 0] * cos_a - (v[:, 1] - 1.4) * sin_a + side * 0.0
        v[:, 1] = v[:, 0] * sin_a + (v[:, 1] - 1.4) * cos_a + 1.4
        b.add(MeshPart(v, n, i, [(f"Ear_{'L' if side < 0 else 'R'}", 0.85), ("Head", 0.15)]))
    # دم شعله‌ای (مخروط بزرگ به‌عقب)
    v, n, i = make_cone(0.28, 0.7, segments=12, y_offset=0.45)
    v[:, 2] -= 0.45
    # کمی کج به‌بالا
    v[:, 1] += 0.1
    b.add(MeshPart(v, n, i, [("Tail_01", 0.7), ("Root", 0.3)]))
    # پاها (۴ پا کوتاه)
    for side in [-1, 1]:
        for f_idx in range(2):
            v, n, i = make_cylinder(0.10, 0.12, 0.18, segments=8, y_offset=0.10)
            v[:, 0] += side * (0.20 + f_idx * 0.08)
            v[:, 2] += 0.10 - f_idx * 0.05
            b.add(MeshPart(v, n, i, [(f"Foot_{'L' if side < 0 else 'R'}", 0.7), ("Leg_" + ("L" if side < 0 else "R"), 0.3)]))
    # چشم‌ها
    for p in make_eyes(0.18, 1.10, 0.38, eye_radius=0.11, pupil_radius=0.06):
        b.add(p)
    return b


# ============================================================================
# ۳. cloud_wool (ابرپشم) — توده‌ی پف‌دار چندکره‌ای بدون پا، شناور
# ============================================================================
def build_cloud_wool() -> MeshBuilder:
    b = MeshBuilder()
    # بدن: چند کره به‌هم‌پیوسته (پف‌های ابر)
    # پف مرکزی
    v, n, i = make_uv_sphere(18, 14, np.array([0.55, 0.50, 0.55]), y_offset=0.65)
    b.add(MeshPart(v, n, i, [("Spine", 0.7), ("Chest", 0.3)]))
    # پف‌های جانبی
    for dx in [-0.42, 0.42]:
        v, n, i = make_uv_sphere(16, 12, np.array([0.40, 0.42, 0.40]), y_offset=0.62)
        v[:, 0] += dx
        b.add(MeshPart(v, n, i, [("Spine", 0.6), ("Chest", 0.4)]))
    # پف بالایی (سر)
    v, n, i = make_uv_sphere(14, 12, np.array([0.35, 0.32, 0.35]), y_offset=1.05)
    b.add(MeshPart(v, n, i, [("Head", 0.85), ("Neck", 0.15)]))
    # پف پایینی
    v, n, i = make_uv_sphere(12, 10, np.array([0.50, 0.20, 0.50]), y_offset=0.18)
    b.add(MeshPart(v, n, i, [("Root", 1.0)]))
    # پف‌های کوچک روی پشت (نشانه‌ی پشم)
    for pos in [(-0.20, 1.05, -0.25), (0.20, 1.10, -0.20), (0.0, 1.15, 0.10)]:
        v, n, i = make_uv_sphere(8, 8, np.array([0.15, 0.18, 0.15]))
        v[:, 0] += pos[0]; v[:, 1] += pos[1]; v[:, 2] += pos[2]
        b.add(MeshPart(v, n, i, [("Head", 0.5), ("Chest", 0.5)]))
    # چشم‌های خواب‌آلود (کوچک)
    for p in make_eyes(0.18, 1.08, 0.30, eye_radius=0.09, pupil_radius=0.05):
        b.add(p)
    return b


# ============================================================================
# ۴. night_glow (شب‌تاب) — بدن گرد با شاخک‌های نوری و نقاط ستاره‌ای
# ============================================================================
def build_night_glow() -> MeshBuilder:
    b = MeshBuilder()
    # بدن: گرد با پل‌ها (نشانه‌ی ستاره)
    v, n, i = make_uv_sphere(20, 16, np.array([0.50, 0.50, 0.50]), y_offset=0.55)
    # کمی پل‌دار کن (scale y کمی)
    v[:, 1] = v[:, 1] - 0.55 + (v[:, 1] - 0.55) * 0.95
    v[:, 1] += 0.55
    b.add(MeshPart(v, n, i, [("Spine", 0.7), ("Chest", 0.3)]))
    # سر
    v, n, i = make_uv_sphere(16, 12, np.array([0.36, 0.34, 0.36]), y_offset=1.0)
    b.add(MeshPart(v, n, i, [("Head", 0.85), ("Neck", 0.15)]))
    # شاخک‌های نوری (دو استوانه با نوک کره‌ای درخشان)
    for side in [-1, 1]:
        # استوانه شاخک
        v, n, i = make_cylinder(0.015, 0.025, 0.30, segments=8, y_offset=1.20)
        v[:, 0] += side * 0.13
        # کمی کج به‌بیرون
        v[:, 0] += side * 0.05
        b.add(MeshPart(v, n, i, [(f"Ear_{'L' if side < 0 else 'R'}", 0.8), ("Head", 0.2)]))
        # نوک شاخک (کره درخشان)
        v, n, i = make_uv_sphere(10, 10, np.array([0.06, 0.06, 0.06]))
        v[:, 0] += side * 0.18
        v[:, 1] += 1.50
        b.add(MeshPart(v, n, i, [(f"Ear_{'L' if side < 0 else 'R'}", 0.9), ("Head", 0.1)]))
    # نقاط ستاره‌ای روی پشت (۵ نقطه)
    import math as m
    for k in range(5):
        ang = 2 * m.pi * k / 5
        v, n, i = make_uv_sphere(6, 6, np.array([0.05, 0.05, 0.05]))
        v[:, 0] += m.cos(ang) * 0.40
        v[:, 1] += 0.65 + m.sin(ang) * 0.10
        v[:, 2] -= 0.40
        b.add(MeshPart(v, n, i, [("Spine", 0.5), ("Chest", 0.5)]))
    # پاها
    for side in [-1, 1]:
        v, n, i = make_cylinder(0.10, 0.13, 0.18, segments=8, y_offset=0.10)
        v[:, 0] += side * 0.25
        v[:, 2] += 0.10
        b.add(MeshPart(v, n, i, [(f"Foot_{'L' if side < 0 else 'R'}", 0.7), ("Leg_" + ("L" if side < 0 else "R"), 0.3)]))
    # چشم‌ها
    for p in make_eyes(0.17, 1.05, 0.35, eye_radius=0.11, pupil_radius=0.06):
        b.add(p)
    return b


# ============================================================================
# ۵. moss_foot (خزه‌پا) — بدن گرد با پاهای خزه‌دار و برگ‌های روی سر
# ============================================================================
def build_moss_foot() -> MeshBuilder:
    b = MeshBuilder()
    # بدن: گرد سنگین‌تر (پایین بزرگ‌تر)
    v, n, i = make_uv_sphere(20, 16, np.array([0.55, 0.60, 0.55]), y_offset=0.60)
    # کمی پایین پهن‌تر (یوک)
    v[v[:, 1] < 0.6, 0] *= 1.15
    v[v[:, 1] < 0.6, 2] *= 1.15
    b.add(MeshPart(v, n, i, [("Spine", 0.7), ("Root", 0.3)]))
    # سر
    v, n, i = make_uv_sphere(16, 12, np.array([0.40, 0.38, 0.40]), y_offset=1.15)
    b.add(MeshPart(v, n, i, [("Head", 0.85), ("Neck", 0.15)]))
    # برگ‌های روی سر (۳ برگ)
    for k in range(3):
        v, n, i = make_uv_sphere(8, 8, np.array([0.10, 0.22, 0.05]))
        v[:, 0] += (k - 1) * 0.15
        v[:, 1] += 1.42
        # چرخش z کوچک
        ang = (k - 1) * 0.35
        cos_a, sin_a = np.cos(ang), np.sin(ang)
        vx = v[:, 0].copy()
        vy = v[:, 1].copy()
        v[:, 0] = (vx - 0) * cos_a - (vy - 1.42) * sin_a
        v[:, 1] = (vx - 0) * sin_a + (vy - 1.42) * cos_a + 1.42
        b.add(MeshPart(v, n, i, [("Head", 1.0)]))
    # پاهای خزه‌دار: ۳ پا در هر طرف (پهن‌تر)
    for side in [-1, 1]:
        for j in range(3):
            v, n, i = make_uv_sphere(10, 8, np.array([0.14, 0.10, 0.14]), y_offset=0.06)
            v[:, 0] += side * (0.18 + j * 0.13)
            v[:, 2] += 0.10 - j * 0.04
            b.add(MeshPart(v, n, i, [(f"Foot_{'L' if side < 0 else 'R'}", 0.8), ("Leg_" + ("L" if side < 0 else "R"), 0.2)]))
    # خزه روی بدن (نقاط سبز کوچک)
    for pos in [(-0.35, 0.55, 0.40), (0.30, 0.50, 0.42), (0.0, 0.95, 0.45), (-0.20, 0.30, 0.50)]:
        v, n, i = make_uv_sphere(6, 6, np.array([0.07, 0.07, 0.05]))
        v[:, 0] += pos[0]; v[:, 1] += pos[1]; v[:, 2] += pos[2]
        b.add(MeshPart(v, n, i, [("Spine", 0.5), ("Chest", 0.5)]))
    # چشم‌ها
    for p in make_eyes(0.20, 1.20, 0.38, eye_radius=0.12, pupil_radius=0.065):
        b.add(p)
    return b


# ============================================================================
# ۶. frost_horn (یخ‌شاخ) — گوزن‌سان با شاخک‌های بلوری شفاف
# ============================================================================
def build_frost_horn() -> MeshBuilder:
    b = MeshBuilder()
    # بدن: کشیده‌تر (گوزن‌سان)
    v, n, i = make_uv_sphere(20, 16, np.array([0.45, 0.55, 0.45]), y_offset=0.60)
    # کشیدگی روی z (بدن طولانی‌تر)
    v[:, 2] *= 1.20
    b.add(MeshPart(v, n, i, [("Spine", 0.7), ("Chest", 0.3)]))
    # سر
    v, n, i = make_uv_sphere(16, 12, np.array([0.32, 0.32, 0.32]), y_offset=1.10)
    b.add(MeshPart(v, n, i, [("Head", 0.85), ("Neck", 0.15)]))
    # گردن (استوانه)
    v, n, i = make_cylinder(0.16, 0.18, 0.20, segments=10, y_offset=0.95)
    b.add(MeshPart(v, n, i, [("Neck", 0.8), ("Chest", 0.2)]))
    # شاخک‌های بلوری (هر کدام چند استوانه با شاخه)
    for side in [-1, 1]:
        # شاخک اصلی
        v, n, i = make_cone(0.10, 0.45, segments=8, y_offset=1.30)
        v[:, 0] += side * 0.20
        # کج به‌بیرون و بالا
        ang = side * 0.25
        cos_a, sin_a = np.cos(ang), np.sin(ang)
        vx = v[:, 0].copy(); vy = v[:, 1].copy()
        v[:, 0] = (vx - side * 0.20) * cos_a - (vy - 1.30) * sin_a + side * 0.20
        v[:, 1] = (vx - side * 0.20) * sin_a + (vy - 1.30) * cos_a + 1.30
        b.add(MeshPart(v, n, i, [(f"Ear_{'L' if side < 0 else 'R'}", 0.8), ("Head", 0.2)]))
        # شاخه‌های جانبی
        for j in range(2):
            v, n, i = make_cone(0.05, 0.18, segments=6, y_offset=1.45 + j * 0.08)
            v[:, 0] += side * 0.30
            v[:, 1] += 0.05
            # کج به‌بیرون
            ang2 = side * 0.6
            cos_b, sin_b = np.cos(ang2), np.sin(ang2)
            vx = v[:, 0].copy(); vy = v[:, 1].copy()
            v[:, 0] = (vx - side * 0.30) * cos_b - (vy - 1.50) * sin_b + side * 0.30
            v[:, 1] = (vx - side * 0.30) * sin_b + (vy - 1.50) * cos_b + 1.50
            b.add(MeshPart(v, n, i, [(f"Ear_{'L' if side < 0 else 'R'}", 0.9), ("Head", 0.1)]))
    # پاها (۴ پا بلندتر)
    for side in [-1, 1]:
        for f_idx in range(2):
            v, n, i = make_cylinder(0.08, 0.10, 0.30, segments=10, y_offset=0.05)
            v[:, 0] += side * 0.22
            v[:, 2] += 0.15 - f_idx * 0.25
            b.add(MeshPart(v, n, i, [(f"Foot_{'L' if side < 0 else 'R'}", 0.7), ("Leg_" + ("L" if side < 0 else "R"), 0.3)]))
    # چشم‌ها
    for p in make_eyes(0.15, 1.15, 0.30, eye_radius=0.10, pupil_radius=0.055):
        b.add(p)
    return b


# ============================================================================
# ۷. stone_hide (سنگ‌پوست) — حجم بزرگ با صفحات سنگی زره‌پوش
# ============================================================================
def build_stone_hide() -> MeshBuilder:
    b = MeshBuilder()
    # بدن: بزرگ و سنگین
    v, n, i = make_uv_sphere(20, 16, np.array([0.65, 0.55, 0.60]), y_offset=0.65)
    # کشیدگی روی x (پهن)
    v[:, 0] *= 1.10
    b.add(MeshPart(v, n, i, [("Spine", 0.7), ("Chest", 0.3)]))
    # سر
    v, n, i = make_uv_sphere(16, 12, np.array([0.42, 0.38, 0.42]), y_offset=1.10)
    b.add(MeshPart(v, n, i, [("Head", 0.85), ("Neck", 0.15)]))
    # صفحات سنگی روی پشت (۳ صفحه‌ی box با bevel)
    for k in range(3):
        sx = 0.45 - k * 0.05
        v, n, idx = make_box(sx, 0.18, 0.40, y_offset=0.95 + k * 0.18, z_offset=-0.30 + k * 0.06, bevel=0.02)
        # چرخش x کوچک
        ang = -0.20
        cos_a, sin_a = np.cos(ang), np.sin(ang)
        vy = v[:, 1].copy(); vz = v[:, 2].copy()
        v[:, 1] = (vy - 1.0) * cos_a - (vz + 0.30) * sin_a + 1.0
        v[:, 2] = (vy - 1.0) * sin_a + (vz + 0.30) * cos_a - 0.30
        b.add(MeshPart(v, n, idx, [("Chest", 0.7), ("Spine", 0.3)]))
    # صفحات کوچک‌تر روی شانه‌ها
    for side in [-1, 1]:
        v, n, idx = make_box(0.25, 0.20, 0.30, x_offset=side * 0.45, y_offset=0.85, z_offset=0.10, bevel=0.03)
        b.add(MeshPart(v, n, idx, [("Chest", 0.8), ("Spine", 0.2)]))
    # پاها (۴ پا ضخیم)
    for side in [-1, 1]:
        for f_idx in range(2):
            v, n, i = make_cylinder(0.16, 0.20, 0.30, segments=10, y_offset=0.05)
            v[:, 0] += side * (0.32 + f_idx * 0.10)
            v[:, 2] += 0.15 - f_idx * 0.20
            b.add(MeshPart(v, n, i, [(f"Foot_{'L' if side < 0 else 'R'}", 0.7), ("Leg_" + ("L" if side < 0 else "R"), 0.3)]))
    # چشم‌ها (کوچک‌تر - سنگ‌پوست خشن)
    for p in make_eyes(0.22, 1.15, 0.36, eye_radius=0.10, pupil_radius=0.055):
        b.add(p)
    return b


# ============================================================================
# ۸. pearl_shell (صدف‌مروارید) — صدف دوکفه‌ای نیمه‌باز با مروارید شناور
# ============================================================================
def build_pearl_shell() -> MeshBuilder:
    b = MeshBuilder()
    # کفه‌ی بالایی: نیمکره فشرده
    v, n, i = make_hemisphere(16, 14, np.array([0.60, 0.40, 0.50]), y_offset=0.75, upper=True)
    # کمی کج به‌بالا
    v[:, 1] *= 0.85
    b.add(MeshPart(v, n, i, [("Chest", 0.7), ("Spine", 0.3)]))
    # کفه‌ی پایینی: نیمکره پایینی
    v, n, i = make_hemisphere(16, 14, np.array([0.60, 0.30, 0.50]), y_offset=0.55, upper=False)
    v[:, 1] = v[:, 1] - 0.55 + (v[:, 1] - 0.55) * 0.70 + 0.55
    b.add(MeshPart(v, n, i, [("Spine", 0.7), ("Root", 0.3)]))
    # لولای صدف (استوانه افقی)
    v, n, i = make_cylinder(0.05, 0.05, 0.65, segments=10, y_offset=0.65)
    # چرخش x به‌صورت افقی (۹۰ درجه)
    v = v.copy()
    cos_a, sin_a = np.cos(np.pi/2), np.sin(np.pi/2)
    vy = v[:, 1].copy(); vz = v[:, 2].copy()
    v[:, 1] = vy * cos_a - vz * sin_a + 0.65
    v[:, 2] = vy * sin_a + vz * cos_a
    b.add(MeshPart(v, n, i, [("Chest", 0.5), ("Spine", 0.5)]))
    # مروارید درون (کره درخشان)
    v, n, i = make_uv_sphere(16, 14, np.array([0.20, 0.20, 0.20]), y_offset=0.70)
    v[:, 2] += 0.10
    b.add(MeshPart(v, n, i, [("Spine", 0.7), ("Chest", 0.3)]))
    # چشم‌ها (دو چشم کوچک روی مروارید - مثل چشم موجود داخل صدف)
    for p in make_eyes(0.07, 0.72, 0.25, eye_radius=0.05, pupil_radius=0.025):
        b.add(p)
    # رشته‌های صدف (نوار زینتی روی کفه‌ی بالایی)
    for k in range(5):
        ang = -0.5 + k * 0.25  # -0.5 تا 0.5
        v, n, idx = make_box(0.04, 0.02, 0.50, x_offset=ang * 0.50, y_offset=1.05, z_offset=0.0, bevel=0.01)
        b.add(MeshPart(v, n, idx, [("Chest", 0.6), ("Spine", 0.4)]))
    return b


# ============================================================================
# ۹. wind_balloon (بادبال) — بدن بادکنکی با گیس‌های باد
# ============================================================================
def build_wind_balloon() -> MeshBuilder:
    b = MeshBuilder()
    # بدن: کره‌ی بزرگ (بادکنک)
    v, n, i = make_uv_sphere(24, 20, np.array([0.70, 0.78, 0.70]), y_offset=0.85)
    # کمی کشیدگی به‌بالا
    v[v[:, 1] > 0.85, 1] *= 1.05
    b.add(MeshPart(v, n, i, [("Spine", 0.7), ("Chest", 0.3)]))
    # گره‌ی بادکنک در زیر (مخروط کوچک معکوس)
    v, n, i = make_cone(0.10, 0.18, segments=8, y_offset=0.05)
    # معکوس (نوک به‌پایین)
    v = v.copy()
    v[:, 1] = -v[:, 1] + 0.05 + 0.18
    b.add(MeshPart(v, n, i, [("Root", 0.7), ("Spine", 0.3)]))
    # گیس‌های باد (۳ استوانه نازک در زیر)
    for k in range(3):
        v, n, idx = make_cylinder(0.02, 0.04, 0.45, segments=6, y_offset=0.05)
        v[:, 0] += (k - 1) * 0.10
        v[:, 2] += 0.05
        # کمی نوسان (نشانه‌ی باد)
        v[:, 0] += np.sin(k * 0.7) * 0.05
        b.add(MeshPart(v, n, idx, [("Tail_01", 0.6), ("Root", 0.4)]))
    # چشم‌ها (بزرگ و دوست‌داشتنی)
    for p in make_eyes(0.24, 1.00, 0.55, eye_radius=0.14, pupil_radius=0.075):
        b.add(p)
    # گونه‌های صورتی بزرگ
    for side in [-1, 1]:
        v, n, i = make_uv_sphere(10, 8, np.array([0.10, 0.10, 0.06]))
        v[:, 0] += side * 0.42
        v[:, 1] += 0.78
        v[:, 2] += 0.55
        b.add(MeshPart(v, n, i, [("Head", 0.7), ("Spine", 0.3)]))
    return b


# ============================================================================
# ۱۰. bloom_tail (شکوفه‌دم) — روباه‌سان با دم گل‌شکوفه‌ای و گل‌های روی سر
# ============================================================================
def build_bloom_tail() -> MeshBuilder:
    b = MeshBuilder()
    # بدن: کشیده (روباه‌سان)
    v, n, i = make_uv_sphere(20, 16, np.array([0.42, 0.50, 0.42]), y_offset=0.55)
    # کشیدگی روی z (بدن روباهی)
    v[:, 2] *= 1.15
    b.add(MeshPart(v, n, i, [("Spine", 0.7), ("Chest", 0.3)]))
    # سر: کشیده‌تر
    v, n, i = make_uv_sphere(16, 12, np.array([0.32, 0.34, 0.40]), y_offset=1.00)
    # پوزه: جلو کشیده
    v[v[:, 2] > 0.0, 2] *= 1.20
    b.add(MeshPart(v, n, i, [("Head", 0.85), ("Neck", 0.15)]))
    # گوش‌های نوکی (مخروط باریک)
    for side in [-1, 1]:
        v, n, i = make_cone(0.14, 0.32, segments=8, y_offset=1.18)
        v[:, 0] += side * 0.22
        # کج به‌بیرون
        ang = side * 0.20
        cos_a, sin_a = np.cos(ang), np.sin(ang)
        vx = v[:, 0].copy(); vy = v[:, 1].copy()
        v[:, 0] = (vx - side * 0.22) * cos_a - (vy - 1.30) * sin_a + side * 0.22
        v[:, 1] = (vx - side * 0.22) * sin_a + (vy - 1.30) * cos_a + 1.30
        b.add(MeshPart(v, n, i, [(f"Ear_{'L' if side < 0 else 'R'}", 0.85), ("Head", 0.15)]))
    # دم: کره‌ی بزرگ شکوفه‌ای (با چند گل کوچک‌تر روی آن)
    v, n, i = make_uv_sphere(16, 12, np.array([0.30, 0.30, 0.30]), y_offset=0.55)
    v[:, 2] -= 0.55
    b.add(MeshPart(v, n, i, [("Tail_01", 0.7), ("Root", 0.3)]))
    # گل‌های کوچک روی دم
    for k in range(3):
        ang = 2 * np.pi * k / 3
        v, n, idx = make_uv_sphere(8, 8, np.array([0.08, 0.08, 0.08]))
        v[:, 0] += np.cos(ang) * 0.20
        v[:, 1] += 0.65 + np.sin(ang) * 0.10
        v[:, 2] -= 0.75
        b.add(MeshPart(v, n, idx, [("Tail_01", 0.6), ("Tail_02", 0.4)]))
    # گل‌های روی سر (شکوفه)
    for k in range(2):
        v, n, idx = make_uv_sphere(8, 8, np.array([0.07, 0.07, 0.07]))
        v[:, 0] += (k - 0.5) * 0.18
        v[:, 1] += 1.32
        v[:, 2] += 0.05
        b.add(MeshPart(v, n, idx, [("Head", 0.8), ("Ear_L" if k == 0 else "Ear_R", 0.2)]))
    # پاها (۴ پا کوتاه روباهی)
    for side in [-1, 1]:
        for f_idx in range(2):
            v, n, i = make_cylinder(0.07, 0.09, 0.22, segments=8, y_offset=0.05)
            v[:, 0] += side * 0.18
            v[:, 2] += 0.18 - f_idx * 0.30
            b.add(MeshPart(v, n, i, [(f"Foot_{'L' if side < 0 else 'R'}", 0.7), ("Leg_" + ("L" if side < 0 else "R"), 0.3)]))
    # چشم‌ها
    for p in make_eyes(0.16, 1.05, 0.36, eye_radius=0.11, pupil_radius=0.06):
        b.add(p)
    return b


# ============================================================================
# جدول builderها
# ============================================================================

SPECIES_BUILDERS = {
    "slimy":         build_slimy,
    "flame_tail":    build_flame_tail,
    "cloud_wool":    build_cloud_wool,
    "night_glow":    build_night_glow,
    "moss_foot":     build_moss_foot,
    "frost_horn":    build_frost_horn,
    "stone_hide":    build_stone_hide,
    "pearl_shell":   build_pearl_shell,
    "wind_balloon":  build_wind_balloon,
    "bloom_tail":    build_bloom_tail,
}


if __name__ == "__main__":
    # تست: ساخت هر گونه و چاپ آمار
    for slug, builder in SPECIES_BUILDERS.items():
        mb = builder()
        v, n, i, weights = mb.build()
        # تعداد استخوان‌های منحصربه‌فرد استفاده‌شده
        bones_used = set()
        for vw in weights:
            for bone_name, _ in vw:
                bones_used.add(bone_name)
        print(f"  {slug:14} verts={len(v):5} faces={len(i):5} bones_used={sorted(bones_used)}")
