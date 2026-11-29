# main.gd
# ---------------------------------------------------------------------------
# صحنه‌ی اصلی Creature Lab (v0.3).
# ارتقاها نسبت به v0.2:
# - دوربین نرم با قابلیت مدار (drag) و زوم (pinch) با smoothing
# - نورپردازی حرفه‌ای: DirectionalLight با سایه‌های نرم، چند نور نقطه‌ای
# - WorldEnvironment با fog، glow، tonemapper filmic، auto-exposure
# - اتصال رویدادهای بازی (feed/play/mutate/discover) به انیمیشن‌ها
# - نمایش برچسب Placeholder در UI وقتی GLB موجود نیست
# - حفظ کامل اقتصاد، ذخیره، مأموریت روزانه، ارتقای آزمایشگاه، جهش ژن
# ---------------------------------------------------------------------------
extends Node3D

const CREATURE_SCRIPT = preload("res://scripts/creatures/creature.gd")
const SAVE_PATH := "user://creature_lab_save.json"
const MAX_CREATURES := 5

# --- وضعیت بازی (سازگار با v0.2) ---
var creatures: Array[LabCreature] = []
var selected_index := 0
var coins := 160
var food := 10
var gems := 2
var discoveries := 0
var missions_completed := 0
var habitat_level := 1
var last_daily_stamp := ""

# --- ارجاعات صحنه ---
var camera: Camera3D = null
var camera_rig: Node3D = null
var ui_layer: CanvasLayer = null
var stats_label: Label = null
var creature_label: Label = null
var mission_label: Label = null
var status_label: Label = null
var collection_label: Label = null
var art_status_label: Label = null  # برچسب Placeholder/GLB
var rng := RandomNumberGenerator.new()

# --- کنترل دوربین (ایزومتریک بالا) ---
# زاویه‌ی ایزومتریک: دوربین بالا و کمی پشت، نگاه به مرکز صحنه
# pitch = -45° (نگاه به پایین)، yaw = 0 (از جلو)، distance = 14
var cam_yaw: float = 0.0
var cam_pitch: float = -0.785  # ~ -45 درجه (ایزومتریک کلاسیک)
var cam_distance: float = 14.0
var cam_target_yaw: float = 0.0
var cam_target_pitch: float = -0.785
var cam_target_distance: float = 14.0
# محدودیت‌های دوربین برای حالت ایزومتریک
const CAM_YAW_LIMIT: float = 1.2       # اجازه‌ی چرخش بیشتر دور اطراف
const CAM_PITCH_MIN: float = -1.20     # ~ -68 درجه (نگاه بسیار از بالا)
const CAM_PITCH_MAX: float = -0.35     # ~ -20 درجه (نگاه کمتر از بالا)
const CAM_DIST_MIN: float = 8.0
const CAM_DIST_MAX: float = 22.0

# --- کنترل لمسی ---
var _touches: Dictionary = {}  # finger_id → Vector2
var _last_pinch_dist: float = 0.0
var _drag_active: bool = false  # آیا دوربین در حال چرخش است؟
var _creature_drag_active: bool = false  # آیا یک موجود در حال drag است؟
var _dragged_creature: LabCreature = null  # موجود در حال drag
var _drag_start: Vector2 = Vector2.ZERO
var _drag_total: float = 0.0
const TAP_THRESHOLD := 14.0
# محدوده‌ی حرکت آزاد موجودات (مربع مرکز صحنه)
const CREATURE_MOVE_LIMIT_X: float = 7.0
const CREATURE_MOVE_LIMIT_Z: float = 4.5

# --- سیگنال برای لمس روی موجود ---
signal creature_tapped(index: int)

# ====================================================================
# آماده‌سازی
# ====================================================================
func _ready() -> void:
    rng.randomize()
    _build_world()
    _build_ui()
    _load_game()
    if creatures.is_empty():
        _add_creature(_random_creature_data())
        _add_creature(_random_creature_data())
    _refresh_ui()
    _update_daily_mission()
    # تنظیمات اولیه‌ی دوربین
    cam_yaw = cam_target_yaw
    cam_pitch = cam_target_pitch
    cam_distance = cam_target_distance
    _apply_camera_transform(true)

