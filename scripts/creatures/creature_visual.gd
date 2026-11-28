# creature_visual.gd
# ---------------------------------------------------------------------------
# لایه‌ی بصری موجود.
#
# وظیفه:
# 1. تلاش برای بارگذاری `res://assets/creatures/models/<slug>.glb`
# 2. اگر GLB موجود بود: instantiate، فرزندانش را پیمایش و AnimationPlayer آن
#    را در اختیار CreatureAnimator قرار می‌دهد.
# 3. اگر GLB نبود: یک Placeholder رویه‌ای (بدون ادعای دارایی نهایی) بر اساس
#    نوع "silhouette" گونه می‌سازد و یک AnimationPlayer خالی برمی‌گرداند تا
#    CreatureAnimator با ProceduralAnim آن را پر کند.
#
# در Logger به‌صراحت مشخص می‌شود که حالت Placeholder فعال است.
# ---------------------------------------------------------------------------
extends Node3D
class_name CreatureVisual

signal glb_loaded(slug: String)
signal placeholder_built(slug: String)

# مسیر پوشه‌ی مدل‌ها (نسبت به res://)
const MODELS_DIR := "res://assets/creatures/models/"

# مرجع ریشه‌ی مدل (نودی که انیمیشن‌ها روی آن اعمال می‌شوند)
var animated_model: Node3D = null
# مرجع AnimationPlayer موجود در GLB (یا null)
var glb_anim_player: AnimationPlayer = null
# آیا GLB بارگذاری شد؟
var is_glb: bool = false
# داده‌ی رنگ/پترن قابل تغییر در زمان اجرا
var body_color: Color = Color("#63d9c2")
var accent_color: Color = Color("#ffe18a")
var gene_pattern: String = "خال‌دار"
var slug: String = "slimy"
var silhouette: String = "blob"

# برچسب متنی برای لاگ‌ها و UI (نه‌جایگزین هنر)
const PLACEHOLDER_TAG := "[PLACEHOLDER - not final art]"

# راه‌اندازی با داده‌ی گونه و رنگ‌ها
func setup(species_slug: String, sil: String, color: Color, accent: Color, pattern: String) -> void:
    slug = species_slug
    silhouette = sil
    body_color = color
    accent_color = accent
    gene_pattern = pattern
    _build()

# ساخت بصری: اول GLB، سپس Placeholder
func _build() -> void:
    # پاکسازی فرزندان قبلی
    for c in get_children():
        c.queue_free()
    animated_model = null
    glb_anim_player = null
    is_glb = false

    var glb_path := MODELS_DIR + slug + ".glb"
    if _try_load_glb(glb_path):
        is_glb = true
        glb_loaded.emit(slug)
        return

    # اگر GLB نبود، Placeholder رویه‌ای بساز
    _build_procedural_placeholder()
    placeholder_built.emit(slug)
    # هشدار صریح در لاگ
    push_warning("[CreatureVisual] PLACEHOLDER for slug='" + slug + "': no GLB at " + glb_path + ". Building procedural stand-in (NOT final art).")

# تلاش برای بارگذاری GLB از مسیر
func _try_load_glb(path: String) -> bool:
    if not ResourceLoader.exists(path):
        return false
    var packed: PackedScene = ResourceLoader.load(path)
    if packed == null:
        push_error("[CreatureVisual] Failed to load GLB at: " + path)
        return false
    var inst: Node3D = packed.instantiate()
    if inst == null:
        return false
    inst.name = "AnimatedModel"
    add_child(inst)
    animated_model = inst
    # پیدا کردن AnimationPlayer در درون GLB
    glb_anim_player = _find_anim_player(inst)
    return true

# جستجوی بازگشتی AnimationPlayer در فرزندان
func _find_anim_player(node: Node) -> AnimationPlayer:
    if node is AnimationPlayer:
        return node
    for c in node.get_children():
        var found := _find_anim_player(c)
        if found:
            return found
    return null

