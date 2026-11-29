# creature.gd
# ---------------------------------------------------------------------------
# LabCreature - نودی که یک موجود زنده را در صحنه نمایندگی می‌کند.
# ترکیب‌کننده‌ی سه جزء:
#   - CreatureVisual (مدل/GLB یا Placeholder رویه‌ای)
#   - CreatureAnimator (AnimationTree + StateMachine)
#   - CreatureBehavior (شخصیت و رفتار)
#
# این کلاس با API نسخه‌ی v0.2 سازگار است: setup(), set_selected(), happy_hop(),
# to_save_data() و متغیرهای آمار همچنان کار می‌کنند. در پس‌زمینه، از
# Animator برای پخش انیمیشن‌ها و Behavior برای تصمیم‌گیری استفاده می‌کند.
#
# توجه: اگر هنرمند GLB حقیقی تحویل دهد، همین کد بدون تغییر از انیمیشن‌های
# حقیقی استفاده می‌کند؛ فقط کافی است فایل res://assets/creatures/models/<slug>.glb
# در پوشه قرار گیرد.
# ---------------------------------------------------------------------------
extends Node3D
class_name LabCreature

signal creature_pressed(creature: LabCreature)

# --- داده‌ی بازی (سازگار با v0.2) ---
var creature_id: String = ""
var creature_name: String = "پوفی"
var species: String = "اسلایمی"
var species_slug: String = "slimy"
var level: int = 1
var happiness: int = 76
var energy: int = 82
var hunger: int = 22
var gene_pattern: String = "خال‌دار"
var gene_power: String = "جهش"
var body_color: Color = Color("#63d9c2")
var accent_color: Color = Color("#ffe18a")

# --- وضعیت UI ---
var selected: bool = false

# --- اجزای داخلی ---
var visual: CreatureVisual = null
var animator: CreatureAnimator = null
var behavior: CreatureBehavior = null
var camera: Camera3D = null

# --- حلقه‌ی انتخاب (Aura) ---
var aura: MeshInstance3D = null

# --- متغیرهای قدیمی برای سازگاری با main.gd v0.2 ---
# (main.gd قدیمی به model_root و body_mesh دسترسی داشت؛ در v0.3 از visual استفاده می‌شود)
var model_root: Node3D:
    get:
        return visual.animated_model if visual else null

# --- راه‌اندازی با داده (سازگار با v0.2) ---
func setup(data: Dictionary, cam: Camera3D = null) -> void:
    creature_id = str(data.get("id", str(Time.get_ticks_usec())))
    creature_name = str(data.get("name", creature_name))
    species = str(data.get("species", species))
    level = int(data.get("level", 1))
    happiness = int(data.get("happiness", 76))
    energy = int(data.get("energy", 82))
    hunger = int(data.get("hunger", 22))
    gene_pattern = str(data.get("pattern", "خال‌دار"))
    gene_power = str(data.get("power", "جهش"))
    body_color = Color(str(data.get("color", "#63d9c2")))
    accent_color = Color(str(data.get("accent", "#ffe18a")))
    if cam:
        camera = cam
    # یافتن slug از کاتالوگ
    var catalog := get_node_or_null("/root/SpeciesCatalog")
    if catalog:
        species_slug = catalog.slug_of(species)
    else:
        species_slug = "slimy"
    _build_components()

# ساخت اجزای داخلی (همگام)
func _build_components() -> void:
    # پاکسازی فرزندان قبلی (queue_free در پایان فریم حذف می‌کنند،
    # چون موجود تازه add_child شده، فرزندی برای پاکسازی ندارد)
    for c in get_children():
        if is_instance_valid(c):
            c.queue_free()

    # 1) Visual
    visual = CreatureVisual.new()
    visual.name = "Visual"
    add_child(visual)
    var sil := "blob"
    var catalog := get_node_or_null("/root/SpeciesCatalog")
    if catalog:
        sil = catalog.get_by_slug(species_slug).get("silhouette", "blob")
    visual.setup(species_slug, sil, body_color, accent_color, gene_pattern)

    # 2) Animator
    animator = CreatureAnimator.new()
    animator.name = "Animator"
    add_child(animator)
    animator.setup(visual.glb_anim_player, visual)

    # 3) Behavior
    behavior = CreatureBehavior.new()
    behavior.name = "Behavior"
    add_child(behavior)
    behavior.setup(species_slug, animator, visual, camera)

    # 4) Aura (حلقه‌ی انتخاب)
    _build_aura()