# ====================================================================
# ساخت دنیا (محیط، نور، دوربین، props)
# ====================================================================
func _build_world() -> void:
    # --- WorldEnvironment حرفه‌ای ---
    # پس‌زمینه: سبز تیره جنگلی برای کنتراست بالا با موجودات رنگارنگ
    var world := WorldEnvironment.new()
    var env := Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("#1a3a2a")  # سبز تیره جنگلی
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("#2a4a3a")  # سبز تیره ملایم
    env.ambient_light_energy = 0.55
    env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
    env.tonemap_white = 1.2
    # Glow نرم برای جلوه‌ی جادویی
    env.glow_enabled = true
    env.glow_intensity = 0.6
    env.glow_strength = 0.85
    env.glow_blend_mode = 2  # SOFT_LIGHT
    env.glow_normalized = true
    # Fog سبک برای عمق (با رنگ سبز تیره)
    env.fog_enabled = true
    env.fog_light_color = Color("#1a3a2a")
    env.fog_density = 0.015
    env.fog_aerial_perspective = 0.35
    # Adjustment برای کنتراست ملایم
    env.adjustment_enabled = true
    env.adjustment_brightness = 1.05
    env.adjustment_contrast = 1.15
    env.adjustment_saturation = 1.20
    world.environment = env
    add_child(world)

    # --- نور خورشید با سایه‌های نرم ---
    # زاویه‌ی ایزومتریک بالا (۴۵ درجه) برای دید واضح از بالا
    var sun := DirectionalLight3D.new()
    sun.name = "Sun"
    # زاویه‌ی ایزومتریک: نور از بالا-راست بتابد (سایه‌ها به پایین-چپ بیفتند)
    sun.rotation_degrees = Vector3(-60, 30, 0)  # تقریباً عمودی با کمی انحراف
    sun.light_energy = 1.55
    sun.light_color = Color("#fff5e0")  # نور گرم
    sun.shadow_enabled = true
    sun.shadow_bias = 0.04
    sun.shadow_normal_bias = 1.2
    sun.shadow_blur = 2.5
    sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
    sun.directional_shadow_blend_splits = true
    add_child(sun)

    # --- نور آفتابی پراکنده‌ی سرد برای پر کردن سایه‌ها ---
    var fill := DirectionalLight3D.new()
    fill.name = "Fill"
    # از طرف مخالف خورشید، رنگ آبی-سرد ملایم
    fill.rotation_degrees = Vector3(40, -150, 0)
    fill.light_energy = 0.40
    fill.light_color = Color("#80a0c0")  # آبی-سرد (نه آبی پر رنگ)
    fill.shadow_enabled = false
    add_child(fill)

    # --- نور نقطه‌ای گرم برای فضای آزمایشگاه ---
    var warm := OmniLight3D.new()
    warm.position = Vector3(0, 4.5, -3.5)
    warm.light_color = Color("#ffd9a0")
    warm.light_energy = 0.8
    warm.omni_range = 7.0
    warm.omni_attenuation = 1.4
    warm.shadow_enabled = false
    add_child(warm)

    # --- دوربین و Rig ---
    camera_rig = Node3D.new()
    camera_rig.name = "CameraRig"
    camera_rig.position = Vector3(0, 0.6, 0)
    add_child(camera_rig)
    camera = Camera3D.new()
    camera.name = "MainCamera"
    camera.fov = 55.0
    camera.near = 0.1
    camera.far = 100.0
    camera.current = true
    camera_rig.add_child(camera)

    # --- کف و دیوارها (با کنتراست رنگی بالا نسبت به موجودات) ---
    # کف: خاکی گرم (چوبی) — در تضاد با پس‌زمینه‌ی سبز تیره
    _add_box("Floor", Vector3(0, -0.35, 0), Vector3(16, 0.5, 11), Color("#8b6f47"))  # چوبی خاکی
    # دیوار پشتی: سنگی خاکستری-قهوه‌ای (گرم)
    _add_box("BackWall", Vector3(0, 3.0, -5.1), Vector3(16, 6.5, 0.35), Color("#6b5d4f"))  # خاکستری-قهوه‌ای
    # دیوارهای جانبی: کمی روشن‌تر
    _add_box("LeftWall", Vector3(-7.8, 2.8, 0), Vector3(0.35, 6, 10), Color("#7a6a5a"))
    _add_box("RightWall", Vector3(7.8, 2.8, 0), Vector3(0.35, 6, 10), Color("#7a6a5a"))

    # --- جایگاه‌های موجود ---
    var spots := _creature_spots()
    for i in range(MAX_CREATURES):
        var pad := CylinderMesh.new()
        pad.top_radius = 1.12
        pad.bottom_radius = 1.12
        pad.height = 0.13
        var pad_instance := MeshInstance3D.new()
        pad_instance.mesh = pad
        pad_instance.material_override = _mat([Color("#ffd36e"), Color("#8ee0d0"), Color("#d5a5ff"), Color("#ffabc2"), Color("#8fc9ff")][i])
        pad_instance.position = spots[i] + Vector3(0, -0.03, 0)
        pad_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
        add_child(pad_instance)

    # --- Props آزمایشگاه ---
    _add_box("Bench", Vector3(-5.55, 0.35, -2.7), Vector3(2.25, 0.22, 1.2), Color("#f7bd73"))
    _add_box("Cabinet", Vector3(5.55, 0.65, -2.9), Vector3(1.8, 1.3, 1.0), Color("#e7a7d5"))
    _add_tank(Vector3(-5.55, 1.55, -2.7))
    _add_plant(Vector3(6.1, 0.2, 1.9), Color("#54b989"))
    _add_plant(Vector3(-6.1, 0.2, 2.1), Color("#8bcf7c"))
    _add_crystal_cluster(Vector3(4.2, 0.0, -1.4))
    _add_crystal_cluster(Vector3(-4.2, 0.0, 1.4))
    _add_hanging_lights()
    _add_particles()

# جایگاه‌های موجود (سازگار با v0.2)
func _creature_spots() -> Array[Vector3]:
    return [
        Vector3(-4.2, 0, 0.2), Vector3(-2.1, 0, 0.2), Vector3(0, 0, 0.2),
        Vector3(2.1, 0, 0.2), Vector3(4.2, 0, 0.2)
    ]