# --- Placeholder رویه‌ای ---
# این فقط زمانی ساخته می‌شود که GLB هنوز توسط هنرمند تحویل نشده باشد.
# در کد و لاگ به‌صراحت Placeholder نامیده می‌شود و در UI هم برچسب می‌خورد.
func _build_procedural_placeholder() -> void:
    animated_model = Node3D.new()
    animated_model.name = "AnimatedModel"
    add_child(animated_model)
    # ساخت بر اساس نوع سیلوئت
    match silhouette:
        "blob": _sil_blob()
        "flame": _sil_flame()
        "cloud": _sil_cloud()
        "star": _sil_star()
        "moss": _sil_moss()
        "horned": _sil_horned()
        "armored": _sil_armored()
        "shell": _sil_shell()
        "balloon": _sil_balloon()
        "bloom": _sil_bloom()
        _: _sil_blob()
    # افزودن برچسب بصری کوچک "P" بالای سر برای تمایز Placeholder از GLB نهایی
    _add_placeholder_marker()

# --- توابع کمکی متریال ---
func _mat(color: Color, roughness: float = 0.45, metallic: float = 0.0, emission: bool = false) -> StandardMaterial3D:
    var m := StandardMaterial3D.new()
    m.albedo_color = color
    m.roughness = roughness
    m.metallic = metallic
    if emission:
        m.emission_enabled = true
        m.emission = color
        m.emission_energy_multiplier = 0.6
    return m

func _add_mesh(parent: Node3D, mesh: Mesh, mat: Material, pos: Vector3, sc: Vector3 = Vector3.ONE, name: String = "") -> MeshInstance3D:
    var i := MeshInstance3D.new()
    i.mesh = mesh
    i.material_override = mat
    i.position = pos
    i.scale = sc
    if name != "":
        i.name = name
    parent.add_child(i)
    return i

# --- سیلوئت‌ها ---

# blob: اسلایمی - بدن گرد، بدون گوش، پاهای کوچک
func _sil_blob() -> void:
    var body := SphereMesh.new()
    body.radius = 0.6
    body.height = 1.2
    _add_mesh(animated_model, body, _mat(body_color), Vector3(0, 0.65, 0), Vector3(1, 0.95, 0.85), "Body")
    _add_eyes(0.62, 0.85, 0.62)
    _add_cheeks(0.38, 0.55, 0.62)
    _add_pattern_spots()
    # پاهای کوچک
    for s in [-1.0, 1.0]:
        var f := SphereMesh.new()
        f.radius = 0.18
        f.height = 0.22
        _add_mesh(animated_model, f, _mat(accent_color, 0.4), Vector3(s * 0.28, 0.16, 0.1), Vector3(1.1, 0.7, 1.0))
    # تزئین شناور
    _add_float_orb(1.55)

# flame: شعله‌دم - بدن گرد، گوش‌های مخروطی، دم شعله‌ای
func _sil_flame() -> void:
    var body := SphereMesh.new()
    body.radius = 0.55
    body.height = 1.1
    _add_mesh(animated_model, body, _mat(body_color, 0.5), Vector3(0, 0.6, 0), Vector3(1, 0.95, 0.9), "Body")
    _add_eyes(0.62, 0.78, 0.62)
    # گوش‌های مخروطی شعله‌مانند
    for s in [-1.0, 1.0]:
        var c := CylinderMesh.new()
        c.top_radius = 0.02
        c.bottom_radius = 0.18
        c.height = 0.5
        _add_mesh(animated_model, c, _mat(accent_color, 0.3, 0.0, true), Vector3(s * 0.36, 1.18, 0), Vector3(0.75, 1.1, 0.65))
    # دم شعله‌ای
    var t := CylinderMesh.new()
    t.top_radius = 0.0
    t.bottom_radius = 0.28
    t.height = 0.6
    _add_mesh(animated_model, t, _mat(accent_color, 0.2, 0.0, true), Vector3(0, 0.45, -0.55), Vector3(0.7, 1.0, 0.7))
    # پاها
    for s in [-1.0, 1.0]:
        var f := SphereMesh.new()
        f.radius = 0.16
        f.height = 0.22
        _add_mesh(animated_model, f, _mat(accent_color.lightened(0.1), 0.4), Vector3(s * 0.28, 0.15, 0.1), Vector3(1.1, 0.7, 1.0))
    _add_pattern_spots()

