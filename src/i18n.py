"""
i18n.py — Bilingual support: English (LTR) and Arabic (RTL).
No settings are auto-saved. Language resets to English on every launch.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt

# Global current language — always starts as English
_LANG: str = "en"

# ---------------------------------------------------------------------------
# Translation table  (key = English string, value = Arabic equivalent)
# ---------------------------------------------------------------------------
_AR: dict[str, str] = {
    # App-level
    "SenClicker": "سن كليكر",
    "Advanced Auto Clicker": "نقّار تلقائي متقدم",
    # Tabs
    "Basic Clicker": "النقر الأساسي",
    "Macro / Sequential": "الماكرو / التسلسلي",
    "Settings": "الإعدادات",
    # Click type
    "Click Type": "نوع النقر",
    "Left Click": "نقر يسار",
    "Right Click": "نقر يمين",
    # Click mode
    "Click Mode": "وضع النقر",
    "Single Click": "نقر مفرد",
    "Double Click": "نقر مزدوج",
    # Interval
    "Click Interval": "فترة النقر",
    "Hours": "ساعات",
    "Minutes": "دقائق",
    "Seconds": "ثوانٍ",
    "Milliseconds": "ميلي ثانية",
    # Repeat
    "Repeat": "التكرار",
    "Repeat continuously until stopped": "تكرار مستمر حتى التوقف",
    "times": "مرة",
    # Location
    "Click Location": "موقع النقر",
    "Current mouse location": "موقع الماوس الحالي",
    "Specific Coordinates": "إحداثيات محددة",
    "X:": "س:",
    "Y:": "ص:",
    "Pick from screen": "انتقاء من الشاشة",
    "Target Window (Background)": "نافذة هدف (خلفية)",
    "Select Window": "اختر نافذة",
    "No window selected": "لم تُختر نافذة",
    # Humanize
    "Humanize Clicks": "محاكاة الإنسان",
    "Add ±10-20% interval jitter and ±3px position noise": "إضافة تشويش ±20-10% في الفترة و±3 بكسل في الموضع",
    # Buttons / status
    "▶  Start  (F5)": "▶  ابدأ  (F5)",
    "■  Stop  (F6)": "■  أوقف  (F6)",
    "Status: Idle": "الحالة: خامل",
    "Status: Running": "الحالة: يعمل",
    "Status: Stopped": "الحالة: متوقف",
    "Clicks: {n}": "النقرات: {n}",
    # Macro tab
    "Macro / Sequential Clicker": "نقر الماكرو / التسلسلي",
    "Steps": "الخطوات",
    "#": "#",
    "X": "س",
    "Y": "ص",
    "Button": "الزر",
    "Delay (ms)": "التأخير (مل.ث)",
    "Description": "الوصف",
    "Add Step": "أضف خطوة",
    "Remove Step": "احذف خطوة",
    "Move Up": "للأعلى",
    "Move Down": "للأسفل",
    "Clear All": "مسح الكل",
    "Export JSON": "تصدير JSON",
    "Import JSON": "استيراد JSON",
    "Export Macro": "تصدير الماكرو",
    "Import Macro": "استيراد الماكرو",
    "Macro files (*.json)": "ملفات الماكرو (*.json)",
    "Pick coordinate from screen": "انتقاء إحداثيات من الشاشة",
    "left": "يسار",
    "right": "يمين",
    "Repeat macro": "تكرار الماكرو",
    # Settings tab
    "Hotkeys": "الاختصارات",
    "Start Hotkey": "مفتاح التشغيل",
    "Stop Hotkey": "مفتاح الإيقاف",
    "Change": "تغيير",
    "Theme": "المظهر",
    "Dark Mode": "الوضع الداكن",
    "Light Mode": "الوضع الفاتح",
    "Language": "اللغة",
    "English": "English",
    "Arabic": "العربية",
    "About": "حول",
    "Version 1.0.0": "الإصدار 1.0.0",
    "Press new hotkey...": "اضغط المفتاح الجديد...",
    # Window picker
    "Select Target Window": "اختر النافذة الهدف",
    "Refresh": "تحديث",
    "Window Title": "عنوان النافذة",
    "PID": "المعرّف",
    "Select": "اختر",
    "Cancel": "إلغاء",
    # Misc
    "Warning": "تحذير",
    "Error": "خطأ",
    "Info": "معلومات",
    "OK": "موافق",
    "Macro saved successfully.": "تم حفظ الماكرو بنجاح.",
    "Macro loaded successfully.": "تم تحميل الماكرو بنجاح.",
    "Invalid or corrupt macro file.": "ملف ماكرو غير صالح أو تالف.",
    "No steps to export.": "لا توجد خطوات للتصدير.",
    "Global hotkeys unavailable": "الاختصارات العامة غير متاحة",
    (
        "Global hotkeys require elevated privileges on Wayland.\n"
        "The app will work normally but Start/Stop hotkeys won't fire globally.\n"
        "Tip: launch with 'sudo' or switch to an X11 session."
    ): (
        "الاختصارات العامة تحتاج صلاحيات رفع على Wayland.\n"
        "التطبيق يعمل بشكل طبيعي لكن اختصارات البدء/الإيقاف لن تعمل عالميًا.\n"
        "نصيحة: شغّل بـ 'sudo' أو انتقل إلى جلسة X11."
    ),
    "SenClicker is still running in the background.": "سن كليكر لا يزال يعمل في الخلفية.",
    "Click the tray icon to restore it.": "انقر على أيقونة الصينية لاستعادته.",
    "Restore": "استعادة",
    "Quit": "خروج",
    "Picking coordinate — click anywhere on screen": "انتقاء الإحداثيات — انقر في أي مكان على الشاشة",
    "Hotkey Capture": "التقاط الاختصار",
    "Press a key (or Escape to cancel)": "اضغط مفتاحًا (أو Escape للإلغاء)",
    "About SenClicker": "حول سن كليكر",
    "A modern, open-source Auto Clicker": "نقّار تلقائي حديث ومفتوح المصدر",
    "Built with PyQt6": "مبني بـ PyQt6",
    "MIT License": "رخصة MIT",
    "Window": "نافذة",
    "Continuously": "مستمر",
    "Count:": "العدد:",
}


def set_lang(lang: str) -> None:
    """Switch active language. lang must be 'en' or 'ar'."""
    global _LANG
    _LANG = lang if lang in ("en", "ar") else "en"


def get_lang() -> str:
    return _LANG


def tr(key: str, **kwargs) -> str:
    """
    Return the translated string for the current language.
    Falls back to the key itself if no translation exists.
    Supports keyword format args: tr("Clicks: {n}", n=42)
    """
    if _LANG == "ar":
        result = _AR.get(key, key)
    else:
        result = key
    return result.format(**kwargs) if kwargs else result


def get_layout_direction() -> Qt.LayoutDirection:
    """Return Qt layout direction for the current language."""
    return (
        Qt.LayoutDirection.RightToLeft
        if _LANG == "ar"
        else Qt.LayoutDirection.LeftToRight
    )
