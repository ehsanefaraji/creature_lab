# procedural_anim.gd
# ---------------------------------------------------------------------------
# تولید رویه‌ای انیمیشن‌های ساده‌ی Godot برای حالت Placeholder.
#
# این فایل AnimationLibrary واقعی با ۱۴ Animation (مطابق AnimNames.ALL)
# می‌سازد، تا AnimationTree و StateMachine حتی在没有 GLB حقیقی هم کار کنند
# و مسیر کد یکسان بماند.
#
# هر Animation فقط چند ترَک ساده برای AnimatedModel:position/rotation/scale
# تولید می‌کند تا Placeholder به‌صورت زنده به‌نظر برسد.
# وقتی هنرمند GLB با انیمیشن‌های دستی تحویل داد، این AnimationLibrary نادیده
# گرفته می‌شود و انیمیشن‌های GLB به AnimationPlayer متصل می‌شوند.
# ---------------------------------------------------------------------------
class_name ProceduralAnim
extends RefCounted

# ساخت AnimationLibrary کامل با ۱۴ انیمیشن رویه‌ای
static func build_library() -> AnimationLibrary:
    var lib := AnimationLibrary.new()
    lib.add_animation(AnimNames.IDLE, _idle())
    lib.add_animation(AnimNames.WALK, _walk())
    lib.add_animation(AnimNames.RUN, _run())
    lib.add_animation(AnimNames.JUMP, _jump())
    lib.add_animation(AnimNames.LAND, _land())
    lib.add_animation(AnimNames.HAPPY, _happy())
    lib.add_animation(AnimNames.SAD, _sad())
    lib.add_animation(AnimNames.HUNGRY, _hungry())
    lib.add_animation(AnimNames.EAT, _eat())
    lib.add_animation(AnimNames.PLAY, _play_anim())
    lib.add_animation(AnimNames.SLEEP, _sleep())
    lib.add_animation(AnimNames.DISCOVER, _discover())
    lib.add_animation(AnimNames.EVOLVE, _evolve())
    lib.add_animation(AnimNames.REACTION, _reaction())
    return lib

# --- توابع کمکی برای ساخت Animation ---
# این توابع فقط روی AnimatedModel:position, rotation, scale tracks کار می‌کنند
# که همیشه روی Placeholder وجود دارند.

static func _new_loop(length: float) -> Animation:
    var a := Animation.new()
    a.length = length
    a.loop_mode = Animation.LOOP_LINEAR
    return a

static func _add_pos_track(a: Animation, keys: Array) -> void:
    # keys: Array of [time, Vector3]
    var idx := a.add_track(Animation.TYPE_POSITION_3D)
    a.track_set_path(idx, "AnimatedModel:position")
    for k in keys:
        a.position_track_insert_key(idx, k[0], k[1])

static func _add_rot_track(a: Animation, keys: Array, euler: bool = true) -> void:
    var idx := a.add_track(Animation.TYPE_ROTATION_3D)
    a.track_set_path(idx, "AnimatedModel:rotation")
    for k in keys:
        # ذخیره به‌صورت Quaternion
        var v: Vector3 = k[1]
        var q := Quaternion.from_euler(v)
        a.rotation_track_insert_key(idx, k[0], q)

static func _add_scale_track(a: Animation, keys: Array) -> void:
    var idx := a.add_track(Animation.TYPE_SCALE_3D)
    a.track_set_path(idx, "AnimatedModel:scale")
    for k in keys:
        a.scale_track_insert_key(idx, k[0], k[1])

# --- انیمیشن‌های فردی ---

static func _idle() -> Animation:
    # تنفس ملایم: نوسان y و چرخش کوچک z
    var a := _new_loop(2.4)
    _add_pos_track(a, [
        [0.0, Vector3(0, 0.0, 0)],
        [1.2, Vector3(0, 0.045, 0)],
        [2.4, Vector3(0, 0.0, 0)]
    ])
    _add_rot_track(a, [
        [0.0, Vector3(0, 0, 0.0)],
        [1.2, Vector3(0, 0, 0.04)],
        [2.4, Vector3(0, 0, 0.0)]
    ])
    _add_scale_track(a, [
        [0.0, Vector3(1, 1, 1)],
        [1.2, Vector3(1.01, 1.012, 1.01)],
        [2.4, Vector3(1, 1, 1)]
    ])
    return a

