# species_catalog.gd
# ---------------------------------------------------------------------------
# کاتالوگ داده‌محور گونه‌های موجودات Creature Lab (v0.3)
# ۱۰ گونه: ۵ گونه‌ی موجود از v0.2 + ۵ گونه‌ی جدید فانتزی.
# هر گونه شامل: نام، نام انگلیسی (slug) برای فایل GLB، نام‌های فردی،
# رنگ بدن/تأکید، توانایی، نوع سیلوئت، شخصیت رفتاری و یادداشت هنری.
#
# این فایل به‌عنوان Autoloadsingleton به نام SpeciesCatalog ثبت می‌شود
# (در project.godot)، تا هر اسکریپتی بتواند به آن دسترسی داشته باشد.
#
# Attention artists: see docs/Asset_Specification.pdf for the full visual brief.
# ---------------------------------------------------------------------------
extends Node

# ۱۰ گونه با ترتیب ثابت. این ترتیب برای UI و ذخیره‌سازی مهم است.
const SPECIES_LIST: Array[Dictionary] = [
    # --- ۵ گونه‌ی موجود از v0.2 ---
    {
        "species": "اسلایمی",
        "slug": "slimy",
        "names": ["پوفی", "ژله‌جون", "سبزک"],
        "color": "#62d9c4",
        "accent": "#ffe18a",
        "power": "جهش",
        "silhouette": "blob",
        "personality": {"primary": "curious", "secondary": "playful", "energy_baseline": 0.85, "attention_span": 4.0},
        "artist_notes": "توده‌ی ژله‌ای نیمه‌شفاف با براقی چرب، چشم‌های درشت، بدون اندام؛ هنگام حرکت ارتعاش ملایم."
    },
    {
        "species": "شعله‌دم",
        "slug": "flame_tail",
        "names": ["فِلِمی", "آتیشک", "جرقه"],
        "color": "#ff9868",
        "accent": "#ffe07c",
        "power": "آتش",
        "silhouette": "flame",
        "personality": {"primary": "playful", "secondary": "energetic", "energy_baseline": 0.95, "attention_span": 3.0},
        "artist_notes": "بدن گرد کوچک با دم شعله‌مانند و گوش‌های مخروطی؛ امیSSION نارنجی ملایم روی نوک دم و گوش‌ها."
    },
    {
        "species": "ابرپشم",
        "slug": "cloud_wool",
        "names": ["پنبه", "ابرک", "پفولو"],
        "color": "#a9b8ff",
        "accent": "#f7f0ff",
        "power": "پرواز",
        "silhouette": "cloud",
        "personality": {"primary": "lazy", "secondary": "gentle", "energy_baseline": 0.60, "attention_span": 6.0},
        "artist_notes": "توده‌ی پف‌دار ابرمانند با پشم نرم روی بدن، چشم‌های خواب‌آلود؛ شناور در هوا با حرکت موجی."
    },
    {
        "species": "شب‌تاب",
        "slug": "night_glow",
        "names": ["لومی", "ستاره", "ماهک"],
        "color": "#bd8cff",
        "accent": "#fff18a",
        "power": "نور",
        "silhouette": "star",
        "personality": {"primary": "shy", "secondary": "curious", "energy_baseline": 0.70, "attention_span": 5.0},
        "artist_notes": "بدن گرد با نقاط ستاره‌ای روی پشت، شاخک‌های نورانی کوچک؛ امیSSION بنفش ملایم هنگام شب."
    },
    {
        "species": "خزه‌پا",
        "slug": "moss_foot",
        "names": ["موسو", "برگک", "جنگلی"],
        "color": "#8acb73",
        "accent": "#f3d48a",
        "power": "رشد",
        "silhouette": "moss",
        "personality": {"primary": "gentle", "secondary": "lazy", "energy_baseline": 0.55, "attention_span": 7.0},
        "artist_notes": "بدن گرد با پاهای پوشیده از خزه، برگ‌های کوچک روی سر؛ حرکت آرام و سنگین."
    },
    # --- ۵ گونه‌ی جدید فانتزی ---
    {
        "species": "یخ‌شاخ",
        "slug": "frost_horn",
        "names": ["یخی", "بلور", "سردک"],
        "color": "#b8e6ff",
        "accent": "#e8f4ff",
        "power": "سرما",
        "silhouette": "horned",
        "personality": {"primary": "shy", "secondary": "noble", "energy_baseline": 0.65, "attention_span": 6.0},
        "artist_notes": "گوزن‌سان کوچک با شاخک‌های بلور یخی شفاف، بدن پوشیده از کرستال‌های ریز؛ امیSSION آبی‌سرد روی شاخک‌ها."
    },
    {
        "species": "سنگ‌پوست",
        "slug": "stone_hide",
        "names": ["صخره", "گِلی", "کوه‌ک"],
        "color": "#c89b6b",
        "accent": "#8a6a4a",
        "power": "سنگ",
        "silhouette": "armored",
        "personality": {"primary": "lazy", "secondary": "stoic", "energy_baseline": 0.45, "attention_span": 8.0},
        "artist_notes": "بدن حجم‌دار و زره‌پوش مانند آرمازیل، صفحات سنگی روی پشت؛ حرکت کند و سنگین با لرزش زمین هنگام فرود."
    },
    {
        "species": "صدف‌مروارید",
        "slug": "pearl_shell",
        "names": ["مروارید", "صدفی", "درّی"],
        "color": "#ffc8e6",
        "accent": "#fff8fb",
        "power": "مروارید",
        "silhouette": "shell",
        "personality": {"primary": "gentle", "secondary": "shy", "energy_baseline": 0.60, "attention_span": 5.5},
        "artist_notes": "صدف دوکفه‌ای صورتی‌مرواریدی با مروارید درخشان درون؛ هنگام خواب صدف بسته، هنگام بیداری نیمه‌باز با مروارید شناور."
    },
    {
        "species": "بادبال",
        "slug": "wind_balloon",
        "names": ["پفی", "بادک", "بالونک"],
        "color": "#fff5b8",
        "accent": "#ffe9a6",
        "power": "باد",
        "silhouette": "balloon",
        "personality": {"primary": "playful", "secondary": "energetic", "energy_baseline": 0.90, "attention_span": 2.5},
        "artist_notes": "بدن بادکنکی‌شکل سبک با گیس‌های باد در انتها، شناور و نوسانی؛ واکنش سریع به اشاره بازیکن."
    },
    {
        "species": "شکوفه‌دم",
        "slug": "bloom_tail",
        "names": ["شکوفه", "گلک", "بهاری"],
        "color": "#ffb3d1",
        "accent": "#ffe8f1",
        "power": "شکوفه",
        "silhouette": "bloom",
        "personality": {"primary": "curious", "secondary": "playful", "energy_baseline": 0.80, "attention_span": 4.5},
        "artist_notes": "روباه‌سان کوچک با دم گل‌شکوفه‌ای، گل‌های کوچک روی سر و دم؛ حرکت چابک و شاد."
    }
]

