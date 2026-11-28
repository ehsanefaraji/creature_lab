# creature_animator.gd
# ---------------------------------------------------------------------------
# درایور AnimationTree و State Machine برای موجودات.
#
# مسئولیت‌ها:
# 1. یک AnimationPlayer آماده می‌کند (یا از GLB می‌گیرد یا با ProceduralAnim می‌سازد).
# 2. یک AnimationTree می‌سازد با AnimationNodeStateMachine به‌عنوان tree_root.
# 3. برای هر یک از ۱۴ انیمیشن یک حالت (state) اضافه می‌کند و انتقال‌های
#    پیش‌فرض بین "idle" و سایر حالت‌ها را تعریف می‌کند.
# 4. متد `play(state_name)` برای رفتن به یک حالت از طریق AnimationTree.
#
# این مسیر کد برای هر دو حالت Placeholder و GLB حقیقی یکسان است؛ فقط
# AnimationLibrary متفاوت است. وقتی هنرمند GLB با انیمیشن‌های دستی تحویل
# دهد، به‌جای انیمیشن‌های رویه‌ای، همان انیمیشن‌ها پخش می‌شوند.
# ---------------------------------------------------------------------------
extends Node
class_name CreatureAnimator

# سیگنال وقتی حالت تغییر می‌کند
signal state_changed(old_state: String, new_state: String)

# مرجع AnimationPlayer
var anim_player: AnimationPlayer = null
# مرجع AnimationTree
var anim_tree: AnimationTree = null
# مرجع Playback برای کنترل StateMachine
var playback: AnimationNodeStateMachinePlayback = null
# آیا از انیمیشن‌های GLB حقیقی استفاده می‌شود؟
var using_glb: bool = false
# حالت فعلی
var current_state: String = AnimNames.IDLE

# راه‌اندازی با AnimationPlayer موجود (از GLB یا تازه‌ساخته‌شده)
# visual_root: نودی که AnimatedModel زیر آن قرار دارد (برای ساخت AnimationPlayer اگر لازم شد)
func setup(player: AnimationPlayer, visual_root: Node) -> void:
    anim_player = player
    if anim_player == null:
        # اگر GLB AnimationPlayer ندارد، یکی بساز
        anim_player = AnimationPlayer.new()
        anim_player.name = "CreatureAnimationPlayer"
        visual_root.add_child(anim_player)

    # بررسی انیمیشن‌های موجود در AnimationPlayer
    var has_animations := _has_any_required_animation()
    if not has_animations:
        # افزودن AnimationLibrary رویه‌ای (Placeholder)
        var lib := ProceduralAnim.build_library()
        # اگر کتابخانه‌ی "" وجود دارد، نام دیگری استفاده کن
        if anim_player.has_animation_library(""):
            anim_player.remove_animation_library("")
        anim_player.add_animation_library("", lib)
        using_glb = false
        push_warning("[CreatureAnimator] Placeholder - using procedural animations for visual_root: " + visual_root.name)
    else:
        using_glb = true
        print("[CreatureAnimator] Using real GLB animations for visual_root: " + visual_root.name)

    # ساخت AnimationTree و StateMachine
    _setup_state_machine()

# بررسی اینکه آیا AnimationPlayer حداقل idle را دارد
func _has_any_required_animation() -> bool:
    if anim_player == null:
        return false
    for name in AnimNames.ALL:
        if anim_player.has_animation(name):
            return true
    return false