static func _walk() -> Animation:
    var a := _new_loop(1.0)
    # نوسان y با قدم‌ها + چرخش y
    var pos_keys: Array = []
    var rot_keys: Array = []
    var steps := 8
    for i in range(steps + 1):
        var t := float(i) / float(steps)
        pos_keys.append([t, Vector3(0, absf(sin(t * TAU * 2.0)) * 0.06, 0)])
        rot_keys.append([t, Vector3(0, sin(t * TAU) * 0.12, 0)])
    _add_pos_track(a, pos_keys)
    _add_rot_track(a, rot_keys)
    return a

static func _run() -> Animation:
    var a := _new_loop(0.55)
    # مشابه walk ولی سریع‌تر و با نوسان بیشتر
    var pos_keys: Array = []
    var rot_keys: Array = []
    var steps := 8
    for i in range(steps + 1):
        var t := float(i) / float(steps)
        pos_keys.append([t, Vector3(0, absf(sin(t * TAU * 2.0)) * 0.12, 0)])
        rot_keys.append([t, Vector3(0, sin(t * TAU) * 0.22, 0)])
    _add_pos_track(a, pos_keys)
    _add_rot_track(a, rot_keys)
    _add_scale_track(a, [
        [0.0, Vector3(1.04, 0.96, 1.04)],
        [0.275, Vector3(0.97, 1.06, 0.97)],
        [0.55, Vector3(1.04, 0.96, 1.04)]
    ])
    return a

static func _jump() -> Animation:
    var a := _new_loop(0.7)
    a.loop_mode = Animation.LOOP_NONE  # یک‌بار
    _add_pos_track(a, [
        [0.0, Vector3(0, 0, 0)],
        [0.18, Vector3(0, 0.25, 0)],
        [0.35, Vector3(0, 0.55, 0)],
        [0.55, Vector3(0, 0.3, 0)],
        [0.7, Vector3(0, 0.0, 0)]
    ])
    _add_scale_track(a, [
        [0.0, Vector3(1, 1, 1)],
        [0.18, Vector3(0.92, 1.12, 0.92)],
        [0.5, Vector3(1.05, 0.92, 1.05)],
        [0.7, Vector3(1, 1, 1)]
    ])
    return a

static func _land() -> Animation:
    var a := _new_loop(0.4)
    a.loop_mode = Animation.LOOP_NONE
    _add_scale_track(a, [
        [0.0, Vector3(1.18, 0.78, 1.18)],
        [0.15, Vector3(0.95, 1.08, 0.95)],
        [0.4, Vector3(1, 1, 1)]
    ])
    _add_pos_track(a, [
        [0.0, Vector3(0, 0.04, 0)],
        [0.4, Vector3(0, 0, 0)]
    ])
    return a

static func _happy() -> Animation:
    var a := _new_loop(1.2)
    # چند پرش کوچک + چرخش شاد
    var pos_keys: Array = []
    var rot_keys: Array = []
    for i in range(5):
        var t := float(i) * 0.3
        pos_keys.append([t, Vector3(0, 0.0 if i % 2 == 0 else 0.35, 0)])
        rot_keys.append([t, Vector3(0, sin(t * TAU * 0.5) * 0.3, 0)])
    pos_keys.append([1.2, Vector3(0, 0, 0)])
    rot_keys.append([1.2, Vector3(0, 0, 0)])
    _add_pos_track(a, pos_keys)
    _add_rot_track(a, rot_keys)
    return a

static func _sad() -> Animation:
    var a := _new_loop(2.6)
    # سر پایین، نوسان آرام، خم کمی به‌یک‌سو
    _add_pos_track(a, [
        [0.0, Vector3(0, 0.02, 0)],
        [1.3, Vector3(0, -0.02, 0)],
        [2.6, Vector3(0, 0.02, 0)]
    ])
    _add_rot_track(a, [
        [0.0, Vector3(0.18, 0, 0.0)],  # خم به‌جلو (x)
        [2.6, Vector3(0.18, 0, 0.0)]
    ])
    _add_scale_track(a, [
        [0.0, Vector3(1, 0.94, 1)],
        [2.6, Vector3(1, 0.94, 1)]
    ])
    return a

static func _hungry() -> Animation:
    var a := _new_loop(1.4)
    # نوسان پیش و عقب با سر، نوک بدن
    _add_pos_track(a, [
        [0.0, Vector3(0, 0, 0)],
        [0.35, Vector3(0, 0, 0.06)],
        [0.7, Vector3(0, 0, -0.04)],
        [1.05, Vector3(0, 0, 0.06)],
        [1.4, Vector3(0, 0, 0)]
    ])
    _add_rot_track(a, [
        [0.0, Vector3(0.15, 0, 0)],
        [1.4, Vector3(0.15, 0, 0)]
    ])
    return a

