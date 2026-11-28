# Creature Lab — آزمایشگاه موجودات عجیب (v0.3)

پروژه‌ی بازی اندرویدی سه‌بعدی برای کودکان ۸ تا ۱۰ سال، با Godot 4.3 و GDScript.

## وضعیت این نسخه (v0.3)

این نسخه بر اساس v0.2، یک **ارتقای معماری** است: سیستم انیمیشن و شخصیت برای مصرف دارایی‌های حقیقی GLB آماده شده است، و کاتالوگ گونه‌ها از ۵ به ۱۰ گونه گسترش یافته است.

### شفافیت مهم درباره‌ی دارایی‌های هنری

**تأکید می‌شود:** این نسخه، **مدل‌های سه‌بعدی حقیقی با کیفیت بازی تجاری، ریگ حرفه‌ای و ۱۴۰ انیمیشن دستی** را شامل نمی‌شود. تولید این دارایی‌ها به هنرمند سه‌بعدی نیاز دارد و خارج از امکان محیط اجرایی فعلی است.

در عوض، این نسخه شامل موارد زیر است:
- معماری کد آماده‌ی مصرف GLB (AnimationTree + State Machine + State names)
- سیستم شخصیت و رفتار مبتنی بر گونه (۱۴ حالت انیمیشن)
- ۱۰ گونه‌ی منحصربه‌فرد در کاتالوگ داده‌محور
- Placeholder رویه‌ای **روشن** (با برچسب نارنجی) برای زمانی که GLB هنوز موجود نیست
- دوربین نرم با مدار و زوم لمسی
- نورپردازی حرفه‌ای، سایه‌های نرم، افکت‌های ذرات پیشرفته
- بهینه‌سازی اندروید + گردش‌کار GitHub Actions برای ساخت APK

وقتی هنرمند فایل `<slug>.glb` را در `assets/creatures/models/` قرار دهد، سیستم به‌صورت خودکار از انیمیشن‌های حقیقی استفاده می‌کند و Placeholder حذف می‌شود. هیچ تغییر کد لازم نیست.

## تفاوت با v0.2

| ویژگی | v0.2 | v0.3 |
|---|---|---|
| تعداد گونه‌ها | ۵ | ۱۰ |
| انیمیشن موجودات | پرش واکنشی + پلک زدن | ۱۴ انیمیشن با AnimationTree/StateMachine |
| سیستم شخصیت | ندارد | دارد (per-species traits + intent system) |
| دوربین | ثابت | نرم با مدار + زوم لمسی |
| نورپردازی | DirectionalLight ساده | DirectionalLight با سایه نرم + Glow + Fog + Fill light |
| معماری کد | یک فایل creature.gd | تفکیک‌شده: creature + visual + animator + behavior |
| پوشه‌بندی | flat | assets/creatures/{models,textures,animations,materials}/... |
| اندروید | APK آزمایشی | بهینه‌سازی shadow/texture + ETC2/ASTC |
| CI | workflow ساده | دو مرحله‌ای: validate + export + log upload |

## اجرا در Godot

1. Godot 4.3 یا جدیدتر نصب کنید.
2. Project Manager → Import → انتخاب `project.godot`.
3. پروژه را اجرا کنید.

**نکته:** در این نسخه، موجودات به‌صورت Placeholder رویه‌ای نمایش داده می‌شوند (با برچسب نارنجی کوچک). این دارایی نهایی نیست؛ وقتی هنرمند GLB را به `assets/creatures/models/` اضافه کند، سیستم به‌صورت خودکار آن را بارگذاری می‌کند.

## ساخت APK در GitHub

1. این پوشه را در ریشه‌ی یک repository با شاخه‌ی `main` قرار دهید.
2. به تب **Actions** در GitHub بروید.
3. اجرای **Build Android APK** را با **Run workflow** شروع کنید؛ push روی main هم workflow را اجرا می‌کند.
4. پس از موفقیت، در بخش Artifacts فایل `creature-lab-debug-apk` را دریافت کنید.

گردش‌کار دو مرحله‌ای است:
- **Validate**: اسکریپت‌ها و import بررسی می‌شود.
- **Export**: APK واقعی ساخته و بررسی می‌شود که حجم > 1MB باشد.

## کنترل‌ها

- لمس/کلیک روی موجود برای انتخاب
- یک‌انگشتی drag: چرخش دوربین (مدار)
- دو‌انگشتی pinch: زوم
- چرخ موس: زوم (دسکتاپ)
- دکمه‌های پایین: غذا دادن، بازی، کشف، ترکیب ژن، گسترش آزمایشگاه، ذخیره
- ذخیره‌ی هنگام خروج خودکار

## ساختار پروژه

```
project.godot                       # تنظیمات (mobile rendering + shadows + textures)
scenes/
  main.tscn                         # صحنه‌ی اصلی
scripts/
  main.gd                           # محیط، دوربین، رابط کاربری، منطق بازی، ذخیره
  creatures/
    species_catalog.gd              # کاتالوگ ۱۰ گونه (autoload)
    creature.gd                     # LabCreature - داده + ترکیب‌کننده
    creature_visual.gd              # لودر GLB + Placeholder رویه‌ای
    creature_behavior.gd            # شخصیت و رفتار مبتنی بر گونه
  animation/
    animation_names.gd              # نام‌های ثابت ۱۴ انیمیشن
    creature_animator.gd            # درایور AnimationTree + StateMachine
    procedural_anim.gd              # تولید رویه‌ای انیمیشن (فقط Placeholder)
assets/creatures/
  models/                            # GLB حقیقی هنرمندان (با README)
  textures/                          # بافت‌های جدا (اختیاری)
  animations/                        # انیمیشن‌های جدا (اختیاری)
  materials/                         # متریال‌های جدا (اختیاری)
assets/environment/                  # محیط (آینده)
assets/effects/                      # افکت‌ها (آینده)
docs/                                # مستندات
  Asset_Specification.pdf            # سند مشخصات دارایی برای هنرمندان
  Asset_Specification.docx           # نسخه‌ی قابل ویرایش
  Limitations_and_Roadmap.pdf        # محدودیت‌ها و نقشه‌راه
  Limitations_and_Roadmap.docx
.github/workflows/android.yml        # گردش‌کار CI برای APK
export_presets.cfg                   # تنظیمات خروجی Android
```

## دارایی‌های هنری موردنیاز

برای رسیدن به سطح بازی تجاری، هنرمند باید موارد زیر را تولید کند:
1. ۱۰ مدل GLB (یک فایل برای هر گونه) با ریگ، پلی‌گان ≤ ۸K، بافت PBR.
2. ۱۴ انیمیشن کی‌فریم در هر GLB با نام‌های ثابت.
3. (اختیاری) محیط آزمایشگاه اختصاصی.

برای جزئیات کامل، `docs/Asset_Specification.pdf` را ببینید.