# cloud: ابرپشم - پف‌های چندتایی
func _sil_cloud() -> void:
    # چند کره به‌هم‌پیوسته
    var bumps := [Vector3(0, 0.7, 0), Vector3(-0.4, 0.6, 0.05), Vector3(0.4, 0.6, 0.05), Vector3(0, 0.85, -0.1), Vector3(0, 0.55, 0.25)]
    for b in bumps:
        var s := SphereMesh.new()
        s.radius = 0.42
        s.height = 0.65
        _add_mesh(animated_model, s, _mat(body_color, 0.7), b, Vector3(1, 0.9, 0.85))
    _add_eyes(0.45, 0.78, 0.55)
    _add_cheeks(0.55, 0.55, 0.55)
    _add_pattern_spots()

# star: شب‌تاب - بدن گرد با شاخک‌های نوری
func _sil_star() -> void:
    var body := SphereMesh.new()
    body.radius = 0.58
    body.height = 1.15
    _add_mesh(animated_model, body, _mat(body_color, 0.4, 0.05, true), Vector3(0, 0.65, 0), Vector3(1, 0.95, 0.9), "Body")
    _add_eyes(0.6, 0.85, 0.62)
    # شاخک‌های نورانی کوچک (دو عدد)
    for s in [-1.0, 1.0]:
        var ant := CylinderMesh.new()
        ant.top_radius = 0.015
        ant.bottom_radius = 0.025
        ant.height = 0.3
        _add_mesh(animated_model, ant, _mat(accent_color, 0.2, 0.0, true), Vector3(s * 0.15, 1.25, 0), Vector3(1, 1, 1))
        var tip := SphereMesh.new()
        tip.radius = 0.06
        tip.height = 0.06
        _add_mesh(animated_model, tip, _mat(accent_color, 0.15, 0.0, true), Vector3(s * 0.15, 1.42, 0), Vector3.ONE)
    # نقاط ستاره‌ای پشت
    if gene_pattern == "ستاره‌ای" or gene_pattern == "ساده":
        for i in range(5):
            var dot := SphereMesh.new()
            dot.radius = 0.05
            dot.height = 0.06
            var angle := float(i) * TAU / 5.0
            _add_mesh(animated_model, dot, _mat(accent_color, 0.2, 0.0, true), Vector3(cos(angle) * 0.45, 0.72 + sin(angle) * 0.18, -0.45))
    _add_pattern_spots()

# moss: خزه‌پا - بدن گرد با پاهای خزه‌دار
func _sil_moss() -> void:
    var body := SphereMesh.new()
    body.radius = 0.6
    body.height = 1.2
    _add_mesh(animated_model, body, _mat(body_color, 0.7), Vector3(0, 0.65, 0), Vector3(1, 0.95, 0.85), "Body")
    _add_eyes(0.6, 0.85, 0.62)
    # برگ‌های روی سر
    for i in range(3):
        var leaf := SphereMesh.new()
        leaf.radius = 0.12
        leaf.height = 0.32
        _add_mesh(animated_model, leaf, _mat(accent_color, 0.5), Vector3((i - 1) * 0.18, 1.18, 0), Vector3(0.5, 1.2, 0.5), "Leaf" + str(i))
        animated_model.get_child(-1).rotation.z = (i - 1) * 0.3
    # پاهای خزه‌دار
    for s in [-1.0, 1.0]:
        for j in range(3):
            var f := SphereMesh.new()
            f.radius = 0.16
            f.height = 0.18
            _add_mesh(animated_model, f, _mat(body_color.darkened(0.1), 0.7), Vector3(s * (0.2 + j * 0.15), 0.1, 0.1 + j * 0.05), Vector3(1, 0.7, 1))
    _add_pattern_spots()