static func _eat() -> Animation:
    var a := _new_loop(1.2)
    # حرکت گاز گرفتن: بدن جلو و عقب
    var pos_keys: Array = []
    var steps := 4
    for i in range(steps * 2 + 1):
        var t := float(i) / float(steps * 2)
        var forward := 0.06 if i % 2 == 0 else -0.04
        pos_keys.append([t, Vector3(0, 0, forward)])
    _add_pos_track(a, pos_keys)
    _add_scale_track(a, [
        [0.0, Vector3(1, 1, 1)],
        [0.3, Vector3(1, 1.06, 1)],
        [0.6, Vector3(1, 1, 1)],
        [0.9, Vector3(1, 1.06, 1)],
        [1.2, Vector3(1, 1, 1)]
    ])
    return a

static func _play_anim() -> Animation:
    var a := _new_loop(1.6)
    # چرخش دور خود + پرش‌های کوچک
    var pos_keys: Array = []
    var rot_keys: Array = []
    var steps := 16
    for i in range(steps + 1):
        var t := float(i) / float(steps) * 1.6
        pos_keys.append([t, Vector3(0, absf(sin(float(i) / float(steps) * PI * 2.0)) * 0.18, 0)])
        rot_keys.append([t, Vector3(0, float(i) / float(steps) * TAU, 0)])
    _add_pos_track(a, pos_keys)
    _add_rot_track(a, rot_keys)
    return a

static func _sleep() -> Animation:
    var a := _new_loop(3.0)
    # خوابیدن: چرخش به‌پشت + نوسان آرام تنفس
    _add_rot_track(a, [
        [0.0, Vector3(1.4, 0, 0)],  # خوابیدن به‌پشت
        [3.0, Vector3(1.4, 0, 0)]
    ])
    _add_pos_track(a, [
        [0.0, Vector3(0, -0.2, 0)],
        [1.5, Vector3(0, -0.18, 0)],
        [3.0, Vector3(0, -0.2, 0)]
    ])
    _add_scale_track(a, [
        [0.0, Vector3(1.1, 0.9, 1.1)],
        [1.5, Vector3(1.12, 0.92, 1.12)],
        [3.0, Vector3(1.1, 0.9, 1.1)]
    ])
    return a

static func _discover() -> Animation:
    var a := _new_loop(1.0)
    a.loop_mode = Animation.LOOP_NONE
    # واکنش شگفتی: سر بالا + بزرگ‌شدن موقت
    _add_rot_track(a, [
        [0.0, Vector3(-0.25, 0, 0)],
        [0.5, Vector3(-0.35, 0, 0)],
        [1.0, Vector3(-0.25, 0, 0)]
    ])
    _add_scale_track(a, [
        [0.0, Vector3(1, 1, 1)],
        [0.3, Vector3(1.12, 1.12, 1.12)],
        [1.0, Vector3(1, 1, 1)]
    ])
    return a

static func _evolve() -> Animation:
    var a := _new_loop(2.0)
    a.loop_mode = Animation.LOOP_NONE
    # چرخش سریع + بزرگ‌نمایی تدریجی + بازگشت
    var rot_keys: Array = []
    var scale_keys: Array = []
    var steps := 20
    for i in range(steps + 1):
        var t := float(i) / float(steps) * 2.0
        rot_keys.append([t, Vector3(0, float(i) / float(steps) * TAU * 2.0, 0)])
        var s := 1.0 + sin(float(i) / float(steps) * PI) * 0.25
        scale_keys.append([t, Vector3(s, s, s)])
    _add_rot_track(a, rot_keys)
    _add_scale_track(a, scale_keys)
    return a

static func _reaction() -> Animation:
    var a := _new_loop(0.6)
    a.loop_mode = Animation.LOOP_NONE
    # لرزش سریع به‌چپ و راست
    _add_pos_track(a, [
        [0.0, Vector3(0, 0, 0)],
        [0.1, Vector3(0.08, 0, 0)],
        [0.2, Vector3(-0.08, 0, 0)],
        [0.3, Vector3(0.06, 0, 0)],
        [0.4, Vector3(-0.04, 0, 0)],
        [0.6, Vector3(0, 0, 0)]
    ])
    _add_scale_track(a, [
        [0.0, Vector3(1.1, 0.9, 1.1)],
        [0.6, Vector3(1, 1, 1)]
    ])
    return a