# ساخت حلقه‌ی انتخاب (Aura)
func _build_aura() -> void:
    var halo := TorusMesh.new()
    halo.inner_radius = 0.75
    halo.outer_radius = 0.82
    var mat := StandardMaterial3D.new()
    mat.albedo_color = Color("#fff2a1")
    mat.roughness = 0.25
    mat.metallic = 0.1
    mat.emission_enabled = true
    mat.emission = Color("#fff2a1")
    mat.emission_energy_multiplier = 0.7
    aura = MeshInstance3D.new()
    aura.mesh = halo
    aura.material_override = mat
    aura.position = Vector3(0, 0.06, 0)
    aura.scale = Vector3(1.0, 0.55, 0.72)
    aura.visible = false
    aura.name = "Aura"
    add_child(aura)

# --- _ready ---
# در Godot 4، add_child سینکرون _ready را فراخوانی می‌کند. اگر اینجا هم
# _build_components فراخوانی می‌شد، با فراخوانی بعدی setup() تداخل پیدا می‌کرد
# (دو بار ساختن). setup() تنها مسیر ساخت است و توسط والد (main.gd) پس از
# add_child فراخوانی می‌شود. اگر کسی بدون setup یک LabCreature ساخت، خروجی
# یک موجود خالی (بدون Visual/Animator/Behavior) خواهد بود.
func _ready() -> void:
    pass

# --- _process: به‌روزرسانی آمار Behavior و چرخش Aura ---
func _process(delta: float) -> void:
    if behavior:
        behavior.update_stats(happiness, energy, hunger)
    if aura and is_instance_valid(aura):
        aura.rotation.y += delta * 0.65
        aura.scale = Vector3(1.0 + sin(Time.get_ticks_msec() * 0.003) * 0.025, 0.55, 0.72)
    # اعمال drag offset (موجود در حال drag کمی بالاتر می‌رود)
    if _drag_offset != _drag_target_offset:
        _drag_offset = move_toward(_drag_offset, _drag_target_offset, delta * 4.0)
        if visual and is_instance_valid(visual):
            visual.position.y = _drag_offset

# --- انتخاب (سازگار با v0.2) ---
func set_selected(value: bool) -> void:
    selected = value
    if aura and is_instance_valid(aura):
        aura.visible = value
    if behavior:
        if value:
            behavior.react_select()
        else:
            behavior.react_deselect()

# --- حالت drag (feedback بصری) ---
# وقتی بازیکن در حال drag کردن موجود است:
# - هاله (aura) طلایی پخش شود
# - موجود کمی بالاتر شناور شود (نشانه‌ی برداشته شدن)
var _drag_offset: float = 0.0
var _drag_target_offset: float = 0.0

func set_dragged(value: bool) -> void:
    if value:
        _drag_target_offset = 0.3  # 30cm بالا
        if aura and is_instance_valid(aura):
            aura.visible = true
    else:
        _drag_target_offset = 0.0
        if aura and is_instance_valid(aura):
            aura.visible = selected  # فقط اگر انتخاب شده باشد، باقی بماند

# --- پرش خوشحالی (سازگار با v0.2) ---
# این متد در v0.2 یک tween بود. در v0.3 از انیمیشن happy استفاده می‌کنیم
# و در صورتی که انیماتور آماده نبود، fallback به tween.
func happy_hop() -> void:
    if behavior and animator:
        behavior.react_select()  # پخش happy
    else:
        if visual and visual.animated_model:
            var t := create_tween()
            t.tween_property(visual.animated_model, "position:y", 0.34, 0.14).set_trans(Tween.TRANS_BACK)
            t.tween_property(visual.animated_model, "position:y", 0.0, 0.24).set_trans(Tween.TRANS_BOUNCE)

# --- واکنش‌های رویدادی (برای main.gd جدید) ---
func react_feed() -> void:
    if behavior: behavior.react_feed()
func react_play() -> void:
    if behavior: behavior.react_play()
func react_mutate() -> void:
    if behavior: behavior.react_mutate()
func react_discover() -> void:
    if behavior: behavior.react_discover()
func react_damage() -> void:
    if behavior: behavior.react_damage()

# --- به‌روزرسانی ظاهر (جهش ژن) ---
func update_visual(color: Color, accent: Color, pattern: String) -> void:
    body_color = color
    accent_color = accent
    gene_pattern = pattern
    if visual:
        visual.update_appearance(color, accent, pattern)

# --- ذخیره (سازگار با v0.2) ---
func to_save_data() -> Dictionary:
    return {
        "id": creature_id, "name": creature_name, "species": species,
        "level": level, "happiness": happiness, "energy": energy, "hunger": hunger,
        "pattern": gene_pattern, "power": gene_power,
        "color": body_color.to_html(), "accent": accent_color.to_html()
    }

# --- وضعیت Placeholder برای UI ---
func is_placeholder() -> bool:
    return visual == null or not visual.is_glb