# horned: یخ‌شاخ - بدن گرد با شاخک‌های بلوری
func _sil_horned() -> void:
    var body := SphereMesh.new()
    body.radius = 0.55
    body.height = 1.1
    _add_mesh(animated_model, body, _mat(body_color, 0.3, 0.15, true), Vector3(0, 0.6, 0), Vector3(1, 0.95, 0.85), "Body")
    _add_eyes(0.6, 0.82, 0.62)
    # شاخک‌های بلوری (دو عدد با چند شاخه)
    for s in [-1.0, 1.0]:
        var main := PrismMesh.new()
        main.size = Vector3(0.1, 0.5, 0.1)
        _add_mesh(animated_model, main, _mat(accent_color, 0.1, 0.4, true), Vector3(s * 0.22, 1.2, 0), Vector3.ONE)
        # شاخه‌های جانبی
        for j in range(2):
            var br := PrismMesh.new()
            br.size = Vector3(0.06, 0.2, 0.06)
            _add_mesh(animated_model, br, _mat(accent_color, 0.1, 0.4, true), Vector3(s * 0.3, 1.3 + j * 0.1, 0), Vector3.ONE)
            animated_model.get_child(-1).rotation.z = s * 0.6
    # پاها
    for s in [-1.0, 1.0]:
        var f := CylinderMesh.new()
        f.top_radius = 0.1
        f.bottom_radius = 0.14
        f.height = 0.25
        _add_mesh(animated_model, f, _mat(body_color.darkened(0.15), 0.5), Vector3(s * 0.28, 0.15, 0.05), Vector3(1, 1, 1))
    _add_pattern_spots()

# armored: سنگ‌پوست - حجمی بزرگ با صفحات سنگی
func _sil_armored() -> void:
    var body := SphereMesh.new()
    body.radius = 0.7
    body.height = 1.3
    _add_mesh(animated_model, body, _mat(body_color, 0.8), Vector3(0, 0.7, 0), Vector3(1.1, 0.85, 1.0), "Body")
    _add_eyes(0.7, 0.9, 0.7)
    # صفحات سنگی روی پشت
    for i in range(4):
        var plate := PrismMesh.new()
        plate.size = Vector3(0.5 - i * 0.05, 0.18, 0.4)
        _add_mesh(animated_model, plate, _mat(accent_color, 0.85), Vector3(0, 0.9 + i * 0.18, -0.35 + i * 0.05), Vector3(1, 1, 1))
        animated_model.get_child(-1).rotation.x = -0.2
    # پاهای ضخیم
    for s in [-1.0, 1.0]:
        for f_idx in range(2):
            var f := CylinderMesh.new()
            f.top_radius = 0.18
            f.bottom_radius = 0.22
            f.height = 0.3
            _add_mesh(animated_model, f, _mat(body_color.darkened(0.2), 0.85), Vector3(s * (0.3 + f_idx * 0.1), 0.15, 0.1 - f_idx * 0.1), Vector3.ONE)
    _add_pattern_spots()

# shell: صدف‌مروارید - صدف دوکفه‌ای با مروارید درون
func _sil_shell() -> void:
    # کفه‌ی بالایی
    var top := SphereMesh.new()
    top.radius = 0.6
    top.height = 0.1
    _add_mesh(animated_model, top, _mat(body_color, 0.3, 0.3, true), Vector3(0, 0.85, 0), Vector3(1.4, 1.0, 1.0))
    # کفه‌ی پایینی
    var bot := SphereMesh.new()
    bot.radius = 0.6
    bot.height = 0.1
    _add_mesh(animated_model, bot, _mat(body_color.darkened(0.05), 0.3, 0.3, true), Vector3(0, 0.55, 0), Vector3(1.4, 1.0, 1.0))
    # لولای صدف
    var hinge := CylinderMesh.new()
    hinge.top_radius = 0.04
    hinge.bottom_radius = 0.04
    hinge.height = 0.7
    _add_mesh(animated_model, hinge, _mat(accent_color, 0.3, 0.2), Vector3(0, 0.7, 0), Vector3.ONE)
    animated_model.get_child(-1).rotation.x = PI * 0.5
    # مروارید درون
    var pearl := SphereMesh.new()
    pearl.radius = 0.18
    pearl.height = 0.18
    _add_mesh(animated_model, pearl, _mat(accent_color, 0.15, 0.5, true), Vector3(0, 0.7, 0.1), Vector3.ONE)
    _add_eyes(0.62, 0.7, 0.45)
    _add_pattern_spots()