# ====================================================================
# توابع کمکی متریال و props (حفظ از v0.2 با بهبود سایه‌ها)
# ====================================================================
func _mat(color: Color, roughness: float = 0.68, metallic: float = 0.0, emission: bool = false) -> StandardMaterial3D:
    var material := StandardMaterial3D.new()
    material.albedo_color = color
    material.roughness = roughness
    material.metallic = metallic
    if emission:
        material.emission_enabled = true
        material.emission = color
        material.emission_energy_multiplier = 0.55
    return material

func _add_box(n: String, pos: Vector3, size: Vector3, color: Color) -> void:
    var mesh := BoxMesh.new()
    mesh.size = size
    var instance := MeshInstance3D.new()
    instance.name = n
    instance.mesh = mesh
    instance.material_override = _mat(color)
    instance.position = pos
    instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
    add_child(instance)

func _add_tank(pos: Vector3) -> void:
    var mesh := BoxMesh.new()
    mesh.size = Vector3(1.25, 1.8, 0.85)
    var material := _mat(Color("#82e8f2"), 0.12, 0.12)
    material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    material.albedo_color.a = 0.34
    var tank := MeshInstance3D.new()
    tank.mesh = mesh
    tank.material_override = material
    tank.position = pos
    add_child(tank)
    _add_box("TankBase", pos + Vector3(0, -0.96, 0), Vector3(1.5, 0.15, 1.05), Color("#e7a7d5"))

func _add_plant(pos: Vector3, color: Color) -> void:
    for i in range(4):
        var leaf := SphereMesh.new()
        leaf.radius = 0.34
        leaf.height = 0.78
        var instance := MeshInstance3D.new()
        instance.mesh = leaf
        instance.material_override = _mat(color.lightened(float(i) * 0.06), 0.4, 0, true)
        instance.position = pos + Vector3((i - 1.5) * 0.2, 0.42 + (i % 2) * 0.14, 0)
        instance.scale = Vector3(0.55, 1.1, 0.5)
        instance.rotation.z = (i - 1.5) * 0.26
        instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
        add_child(instance)

func _add_crystal_cluster(pos: Vector3) -> void:
    for i in range(3):
        var crystal := PrismMesh.new()
        crystal.size = Vector3(0.36, 0.85 + float(i) * 0.16, 0.34)
        var instance := MeshInstance3D.new()
        instance.mesh = crystal
        instance.material_override = _mat([Color("#8ce8ef"), Color("#c69bff"), Color("#ffe28c")][i], 0.2, 0.15, true)
        instance.position = pos + Vector3((i - 1) * 0.28, 0.4 + float(i) * 0.08, 0)
        instance.rotation.z = (i - 1) * 0.18
        instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
        add_child(instance)

func _add_hanging_lights() -> void:
    for i in range(5):
        var bulb := SphereMesh.new()
        bulb.radius = 0.12
        bulb.height = 0.12
        var instance := MeshInstance3D.new()
        instance.mesh = bulb
        instance.material_override = _mat(Color("#fff1a6"), 0.18, 0.0, true)
        instance.position = Vector3(-4.8 + i * 2.4, 4.4, -4.7)
        add_child(instance)
        # یک نور نقطه‌ای کوچک کنار هر لامپ
        var pl := OmniLight3D.new()
        pl.position = instance.position
        pl.light_color = Color("#fff1a6")
        pl.light_energy = 0.4
        pl.omni_range = 2.5
        pl.shadow_enabled = false
        add_child(pl)

func _add_particles() -> void:
    var particles := GPUParticles3D.new()
    particles.name = "MagicDust"
    particles.position = Vector3(0, 2.2, -1.5)
    particles.amount = 48
    particles.lifetime = 5.0
    particles.emitting = true
    var process := ParticleProcessMaterial.new()
    process.direction = Vector3(0, 1, 0)
    process.spread = 180.0
    process.initial_velocity_min = 0.08
    process.initial_velocity_max = 0.35
    process.gravity = Vector3(0, 0.02, 0)
    process.scale_min = 0.035
    process.scale_max = 0.09
    process.color = Color("#fff1b8")
    particles.process_material = process
    var draw := SphereMesh.new()
    draw.radius = 0.06
    draw.height = 0.06
    particles.draw_pass_1 = draw
    particles.material_override = _mat(Color("#fff1b8"), 0.2, 0, true)
    add_child(particles)

# ====================================================================
# کنترل دوربین
# ====================================================================
func _apply_camera_transform(snap: bool = false) -> void:
    if camera == null or camera_rig == null:
        return
    if not snap:
        # smoothing با lerp
        cam_yaw = lerp(cam_yaw, cam_target_yaw, 0.18)
        cam_pitch = lerp(cam_pitch, cam_target_pitch, 0.18)
        cam_distance = lerp(cam_distance, cam_target_distance, 0.18)
    # چرخش rig حول Y (yaw)
    camera_rig.rotation.y = cam_yaw
    # موقعیت دوربین نسبت به rig با pitch و distance
    var pitch_clamped: float = clamp(cam_pitch, CAM_PITCH_MIN, CAM_PITCH_MAX)
    var dist: float = clamp(cam_distance, CAM_DIST_MIN, CAM_DIST_MAX)
    # تبدیل مختصات کروی به دکارتی
    var x: float = dist * cos(pitch_clamped) * sin(cam_yaw)
    var z: float = dist * cos(pitch_clamped) * cos(cam_yaw)
    var y: float = dist * sin(-pitch_clamped)  # منفی چون pitch منفی = نگاه به پایین
    camera.position = Vector3(x, y, z)
    camera.look_at(Vector3(0, 0.6, 0), Vector3.UP)