# الگوهای ژنتیکی ظاهری (نسخه‌ی v0.2)
const GENE_PATTERNS: Array[String] = ["خال‌دار", "ستاره‌ای", "ساده"]
const GENE_POWERS: Array[String] = ["جهش", "نور", "پرواز", "رشد", "آتش", "سرما", "سنگ", "مروارید", "باد", "شکوفه"]

# نگاشت slug → دیکشنری گونه (برای جستجوی سریع)
var _by_slug: Dictionary = {}

func _ready() -> void:
    for entry in SPECIES_LIST:
        _by_slug[entry["slug"]] = entry

# دریافت گونه با شماره‌ی ایندکس (مثلاً برای انتخاب تصادفی)
func get_species(index: int) -> Dictionary:
    return SPECIES_LIST[clampi(index, 0, SPECIES_LIST.size() - 1)]

# دریافت گونه با slug انگلیسی (مثلاً برای بارگذاری GLB)
func get_by_slug(slug: String) -> Dictionary:
    return _by_slug.get(slug, {})

# دریافت گونه با نام فارسی
func get_by_species_name(name_fa: String) -> Dictionary:
    for entry in SPECIES_LIST:
        if entry["species"] == name_fa:
            return entry
    return SPECIES_LIST[0]

# تعداد گونه‌ها
func count() -> int:
    return SPECIES_LIST.size()

# دریافت slug انگلیسی از نام فارسی گونه
func slug_of(name_fa: String) -> String:
    return get_by_species_name(name_fa).get("slug", "slimy")

# نام فارسی گونه از slug
func species_of(slug: String) -> String:
    return get_by_slug(slug).get("species", "اسلایمی")