# balloon: بادبال - بدن بادکنکی بزرگ با گیس‌های باد
func _sil_balloon() -> void:
    var body := SphereMesh.new()
    body.radius = 0.75
    body.height = 1.4
    _add_mesh(animated_model, body, _mat(body_color, 0.25, 0.0, true), Vector3(0, 0.8, 0), Vector3(1, 0.95, 0.95), "Body")
    _add_eyes(0.7, 1.0, 0.7)
    _add_cheeks(0.85, 0.78, 0.7)
    # گیس‌های باد در انتها
    for i in range(3):
        var strand := CylinderMesh.new()
        strand.top_radius = 0.02
        strand.bottom_radius = 0.04
        strand.height = 0.4
        _add_mesh(animated_model, strand, _mat(accent_color, 0.4), Vector3((i - 1) * 0.1, 0.0, -0.05), Vector3.ONE)
    # یک گره‌ی بادکنک کوچک در زیر
    var knot := SphereMesh.new()
    knot.radius = 0.08
    knot.height = 0.08
    _add_mesh(animated_model, knot, _mat(accent_color.darkened(0.1), 0.4), Vector3(0, 0.08, 0), Vector3.ONE)
    _add_pattern_spots()

# bloom: شکوفه‌دم - روباه‌سان با دم گل
func _sil_bloom() -> void:
    var body := SphereMesh.new()
    body.radius = 0.5
    body.height = 1.0
    _add_mesh(animated_model, body, _mat(body_color, 0.5), Vector3(0, 0.55, 0), Vector3(1, 0.95, 0.9), "Body")
    _add_eyes(0.55, 0.75, 0.55)
    # گوش‌های نوکی
    for s in [-1.0, 1.0]:
        var e := CylinderMesh.new()
        e.top_radius = 0.04
        e.bottom_radius = 0.14
        e.height = 0.3
        _add_mesh(animated_model, e, _mat(body_color.darkened(0.1), 0.5), Vector3(s * 0.25, 1.15, 0), Vector3(0.8, 1, 0.7))
        animated_model.get_child(-1).rotation.z = s * -0.3
    # دم گل‌شکوفه‌ای
    var tail := SphereMesh.new()
    tail.radius = 0.3
    tail.height = 0.4
    _add_mesh(animated_model, tail, _mat(accent_color, 0.5), Vector3(0, 0.6, -0.55), Vector3(0.9, 1.3, 0.9))
    # گل‌های کوچک روی دم
    for i in range(3):
        var fl := SphereMesh.new()
        fl.radius = 0.08
        fl.height = 0.1
        _add_mesh(animated_model, fl, _mat(accent_color.lightened(0.2), 0.4, 0, true), Vector3((i - 1) * 0.12, 0.6 + (i % 2) * 0.1, -0.7), Vector3.ONE)
    # پاها
    for s in [-1.0, 1.0]:
        var f := CylinderMesh.new()
        f.top_radius = 0.08
        f.bottom_radius = 0.12
        f.height = 0.2
        _add_mesh(animated_model, f, _mat(body_color.darkened(0.15), 0.5), Vector3(s * 0.22, 0.12, 0.1), Vector3.ONE)
    _add_pattern_spots()

# --- توابع کمکی مشترک ---

# افزودن چشم‌ها (سفید، سیاه، درخشش)
func _add_eyes(x_off: float, y: float, z: float) -> void:
    var white := _mat(Color("#fffdf6"), 0.18)
    var dark := _mat(Color("#26334b"), 0.2)
    for s in [-1.0, 1.0]:
        var e := SphereMesh.new()
        e.radius = 0.16
        e.height = 0.18
        _add_mesh(animated_model, e, white, Vector3(s * x_off, y, z), Vector3(1, 1.12, 0.55), "Eye" + str(int(s)))
        var p := SphereMesh.new()
        p.radius = 0.085
        p.height = 0.1
        _add_mesh(animated_model, p, dark, Vector3(s * x_off, y - 0.01, z + 0.09), Vector3(1, 1.1, 0.5), "Pupil" + str(int(s)))
        var sh := SphereMesh.new()
        sh.radius = 0.03
        sh.height = 0.035
        _add_mesh(animated_model, sh, white, Vector3(s * x_off - 0.025, y + 0.04, z + 0.13), Vector3.ONE, "Shine" + str(int(s)))