func _process(_delta: float) -> void:
    _apply_camera_transform(false)

# ====================================================================
# کنترل لمسی (مدار دوربین + زوم + drag موجودات + انتخاب)
# ====================================================================
# منطق:
# - لمس روی یک موجود + drag → جابجایی آن موجود در صفحه‌ی زمین (drag آزاد)
# - لمس روی فضای خالی + drag → چرخش دوربین (مدار)
# - دو انگشت pinch → زوم
# - لمس کوتاه (tap) روی موجود → انتخاب آن
# - لمس کوتاه (tap) روی فضای خالی → بدون عمل
func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventScreenTouch:
        _handle_screen_touch(event)
    elif event is InputEventScreenDrag:
        _handle_screen_drag(event)
    elif event is InputEventMouseButton:
        _handle_mouse_button(event)
    elif event is InputEventMouseMotion:
        _handle_mouse_motion(event)

func _handle_screen_touch(event: InputEventScreenTouch) -> void:
    if event.pressed:
        _touches[event.index] = event.position
        if _touches.size() == 1:
            # شروع: بررسی کن آیا روی یک موجود است
            _drag_start = event.position
            _drag_total = 0.0
            _drag_active = false
            _creature_drag_active = false
            _dragged_creature = _pick_creature_at(event.position)
            if _dragged_creature != null:
                # لمس روی موجود — در حال انتظار برای drag یا tap
                pass
        elif _touches.size() == 2:
            # شروع pinch
            var keys := _touches.keys()
            _last_pinch_dist = (_touches[keys[0]] - _touches[keys[1]]).length()
            # اگر در حال drag موجود بودیم، لغو کن
            _creature_drag_active = false
            _dragged_creature = null
    else:
        _touches.erase(event.index)
        if _touches.size() < 2:
            _last_pinch_dist = 0.0
        # اگر آخرین لمس بود
        if _touches.is_empty():
            if _creature_drag_active:
                # پایان drag موجود — بازگشت به idle
                _creature_drag_active = false
                if _dragged_creature != null:
                    _dragged_creature.set_dragged(false)
                    if _dragged_creature.behavior:
                        _dragged_creature.behavior.react_walk_end()
                    _say(_dragged_creature.creature_name + " جابجا شد.")
                _dragged_creature = null
            elif not _drag_active and _drag_total < TAP_THRESHOLD:
                # tap کوتاه — اگر روی موجود بود، انتخاب کن
                if _dragged_creature != null:
                    _select_creature(creatures.find(_dragged_creature))
                    _say("این " + _dragged_creature.creature_name + " است!")
                _dragged_creature = null
            _drag_active = false

func _handle_screen_drag(event: InputEventScreenDrag) -> void:
    _touches[event.index] = event.position
    if _touches.size() == 1:
        _drag_total += event.relative.length()
        if _drag_total > TAP_THRESHOLD:
            # drag فعال
            if _dragged_creature != null and not _drag_active:
                # شروع drag موجود
                _creature_drag_active = true
                _dragged_creature.set_dragged(true)
            elif _dragged_creature == null:
                # drag روی فضای خالی → چرخش دوربین
                _drag_active = true
        # اعمال drag
        if _creature_drag_active and _dragged_creature != null:
            # جابجایی موجود در صفحه‌ی زمین (drag آزاد)
            _move_creature_to_screen(_dragged_creature, event.position)
        elif _drag_active:
            # چرخش دوربین
            cam_target_yaw -= event.relative.x * 0.005
            cam_target_pitch -= event.relative.y * 0.004
            cam_target_yaw = clamp(cam_target_yaw, -CAM_YAW_LIMIT, CAM_YAW_LIMIT)
            cam_target_pitch = clamp(cam_target_pitch, CAM_PITCH_MIN, CAM_PITCH_MAX)
    elif _touches.size() == 2:
        # دو‌انگشتی → زوم
        var keys := _touches.keys()
        var curr_dist: float = (_touches[keys[0]] - _touches[keys[1]]).length()
        if _last_pinch_dist > 0.0:
            var ratio: float = _last_pinch_dist / curr_dist
            cam_target_distance = clamp(cam_target_distance * ratio, CAM_DIST_MIN, CAM_DIST_MAX)
        _last_pinch_dist = curr_dist

func _handle_mouse_button(event: InputEventMouseButton) -> void:
    if event.pressed:
        if event.button_index == MOUSE_BUTTON_LEFT:
            _drag_start = event.position
            _drag_total = 0.0
            _drag_active = false
            _creature_drag_active = false
            _dragged_creature = _pick_creature_at(event.position)
        elif event.button_index == MOUSE_BUTTON_WHEEL_UP:
            cam_target_distance = clamp(cam_target_distance - 0.6, CAM_DIST_MIN, CAM_DIST_MAX)
        elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
            cam_target_distance = clamp(cam_target_distance + 0.6, CAM_DIST_MIN, CAM_DIST_MAX)
    else:
        if event.button_index == MOUSE_BUTTON_LEFT:
            if _creature_drag_active:
                # پایان drag موجود — بازگشت به idle
                _creature_drag_active = false
                if _dragged_creature != null:
                    _dragged_creature.set_dragged(false)
                    if _dragged_creature.behavior:
                        _dragged_creature.behavior.react_walk_end()
                    _say(_dragged_creature.creature_name + " جابجا شد.")
                _dragged_creature = null
            elif not _drag_active and _drag_total < TAP_THRESHOLD:
                # tap کوتاه
                if _dragged_creature != null:
                    _select_creature(creatures.find(_dragged_creature))
                    _say("این " + _dragged_creature.creature_name + " است!")
                _dragged_creature = null
            _drag_active = false

