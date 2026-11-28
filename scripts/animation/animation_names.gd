# animation_names.gd
# ---------------------------------------------------------------------------
# نام‌های ثابت انیمیشن‌ها و حالت‌های رفتاری موجودات.
# هر دو مسیر GLB (انیمیشن‌های واقعی) و Placeholder رویه‌ای از همین نام‌ها
# استفاده می‌کنند تا یکپارچگی حفظ شود.
#
# اگر هنرمند فایل GLB تولید می‌کند، باید انیمیشن‌ها دقیقاً با این نام‌ها
# در فایل GLB ذخیره شوند (مثلاً "idle"، "walk"، "jump" و غیره).
#
# انیمیشن‌های موردنیاز برای هر گونه (۱۴ انیمیشن):
# ---------------------------------------------------------------------------
class_name AnimNames

# --- انیمیشن‌های حرکتی ---
const IDLE := "idle"           # Idle – تنفس، پلک زدن و حرکات طبیعی بدن
const WALK := "walk"           # Walk – راه رفتن طبیعی
const RUN := "run"             # Run – دویدن
const JUMP := "jump"           # Jump – پرش
const LAND := "land"           # Land – فرود

# --- انیمیشن‌های احساسی/رفتاری ---
const HAPPY := "happy"         # Happy – خوشحالی و واکنش مثبت
const SAD := "sad"             # Sad – ناراحتی
const HUNGRY := "hungry"       # Hungry – گرسنگی
const EAT := "eat"             # Eat – غذا خوردن
const PLAY := "play"           # Play – بازی کردن
const SLEEP := "sleep"         # Sleep – خوابیدن

# --- انیمیشن‌های ویژه ---
const DISCOVER := "discover"   # Discover – واکنش هنگام کشف
const EVOLVE := "evolve"       # Evolve – تحول و جهش ژنتیکی
const REACTION := "reaction"   # Damage/Reaction – واکنش به ضربه یا اتفاق ناگهانی

# فهرست کامل انیمیشن‌ها (برای واکشی سیستماتیک از AnimationPlayer)
const ALL: Array[String] = [
    IDLE, WALK, RUN, JUMP, LAND,
    HAPPY, SAD, HUNGRY, EAT, PLAY, SLEEP,
    DISCOVER, EVOLVE, REACTION
]

# نگاشت نام انیمیشن → نام فارسی (برای UI و سند)
const DISPLAY_FA: Dictionary = {
    "idle": "در حال استراحت",
    "walk": "راه رفتن",
    "run": "دویدن",
    "jump": "پرش",
    "land": "فرود",
    "happy": "خوشحال",
    "sad": "ناراحت",
    "hungry": "گرسنه",
    "eat": "غذا خوردن",
    "play": "بازی",
    "sleep": "خواب",
    "discover": "کشف",
    "evolve": "تحول",
    "reaction": "واکنش"
}

# بررسی وجود انیمیشن در AnimationPlayer
static func has_animation(player: AnimationPlayer, name: String) -> bool:
    return player != null and player.has_animation(name)