# گونه‌های صورتی
func _add_cheeks(x_off: float, y: float, z: float) -> void:
    var cheek := _mat(Color("#ff9eaa"), 0.5)
    for s in [-1.0, 1.0]:
        var c := SphereMesh.new()
        c.radius = 0.075
        c.height = 0.08
        _add_mesh(animated_model, c, cheek, Vector3(s * x_off, y, z), Vector3(1.25, 0.7, 0.4))

# نقاط الگوی ژنتیکی
func _add_pattern_spots() -> void:
    if gene_pattern == "خال‌دار":
        for spot_pos in [Vector3(-0.30, 0.45, 0.53), Vector3(0.28, 0.40, 0.54), Vector3(0.0, 0.95, 0.52)]:
            var s := SphereMesh.new()
            s.radius = 0.07
            s.height = 0.055
            _add_mesh(animated_model, s, _mat(accent_color, 0.4), spot_pos, Vector3(1.0, 0.7, 0.5))
    elif gene_pattern == "ستاره‌ای":
        for i in range(4):
            var d := SphereMesh.new()
            d.radius = 0.06
            d.height = 0.07
            var ang := float(i) * PI * 0.5
            _add_mesh(animated_model, d, _mat(accent_color, 0.4), Vector3(cos(ang) * 0.43, 0.7 + sin(ang) * 0.22, 0.52))

# مروارید شناور بالای سر
func _add_float_orb(y: float) -> void:
    var o := SphereMesh.new()
    o.radius = 0.1
    o.height = 0.1
    _add_mesh(animated_model, o, _mat(accent_color, 0.2, 0.1, true), Vector3(0, y, 0), Vector3.ONE, "FloatOrb")

# برچسب بصری کوچک "P" برای تمایز Placeholder از GLB نهایی
# (یک مکعب کوچک نارنجی شناور کنار موجود، نه جایگزین هنر)
func _add_placeholder_marker() -> void:
    var m := BoxMesh.new()
    m.size = Vector3(0.1, 0.1, 0.1)
    var mat := StandardMaterial3D.new()
    mat.albedo_color = Color(1.0, 0.45, 0.1, 0.85)
    mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    mat.emission_enabled = true
    mat.emission = Color(1.0, 0.45, 0.1)
    mat.emission_energy_multiplier = 0.5
    var i := MeshInstance3D.new()
    i.mesh = m
    i.material_override = mat
    i.name = "PlaceholderMarker"
    i.position = Vector3(0.95, 1.7, 0)
    animated_model.add_child(i)

# به‌روزرسانی رنگ/پترن در زمان اجرا (مثلاً جهش ژن)
# در حالت Placeholder: کل مش با رنگ/پترن جدید بازسازی می‌شود.
# در حالت GLB: material_override روی mesh instances اعمال می‌شود (یک tint ساده).
func update_appearance(color: Color, accent: Color, pattern: String) -> void:
    body_color = color
    accent_color = accent
    gene_pattern = pattern
    if is_glb:
        # tint ساده روی GLB: اعمال material_override با رنگ جدید روی تمام MeshInstance3Dها
        # این یک راه‌حل سریع است؛ برای رنگ‌آمیزی حرفه‌ای‌تر، GLB باید material variants داشته باشد.
        _apply_glb_tint(color)
    else:
        # بازسازی Placeholder با رنگ/پترن جدید (از طریق _build که ابتدا children را پاک می‌کند)
        _build()

# اعمال material_override روی MeshInstance3Dهای GLB (یک tint ساده)
func _apply_glb_tint(color: Color) -> void:
    if animated_model == null:
        return
    var mat := StandardMaterial3D.new()
    mat.albedo_color = color
    mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    mat.albedo_color.a = 0.6  # شفافیت کم برای اینکه متریال اصلی GLB هم دیده شود
    for child in _find_all_meshes(animated_model):
        child.material_override = mat

# جستجوی بازگشتی همه‌ی MeshInstance3D
func _find_all_meshes(node: Node) -> Array:
    var result: Array = []
    if node is MeshInstance3D:
        result.append(node)
    for c in node.get_children():
        result += _find_all_meshes(c)
    return result