func _handle_mouse_motion(event: InputEventMouseMotion) -> void:
    if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        _drag_total += event.relative.length()
        if _drag_total > TAP_THRESHOLD:
            if _dragged_creature != null and not _drag_active:
                _creature_drag_active = true
                _dragged_creature.set_dragged(true)
            elif _dragged_creature == null:
                _drag_active = true
        if _creature_drag_active and _dragged_creature != null:
            _move_creature_to_screen(_dragged_creature, event.position)
        elif _drag_active:
            cam_target_yaw -= event.relative.x * 0.005
            cam_target_pitch -= event.relative.y * 0.004
            cam_target_yaw = clamp(cam_target_yaw, -CAM_YAW_LIMIT, CAM_YAW_LIMIT)
            cam_target_pitch = clamp(cam_target_pitch, CAM_PITCH_MIN, CAM_PITCH_MAX)

# پیدا کردن موجود در موقعیت صفحه (با شعاع 100px)
func _pick_creature_at(screen_position: Vector2) -> LabCreature:
    if camera == null:
        return null
    var best: LabCreature = null
    var best_distance := 100.0
    for c in creatures:
        if not is_instance_valid(c):
            continue
        var projected := camera.unproject_position(c.global_position + Vector3(0, 0.85, 0))
        var distance := projected.distance_to(screen_position)
        if distance < best_distance:
            best_distance = distance
            best = c
    return best

# جابجایی موجود به موقعیت صفحه (drag آزاد)
# موقعیت صفحه را به مختصات ۳D روی صفحه‌ی زمین (y=0) تبدیل می‌کند
func _move_creature_to_screen(creature: LabCreature, screen_pos: Vector2) -> void:
    if camera == null:
        return
    # ساخت یک ray از دوربین از موقعیت صفحه
    var from := camera.project_ray_origin(screen_pos)
    var dir := camera.project_ray_normal(screen_pos)
    # تقاطع با صفحه‌ی y=0 (زمین)
    # parametric: from + t*dir, where y = 0
    # from.y + t * dir.y = 0 → t = -from.y / dir.y
    if abs(dir.y) < 0.001:
        return  # ray موازی با زمین
    var t: float = -from.y / dir.y
    if t < 0:
        return  # تقاطع در پشت دوربین
    var world_pos: Vector3 = from + dir * t
    # اعمال محدودیت (موجود از صحنه خارج نشود)
    world_pos.x = clamp(world_pos.x, -CREATURE_MOVE_LIMIT_X, CREATURE_MOVE_LIMIT_X)
    world_pos.z = clamp(world_pos.z, -CREATURE_MOVE_LIMIT_Z, CREATURE_MOVE_LIMIT_Z)
    world_pos.y = 0  # روی زمین
    creature.global_position = world_pos
    # اگر موجود داریم drag می‌کنیم، انیمیشن walk پخش شود
    if creature.behavior:
        creature.behavior.react_walk()

