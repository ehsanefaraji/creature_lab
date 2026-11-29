# creature_behavior.gd
# ---------------------------------------------------------------------------
# سیستم شخصیت و رفتار مبتنی بر گونه.
#
# وظیفه: بر اساس آمار (گرسنگی/شادی/انرژی) و شخصیت گونه، یک "intent"
# انتخاب می‌کند و آن را به CreatureAnimator می‌دهد تا انیمیشن مناسب پخش شود.
#
# شخصیت‌ها (Traits):
# - curious: به محیط نگاه می‌کند، زیاد حرکت می‌کند
# - playful: پرش و چرخش زیاد
# - lazy: کمتر حرکت می‌کند، بیشتر می‌خوابد
# - shy: دوری می‌کند، بی‌صدا
# - gentle: حرکات آرام
# - energetic: انرژی بالا، زیاد فعال
# - noble: باوقار
# - stoic: کم‌توجه
#
# رفتارهای واکنشی (یک‌بار هنگام رویداد):
# - on_feed(): پخش eat
# - on_play(): پخش play
# - on_mutate(): پخش evolve
# - on_discover(): پخش discover
# - on_select(): پخش happy
# - on_deselect(): بازگشت به idle
# - on_damage(): پخش reaction
# ---------------------------------------------------------------------------
extends Node
class_name CreatureBehavior

# --- ارجاعات (توسط LabCreature تنظیم می‌شوند) ---
var animator: CreatureAnimator = null
var visual: CreatureVisual = null
var camera: Camera3D = null
# نام گونه (slug انگلیسی برای جستجو در کاتالوگ)
var species_slug: String = "slimy"
# داده‌ی شخصیت از کاتالوگ
var personality: Dictionary = {}
# آمار فعلی (توسط LabCreature هر فریم به‌روز می‌شود)
var stats := {"happiness": 76, "energy": 82, "hunger": 22}

# --- تنظیمات ---
var decision_interval: float = 3.0
var _timer: float = 0.0
var _current_intent: String = "idle"
var _reacting: bool = false  # آیا در حال یک واکنش یک‌باره؟

func setup(slug: String, anim: CreatureAnimator, vis: CreatureVisual, cam: Camera3D) -> void:
    species_slug = slug
    animator = anim
    visual = vis
    camera = cam
    var catalog := get_node_or_null("/root/SpeciesCatalog")
    if catalog:
        var sp: Dictionary = catalog.get_by_slug(slug)
        personality = sp.get("personality", {})
    # تنظیم period بر اساس attention_span شخصیت
    var att: float = float(personality.get("attention_span", 4.0))
    decision_interval = att

# دریافت آمار از والد (هر فریم)
func update_stats(happiness: int, energy: int, hunger: int) -> void:
    stats["happiness"] = happiness
    stats["energy"] = energy
    stats["hunger"] = hunger

# --- رویدادهای واکنشی (یک‌باره) ---
# هر کدام انیمیشن خاصی را پخش می‌کنند و پس از چند ثانیه به idle بازمی‌گردند.
func react_feed() -> void:
    _trigger_reaction(AnimNames.EAT, 1.2)
func react_play() -> void:
    _trigger_reaction(AnimNames.PLAY, 1.6)
func react_mutate() -> void:
    _trigger_reaction(AnimNames.EVOLVE, 2.0)
func react_discover() -> void:
    _trigger_reaction(AnimNames.DISCOVER, 1.0)
func react_select() -> void:
    _trigger_reaction(AnimNames.HAPPY, 1.2)
func react_deselect() -> void:
    if animator:
        animator.to_idle()
    _reacting = false
func react_damage() -> void:
    _trigger_reaction(AnimNames.REACTION, 0.6)

# واکنش هنگام drag شدن توسط بازیکن: پخش walk بدون timeout
# (هنگام drag، موجود در حال حرکت است — تا زمانی که drag ادامه دارد، walk پخش می‌شود)
func react_walk() -> void:
    if animator == null:
        return
    if _reacting:
        _reacting = false  # لغو هر واکنش قبلی
    is_being_dragged = true
    _current_intent = "walk"
    animator.play(AnimNames.WALK)

# پایان drag: بازگشت به idle
func react_walk_end() -> void:
    if animator == null:
        return
    is_being_dragged = false
    _current_intent = "idle"
    _timer = 0.0  # ریست timer برای تصمیم‌گیری جدید
    animator.to_idle()