# ساخت AnimationTree با AnimationNodeStateMachine به‌عنوان tree_root
func _setup_state_machine() -> void:
    if anim_tree:
        anim_tree.queue_free()
    anim_tree = AnimationTree.new()
    anim_tree.name = "CreatureAnimationTree"
    anim_tree.anim_player = anim_player.get_path()
    # reset_on_save رو false کن تا تنظیمات از بین نرود
    anim_tree.reset_on_save = true

    var sm := AnimationNodeStateMachine.new()
    # افزودن یک AnimationNodeAnimation برای هر انیمیشن موجود
    for anim_name in AnimNames.ALL:
        if anim_player.has_animation(anim_name):
            var node := AnimationNodeAnimation.new()
            node.animation = anim_name
            sm.add_node(anim_name, node)

    # افزودن انتقال‌های دوطرفه بین idle و سایر حالت‌ها
    # (این انتقال‌ها با travel() فعال می‌شوند؛ advance_mode=MANUAL از حلقه‌ی خودکار جلوگیری می‌کند)
    if sm.has_node(AnimNames.IDLE):
        for anim_name in AnimNames.ALL:
            if anim_name != AnimNames.IDLE and sm.has_node(anim_name):
                # idle -> anim
                var t1 := AnimationNodeStateMachineTransition.new()
                t1.switch_mode = AnimationNodeStateMachineTransition.SWITCH_MODE_IMMEDIATE
                t1.advance_mode = 1
                sm.add_transition(AnimNames.IDLE, anim_name, t1)
                # anim -> idle
                var t2 := AnimationNodeStateMachineTransition.new()
                t2.switch_mode = AnimationNodeStateMachineTransition.SWITCH_MODE_IMMEDIATE
                t2.advance_mode = 1
                sm.add_transition(anim_name, AnimNames.IDLE, t2)

    # چند انتقال مفید اضافی
    # jump → land: وقتی jump تمام می‌شود، به‌صورت خودکار به land برو
    # این انتقال AUTO است چون jump یک‌بار است و باید پس از پایان به land برود.
    # (توجه: land → idle در حلقه‌ی بالا با MANUAL اضافه شده است؛ برای بازگشت به idle،
    # behavior سیستم از timer استفاده می‌کند و صریحاً play(IDLE) را فراخوانی می‌کند.)
    _add_one_way_auto(sm, AnimNames.JUMP, AnimNames.LAND)

    anim_tree.tree_root = sm
    anim_tree.active = true
    add_child(anim_tree)

    # گرفتن playback برای کنترل state machine
    # در Godot 4، playback از طریق AnimationTree با کلید "parameters/playback" دسترس است
    playback = anim_tree.get("parameters/playback")
    if playback == null:
        push_error("[CreatureAnimator] Could not get StateMachinePlayback. AnimationTree travel() will not work.")
    else:
        # شروع از idle
        playback.start(AnimNames.IDLE)
        current_state = AnimNames.IDLE

# افزودن انتقال یک‌طرفه MANUAL (فقط با travel())
func _add_one_way(sm: AnimationNodeStateMachine, from: String, to: String) -> void:
    if sm.has_node(from) and sm.has_node(to):
        var t := AnimationNodeStateMachineTransition.new()
        t.switch_mode = AnimationNodeStateMachineTransition.SWITCH_MODE_IMMEDIATE
        t.advance_mode = 1
        sm.add_transition(from, to, t)

# افزودن انتقال یک‌طرفه AUTO (وقتی انیمیشن مبدأ تمام شد، خودکار به مقصد برو)
func _add_one_way_auto(sm: AnimationNodeStateMachine, from: String, to: String) -> void:
    if sm.has_node(from) and sm.has_node(to):
        var t := AnimationNodeStateMachineTransition.new()
        t.switch_mode = AnimationNodeStateMachineTransition.SWITCH_MODE_IMMEDIATE
        t.advance_mode = AnimationNodeStateMachineTransition.ADVANCE_MODE_AUTO
        sm.add_transition(from, to, t)

# پخش یک حالت (سفر در StateMachine)
func play(state_name: String, fade: float = 0.15) -> void:
    if playback == null:
        return
    if not _state_exists(state_name):
        push_warning("[CreatureAnimator] State not found: " + state_name + " (using " + str(anim_player.get_animation_list()) + ")")
        return
    if current_state == state_name:
        return
    var old := current_state
    playback.travel(state_name)
    current_state = state_name
    state_changed.emit(old, state_name)

# بررسی وجود حالت در StateMachine
func _state_exists(state_name: String) -> bool:
    if playback == null:
        return false
    #AnimationNodeStateMachinePlayback دارای متد get_travel_path یا هست؟
    # در Godot 4 می‌توانیم با anim_player.has_animation بررسی کنیم
    return anim_player != null and anim_player.has_animation(state_name)

# آیا در حال پخش انیمیشن خاصی هستیم؟
func is_playing(state_name: String) -> bool:
    return current_state == state_name

# بازگشت به idle
func to_idle() -> void:
    play(AnimNames.IDLE)