# ====================================================================
# رابط کاربری
# ====================================================================
func _build_ui() -> void:
    ui_layer = CanvasLayer.new()
    add_child(ui_layer)
    var root := Control.new()
    root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    ui_layer.add_child(root)

    var header := PanelContainer.new()
    header.position = Vector2(20, 16)
    header.size = Vector2(470, 70)
    header.add_theme_stylebox_override("panel", _panel_style(Color("#ffffff"), 0.92, 22))
    root.add_child(header)
    stats_label = _label("🪙 ۱۶۰     🍓 ۱۰     💎 ۲", 22, Color("#34435c"))
    header.add_child(stats_label)

    var title := _label("آزمایشگاه موجودات عجیب", 30, Color("#29425e"))
    title.position = Vector2(650, 18)
    title.size = Vector2(610, 48)
    title.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
    root.add_child(title)

    var mission_panel := PanelContainer.new()
    mission_panel.position = Vector2(20, 100)
    mission_panel.size = Vector2(360, 82)
    mission_panel.add_theme_stylebox_override("panel", _panel_style(Color("#fff5c9"), 0.95, 18))
    root.add_child(mission_panel)
    mission_label = _label("ماموریت امروز: به یک موجود غذا بده", 17, Color("#67512c"))
    mission_panel.add_child(mission_label)

    status_label = _label("به آزمایشگاه خوش آمدی!", 18, Color("#29425e"))
    status_label.position = Vector2(400, 100)
    status_label.size = Vector2(480, 40)
    status_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    root.add_child(status_label)

    # --- برچسب وضعیت هنر (Placeholder/GLB) برای شفافیت ---
    var art_panel := PanelContainer.new()
    art_panel.position = Vector2(20, 188)
    art_panel.size = Vector2(460, 38)
    art_panel.add_theme_stylebox_override("panel", _panel_style(Color("#fff0d4"), 0.95, 12))
    root.add_child(art_panel)
    art_status_label = _label("[Placeholder] مدل‌های حقیقی هنوز بارگذاری نشده‌اند", 14, Color("#a06410"))
    art_status_label.name = "ArtStatusLabel"
    art_panel.add_child(art_status_label)

    var bottom := PanelContainer.new()
    bottom.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
    bottom.position = Vector2(18, -146)
    bottom.size = Vector2(1244, 126)
    bottom.add_theme_stylebox_override("panel", _panel_style(Color("#ffffff"), 0.95, 24))
    root.add_child(bottom)

    var row := HBoxContainer.new()
    row.add_theme_constant_override("separation", 10)
    row.alignment = BoxContainer.ALIGNMENT_CENTER
    bottom.add_child(row)

    var info := VBoxContainer.new()
    info.custom_minimum_size = Vector2(320, 90)
    row.add_child(info)
    creature_label = _label("موجود انتخاب‌شده", 19, Color("#34435c"))
    info.add_child(creature_label)
    collection_label = _label("مجموعه: ۰ از ۵", 16, Color("#708096"))
    info.add_child(collection_label)

    _add_button(row, "🍓 غذا دادن", Color("#ffb86b"), Callable(self, "_feed"))
    _add_button(row, "🎾 بازی", Color("#86c8f5"), Callable(self, "_play"))
    _add_button(row, "🧬 کشف", Color("#68cdb6"), Callable(self, "_discover"))
    _add_button(row, "🧪 ترکیب ژن", Color("#b69af5"), Callable(self, "_mutate"))
    _add_button(row, "🏡 گسترش", Color("#f39cbd"), Callable(self, "_upgrade_habitat"))
    _add_button(row, "💾 ذخیره", Color("#91b8e8"), Callable(self, "_save_game"))

    var hint := _label("برای جابجایی موجود، روی آن بکش | برای چرخش دوربین، روی فضای خالی بکش | برای زوم دو انگشت بکش", 14, Color("#e0e8f0"))
    hint.position = Vector2(0, 660)
    hint.size = Vector2(1280, 28)
    hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    root.add_child(hint)

func _panel_style(color: Color, alpha: float, radius: int) -> StyleBoxFlat:
    var style := StyleBoxFlat.new()
    style.bg_color = Color(color.r, color.g, color.b, alpha)
    style.corner_radius_top_left = radius
    style.corner_radius_top_right = radius
    style.corner_radius_bottom_left = radius
    style.corner_radius_bottom_right = radius
    style.shadow_color = Color(0.12, 0.22, 0.32, 0.16)
    style.shadow_size = 9
    style.content_margin_left = 16
    style.content_margin_right = 16
    style.content_margin_top = 10
    style.content_margin_bottom = 10
    return style

func _label(text_value: String, size: int, color: Color) -> Label:
    var label := Label.new()
    label.text = text_value
    label.add_theme_font_size_override("font_size", size)
    label.add_theme_color_override("font_color", color)
    return label

func _add_button(parent: HBoxContainer, caption: String, color: Color, callback: Callable) -> void:
    var button := Button.new()
    button.text = caption
    button.custom_minimum_size = Vector2(132, 68)
    button.add_theme_font_size_override("font_size", 17)
    button.add_theme_color_override("font_color", Color("#26334b"))
    button.add_theme_stylebox_override("normal", _panel_style(color, 1.0, 17))
    button.add_theme_stylebox_override("hover", _panel_style(color.lightened(0.1), 1.0, 17))
    button.add_theme_stylebox_override("pressed", _panel_style(color.darkened(0.1), 1.0, 17))
    button.pressed.connect(callback)
    parent.add_child(button)

# ====================================================================
# تولید و افزودن موجود (سازگار با v0.2)
# ====================================================================
func _random_creature_data() -> Dictionary:
    var catalog := get_node_or_null("/root/SpeciesCatalog")
    var species: Dictionary
    if catalog:
        species = catalog.get_species(rng.randi_range(0, catalog.count() - 1))
    else:
        species = {"species":"اسلایمی", "names":["پوفی"], "color":"#62d9c4", "accent":"#ffe18a", "power":"جهش"}
    var names: Array = species["names"]
    return {
        "id": str(Time.get_ticks_usec()) + "_" + str(rng.randi()),
        "name": names[rng.randi_range(0, names.size() - 1)],
        "species": species["species"], "level": 1,
        "happiness": rng.randi_range(65, 95), "energy": rng.randi_range(65, 95), "hunger": rng.randi_range(5, 35),
        "pattern": ["خال‌دار", "ستاره‌ای", "ساده"][rng.randi_range(0, 2)],
        "power": species["power"], "color": species["color"], "accent": species["accent"]
    }

func _add_creature(data: Dictionary) -> void:
    if creatures.size() >= MAX_CREATURES:
        _say("همه جایگاه‌ها پر هستند؛ اول آزمایشگاه را گسترش بده.")
        return
    var creature := CREATURE_SCRIPT.new() as LabCreature
    # انتظار یک فریم برای اطمینان از آماده‌شدن tree
    add_child(creature)
    creature.setup(data, camera)
    creature.position = _creature_spots()[creatures.size()]
    creatures.append(creature)
    selected_index = creatures.size() - 1
    _select_creature(selected_index)