# واکنش هنگام شروع انتخاب با tap (نه drag)
# (همان react_select ولی با نام مستعار برای وضوح)

# راه‌اندازی یک واکنش یک‌باره
func _trigger_reaction(anim: String, duration: float) -> void:
    if animator == null:
        return
    _reacting = true
    animator.play(anim)
    # بازگشت به idle پس از duration ثانیه
    var t := get_tree().create_timer(duration)
    t.timeout.connect(func():
        if _reacting:
            animator.to_idle()
            _reacting = false
            _current_intent = "idle"
    )

# --- تصمیم‌گیری دوره‌ای (هر decision_interval ثانیه) ---
# اگر موجود در حال drag توسط بازیکن باشد، decision متوقف می‌شود
# تا intent بازیکن (walk) با intent سیستم تداخل نداشته باشد.
var is_being_dragged: bool = false

func _process(delta: float) -> void:
    if animator == null:
        return
    if _reacting:
        return  # تا پایان واکنش صبر کن
    if is_being_dragged:
        return  # بازیکن کنترل می‌کند، decision متوقف
    _timer += delta
    if _timer >= decision_interval:
        _timer = 0.0
        _decide_intent()

# انتخاب intent بر اساس آمار و شخصیت
func _decide_intent() -> void:
    var h: int = int(stats["hunger"])
    var e: int = int(stats["energy"])
    var hp: int = int(stats["happiness"])

    # اولویت اول: گرسنگی شدید
    if h >= 70:
        _set_intent("hungry")
        return
    # اولویت دوم: کمبود انرژی شدید → خواب
    if e <= 20:
        _set_intent("sleep")
        return
    # اولویت سوم: شادی پایین → غم
    if hp <= 30:
        _set_intent("sad")
        return

    # در غیر این صورت، انتخاب بر اساس شخصیت
    var primary: String = personality.get("primary", "curious")
    var secondary: String = personality.get("secondary", "playful")
    var roll := randf()

    # اگر انرژی متوسط است و شادی بالا، احتمال play
    if hp >= 70 and e >= 50 and (primary == "playful" or secondary == "playful" or primary == "energetic"):
        if roll < 0.35:
            _set_intent("play")
            return
    # اگر شخصیت lethargic است، احتمال idle بیشتر
    if primary == "lazy" or primary == "stoic":
        if roll < 0.65:
            _set_intent("idle")
            return
    # اگر shy است، احتمال sad/idle بیشتر
    if primary == "shy":
        if roll < 0.55:
            _set_intent("idle")
            return
    # اگر curious است، احتمال walk
    if primary == "curious":
        if roll < 0.45:
            _set_intent("walk")
            return
    # در غیر این صورت، idle یا walk
    if roll < 0.5:
        _set_intent("idle")
    else:
        _set_intent("walk")

# اعمال intent به انیماتور
func _set_intent(intent: String) -> void:
    if _current_intent == intent:
        return
    _current_intent = intent
    match intent:
        "idle": animator.play(AnimNames.IDLE)
        "walk": animator.play(AnimNames.WALK)
        "run": animator.play(AnimNames.RUN)
        "sleep": animator.play(AnimNames.SLEEP)
        "sad": animator.play(AnimNames.SAD)
        "hungry": animator.play(AnimNames.HUNGRY)
        "play": animator.play(AnimNames.PLAY)
        "happy": animator.play(AnimNames.HAPPY)
        _: animator.play(AnimNames.IDLE)

# نگاه‌کردن به بازیکن (اختیاری): چرخش آرام AnimatedModel به سمت دوربین
# این تابع از _process فراخوانی نمی‌شود تا با انیمیشن‌های rotation تداخل نکند.
# می‌توان بعداً فعال کرد.
func look_at_player(strength: float = 0.3) -> void:
    if visual == null or visual.animated_model == null or camera == null:
        return
    var dir := (camera.global_position - visual.animated_model.global_position)
    dir.y = 0
    if dir.length() > 0.01:
        var target := atan2(-dir.x, -dir.z)
        var cur := visual.animated_model.rotation.y
        var diff := angle_difference(cur, target)
        visual.animated_model.rotation.y = cur + diff * strength

# نام فعلی intent برای نمایش در UI
func current_intent() -> String:
    return _current_intent