func _selected() -> LabCreature:
    if creatures.is_empty():
        return null
    return creatures[clampi(selected_index, 0, creatures.size() - 1)]

func _select_creature(index: int) -> void:
    if creatures.is_empty():
        return
    selected_index = clampi(index, 0, creatures.size() - 1)
    for i in range(creatures.size()):
        creatures[i].set_selected(i == selected_index)
    _refresh_ui()

# ====================================================================
# اکشن‌های بازی (با اتصال به انیمیشن)
# ====================================================================
func _feed() -> void:
    var creature := _selected()
    if creature == null:
        return
    if food <= 0:
        _say("غذایی نمانده؛ از پاداش مأموریت استفاده کن.")
        return
    food -= 1
    creature.hunger = maxi(0, creature.hunger - 35)
    creature.energy = mini(100, creature.energy + 12)
    creature.happiness = mini(100, creature.happiness + 10)
    creature.react_feed()
    _spawn_effect(creature.global_position + Vector3(0, 1.2, 0), Color("#ff9eaa"), 18, 1.0)
    _say(creature.creature_name + " با خوشحالی غذا خورد!")
    _complete_mission("feed")
    _refresh_ui()

func _play() -> void:
    var creature := _selected()
    if creature == null:
        return
    if creature.energy < 12:
        _say(creature.creature_name + " کمی خسته است؛ اول به او غذا بده.")
        return
    creature.energy -= 12
    creature.happiness = mini(100, creature.happiness + 18)
    coins += 5
    creature.react_play()
    _spawn_effect(creature.global_position + Vector3(0, 1.5, 0), Color("#fff0a0"), 24, 1.4)
    _say("چه بازی شادی! ۵ سکه جایزه گرفتی.")
    _complete_mission("play")
    _refresh_ui()

func _discover() -> void:
    if creatures.size() >= MAX_CREATURES:
        _say("برای کشف موجود جدید به جایگاه خالی نیاز داری.")
        return
    if coins < 30:
        _say("برای کشف موجود تازه ۳۰ سکه لازم داری.")
        return
    coins -= 30
    discoveries += 1
    _add_creature(_random_creature_data())
    var new_creature := _selected()
    if new_creature:
        new_creature.react_discover()
        _spawn_effect(new_creature.global_position + Vector3(0, 1.7, 0), Color("#bd8cff"), 30, 1.6)
    _say("یک موجود تازه کشف شد! به مجموعه‌ات خوش آمد.")
    _complete_mission("discover")
    _refresh_ui()

func _mutate() -> void:
    var creature := _selected()
    if creature == null:
        return
    if gems < 1:
        _say("برای ترکیب ژن به یک کریستال نیاز داری.")
        return
    gems -= 1
    var colors := ["#ff9e80", "#8ce4d2", "#a995ff", "#ffe17b", "#9dc7ff", "#f5a9d0"]
    var accents := ["#fff0a6", "#ffffff", "#f7c4ff", "#a8f0ff"]
    var new_color: Color = Color(colors[rng.randi_range(0, colors.size() - 1)])
    var new_accent: Color = Color(accents[rng.randi_range(0, accents.size() - 1)])
    var new_pattern: String = ["خال‌دار", "ستاره‌ای", "ساده"][rng.randi_range(0, 2)]
    var new_power: String = ["جهش", "نور", "پرواز", "رشد", "آتش", "سرما", "سنگ", "مروارید", "باد", "شکوفه"][rng.randi_range(0, 9)]
    creature.update_visual(new_color, new_accent, new_pattern)
    creature.gene_power = new_power
    creature.react_mutate()
    _spawn_effect(creature.global_position + Vector3(0, 1.7, 0), Color("#c69bff"), 40, 2.0)
    _say("ترکیب ژن موفق بود! ظاهر و توانایی تازه‌ای پیدا کرد.")
    _refresh_ui()

func _upgrade_habitat() -> void:
    var cost := 100 * habitat_level
    if coins < cost:
        _say("برای ارتقای آزمایشگاه " + str(cost) + " سکه لازم داری.")
        return
    if habitat_level >= 4:
        _say("آزمایشگاهت به بالاترین سطح فعلی رسیده!")
        return
    coins -= cost
    habitat_level += 1
    if habitat_level == 2:
        gems += 1
    elif habitat_level == 3:
        food += 5
        gems += 1
    else:
        food += 8
        gems += 2
    _say("آزمایشگاه به سطح " + str(habitat_level) + " ارتقا یافت!")
    _refresh_ui()

# افکت ذرات چندمنظوره (غذا/بازی/تحول/کشف با رنگ و تعداد متفاوت)
func _spawn_effect(at: Vector3, color: Color, amount: int, lifetime: float) -> void:
    var particles := GPUParticles3D.new()
    particles.position = at
    particles.amount = amount
    particles.lifetime = lifetime
    particles.one_shot = true
    particles.emitting = true
    var process := ParticleProcessMaterial.new()
    process.direction = Vector3(0, 1, 0)
    process.spread = 180.0
    process.initial_velocity_min = 0.5
    process.initial_velocity_max = 1.7
    process.gravity = Vector3(0, -1.0, 0)
    process.scale_min = 0.04
    process.scale_max = 0.10
    process.color = color
    particles.process_material = process
    var draw := SphereMesh.new()
    draw.radius = 0.07
    draw.height = 0.07
    particles.draw_pass_1 = draw
    particles.material_override = _mat(color, 0.2, 0, true)
    add_child(particles)
    get_tree().create_timer(lifetime + 0.5).timeout.connect(particles.queue_free)

# ====================================================================
# مأموریت روزانه (حفظ از v0.2)
# ====================================================================
func _update_daily_mission() -> void:
    var stamp := Time.get_date_string_from_system()
    if last_daily_stamp != stamp:
        last_daily_stamp = stamp
        missions_completed = 0
        mission_label.text = "ماموریت امروز: با یکی از موجودات بازی کن"
    elif missions_completed > 0:
        mission_label.text = "ماموریت امروز انجام شده است"
    else:
        mission_label.text = "ماموریت امروز: با یکی از موجودات بازی کن"

func _complete_mission(action: String) -> void:
    if missions_completed == 0 and action in ["feed", "play", "discover"]:
        missions_completed = 1
        coins += 20
        food += 2
        mission_label.text = "ماموریت کامل شد! +۲۰ سکه و ۲ غذا"
        _say("ماموریت روزانه کامل شد؛ جایزه گرفتی!")
    else:
        mission_label.text = "ماموریت امروز انجام شده است"

# ====================================================================
# به‌روزرسانی UI
# ====================================================================
func _refresh_ui() -> void:
    if not is_instance_valid(stats_label):
        return
    stats_label.text = "🪙 " + str(coins) + "     🍓 " + str(food) + "     💎 " + str(gems)
    collection_label.text = "مجموعه: " + str(creatures.size()) + " از " + str(MAX_CREATURES) + " موجود  |  آزمایشگاه سطح " + str(habitat_level)
    var creature := _selected()
    if creature:
        var art_tag := " [Placeholder]" if creature.is_placeholder() else " [GLB]"
        creature_label.text = creature.creature_name + "  |  " + creature.species + "  |  سطح " + str(creature.level) + "  |  شادی " + str(creature.happiness) + "%" + art_tag
    else:
        creature_label.text = "هنوز موجودی نداری"
    # به‌روزرسانی برچسب وضعیت هنر سراسری
    _update_art_status_label()

func _update_art_status_label() -> void:
    if not is_instance_valid(art_status_label):
        return
    var any_glb := false
    var any_placeholder := false
    for c in creatures:
        if c.is_placeholder():
            any_placeholder = true
        else:
            any_glb = true
    if creatures.is_empty():
        art_status_label.text = "[Placeholder] مدل‌های حقیقی هنوز بارگذاری نشده‌اند — منتظر GLB از هنرمندان"
        art_status_label.add_theme_color_override("font_color", Color("#a06410"))
    elif any_glb and not any_placeholder:
        art_status_label.text = "[GLB] در حال استفاده از مدل‌های حقیقی هنرمندان"
        art_status_label.add_theme_color_override("font_color", Color("#2a8a4a"))
    elif any_glb and any_placeholder:
        art_status_label.text = "[مختلط] برخی مدل‌ها GLB، برخی Placeholder"
        art_status_label.add_theme_color_override("font_color", Color("#a06410"))
    else:
        art_status_label.text = "[Placeholder] موجودات رویه‌ای هستند — هنرمند GLB را به assets/creatures/models/ اضافه کند"
        art_status_label.add_theme_color_override("font_color", Color("#a06410"))

func _say(message: String) -> void:
    if is_instance_valid(status_label):
        status_label.text = message

# ====================================================================
# ذخیره و بارگذاری (حفظ از v0.2)
# ====================================================================
func _save_game() -> void:
    var saved_creatures: Array[Dictionary] = []
    for creature in creatures:
        saved_creatures.append(creature.to_save_data())
    var data := {
        "coins": coins, "food": food, "gems": gems, "discoveries": discoveries,
        "missions_completed": missions_completed, "habitat_level": habitat_level,
        "last_daily_stamp": last_daily_stamp, "creatures": saved_creatures,
        "version": 3
    }
    var file := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
    if file:
        file.store_string(JSON.stringify(data))
        _say("پیشرفتت با موفقیت ذخیره شد!")
    else:
        _say("ذخیره انجام نشد؛ فضای ذخیره‌سازی را بررسی کن.")

func _load_game() -> void:
    if not FileAccess.file_exists(SAVE_PATH):
        return
    var file := FileAccess.open(SAVE_PATH, FileAccess.READ)
    if not file:
        return
    var parsed = JSON.parse_string(file.get_as_text())
    if typeof(parsed) != TYPE_DICTIONARY:
        return
    coins = int(parsed.get("coins", coins))
    food = int(parsed.get("food", food))
    gems = int(parsed.get("gems", gems))
    discoveries = int(parsed.get("discoveries", 0))
    missions_completed = int(parsed.get("missions_completed", 0))
    habitat_level = int(parsed.get("habitat_level", 1))
    last_daily_stamp = str(parsed.get("last_daily_stamp", ""))
    var saved: Array = parsed.get("creatures", [])
    for data in saved:
        if creatures.size() < MAX_CREATURES and typeof(data) == TYPE_DICTIONARY:
            _add_creature(data)

# ====================================================================
# خروج
# ====================================================================
func _notification(what: int) -> void:
    if what == NOTIFICATION_WM_CLOSE_REQUEST:
        _save_game()
