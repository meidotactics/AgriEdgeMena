"""UI copy and localization helpers for Section 1.

Strings are taken from the Figma screens (EN/AR) as initial UI references.
No agricultural guidance is invented here.
"""

from __future__ import annotations

from agriedge.models import Language, Screen

# Navigation / shell
UI_TEXT: dict[str, dict[str, str]] = {
    "en": {
        "app_name": "Agri-Edge MENA",
        "lang_en": "English",
        "lang_ar": "العربية",
        "back": "Back",
        "next": "Next",
        "skip": "Skip",
        "submit": "Submit",
        "not_integrated": "Not integrated yet",
        "disease_notice": "Disease analysis is not yet integrated. This screen is a UI placeholder only; no image analysis or classification is performed.",
        "shared_title": "Common Questions",
        "shared_subtitle": "Answer a few questions about the plant and growing setup. These answers are reused for this session.",
        "disease_title": "Disease Classification",
        "disease_subtitle": "Upload a tomato leaf photo to classify disease. Your photo stays on this device until the final step.",
        "disease_photo_title": "Add Tomato Leaf Photo",
        "disease_add_photo": "Add Tomato Leaf Photo",
        "disease_empty_hint": "Choose a clear, well-lit photo of a single tomato leaf.",
        "disease_selected_title": "Selected photo",
        "disease_selected_badge": "Ready to review",
        "watering_title": "Watering Assessment",
        "watering_subtitle": "Record your soil, plant, and irrigation observations.\nAll answers stay on this device until the final step.",
        "nutrient_title": "Nutrient Screening",
        "nutrient_subtitle": "Record visible symptoms and context. Screening logic will be enabled in a later section.",
        "results_title": "Results",
        "results_subtitle": "Review the assessment status for each module.",
        "step_of": "Step {current} of {total}",
        "step_disease": "Disease\nClassification",
        "step_watering": "Watering\nAssessment",
        "step_nutrient": "Nutrient\nScreening",
        "shared_summary": "Shared context (C01–C04)",
        "no_answer": "Not selected",
        "footer_note": "Answers stay on this device during this session.",
        "disease_upload_label": "Tomato leaf image (UI only)",
        "disease_upload_help": "Placeholder only — uploading does not run any model or produce a result.",
        "disease_selected": "Selected image",
        "disease_no_image": "No image selected",
        "disease_clear": "Clear selection",
        "placeholder_body": "This section will be implemented in a later approved phase.",
        "coming_soon": "Section not implemented yet",
        "context_edit": "You can edit shared answers by going back to Common Questions.",
        "results_disease": "Disease classification",
        "results_watering": "Watering assessment",
        "results_nutrient": "Nutrient screening",
        "results_not_run": "Not run",
        "results_no_result": "No result yet. Complete the earlier steps to generate module outputs.",
        "language": "Language",
    },
    "ar": {
        "app_name": "Agri-Edge MENA",
        "lang_en": "English",
        "lang_ar": "العربية",
        "back": "رجوع",
        "next": "التالي",
        "skip": "تخطي",
        "submit": "إرسال",
        "not_integrated": "غير مفعّل بعد",
        "disease_notice": "تحليل الأمراض غير مفعّل بعد. هذه الشاشة واجهة مؤقتة فقط؛ لا يتم تحليل الصورة ولا إصدار أي تصنيف.",
        "shared_title": "الأسئلة المشتركة",
        "shared_subtitle": "أجب عن بعض الأسئلة حول النبات وبيئة النمو. ستُعاد استخدام هذه الإجابات خلال هذه الجلسة.",
        "disease_title": "تصنيف المرض",
        "disease_subtitle": "قدّم صورة لورقة طماطم لتصنيف الأمراض. تبقى صورتك محفوظة\nعلى هذا الجهاز حتى الخطوة النهائية.",
        "disease_photo_title": "إضافة صورة ورقة الطماطم",
        "disease_add_photo": "إضافة صورة ورقة الطماطم",
        "disease_empty_hint": "اختر صورة واضحة وجيدة الإضاءة لورقة طماطم واحدة.",
        "disease_selected_title": "الصورة المحددة",
        "disease_selected_badge": "جاهزة للمراجعة",
        "watering_title": "تقييم الري",
        "watering_subtitle": "سجّل ملاحظاتك حول التربة والنبات والري.\nتبقى جميع الإجابات على هذا الجهاز حتى الخطوة الأخيرة.",
        "nutrient_title": "فحص المغذيات",
        "nutrient_subtitle": "سجّل الأعراض الظاهرة والسياق. سيتم تفعيل منطق الفحص في مرحلة لاحقة.",
        "results_title": "النتائج",
        "results_subtitle": "راجع حالة التقييم لكل وحدة.",
        "step_of": "الخطوة {current} من {total}",
        "step_disease": "تصنيف\nالمرض",
        "step_watering": "تقييم\nالري",
        "step_nutrient": "فحص\nالمغذيات",
        "shared_summary": "السياق المشترك (C01–C04)",
        "no_answer": "لم يتم الاختيار",
        "footer_note": "تبقى الإجابات على هذا الجهاز خلال هذه الجلسة.",
        "disease_upload_label": "صورة ورقة الطماطم (واجهة فقط)",
        "disease_upload_help": "عنصر مؤقت — رفع الصورة لا يشغّل أي نموذج ولا ينتج نتيجة.",
        "disease_selected": "الصورة المحددة",
        "disease_no_image": "لم يتم اختيار صورة",
        "disease_clear": "مسح الاختيار",
        "placeholder_body": "سيتم تنفيذ هذا القسم في مرحلة لاحقة معتمدة.",
        "coming_soon": "لم يتم تنفيذ هذا القسم بعد",
        "context_edit": "يمكنك تعديل الإجابات المشتركة بالعودة إلى الأسئلة المشتركة.",
        "results_disease": "تصنيف المرض",
        "results_watering": "تقييم الري",
        "results_nutrient": "فحص المغذيات",
        "results_not_run": "لم يتم التشغيل",
        "results_no_result": "لا توجد نتيجة بعد. أكمل الخطوات السابقة لإنشاء مخرجات الوحدات.",
        "language": "اللغة",
    },
}

# Shared question copy from Figma (EN) and Arabic RTL screen equivalents.
SHARED_QUESTIONS: dict[str, dict[str, dict[str, str]]] = {
    "en": {
        "C01": {
            "label": "Which crop are you assessing?",
            "tomato": "Tomato",
            "other_crop": "Other crop",
            "not_sure": "Not sure",
        },
        "C02": {
            "label": "Where is it growing?",
            "placeholder": "Select growing environment...",
            "open_field": "Open field",
            "soil_greenhouse": "Soil-grown greenhouse",
            "soil_container": "Soil-filled container",
            "hydroponic_soilless": "Hydroponic / soilless",
            "not_sure": "Not sure",
        },
        "C03": {
            "label": "What is the growth stage?",
            "placeholder": "Select growth stage...",
            "seedling": "Seedling",
            "vegetative": "Vegetative",
            "flowering": "Flowering",
            "fruiting_ripening": "Fruiting / ripening",
            "not_sure": "Not sure",
        },
        "C04": {
            "label": "What is the soil type?",
            "sandy": "Sandy",
            "loamy": "Loamy",
            "clay": "Clay",
            "mixed_other": "Mixed / other soil",
            "not_sure": "Not sure",
        },
    },
    "ar": {
        "C01": {
            "label": "ما المحصول الذي تقوم بتقييمه؟",
            "tomato": "طماطم",
            "other_crop": "محصول آخر",
            "not_sure": "غير متأكد",
        },
        "C02": {
            "label": "أين يُزرع المحصول؟",
            "placeholder": "اختر بيئة النمو...",
            "open_field": "حقل مفتوح",
            "soil_greenhouse": "بيت محمي (تربة)",
            "soil_container": "حاوية مملوءة بالتربة",
            "hydroponic_soilless": "زراعة مائية / بدون تربة",
            "not_sure": "غير متأكد",
        },
        "C03": {
            "label": "ما مرحلة النمو؟",
            "placeholder": "اختر مرحلة النمو...",
            "seedling": "شتلة",
            "vegetative": "نمو خضري",
            "flowering": "إزهار",
            "fruiting_ripening": "إثمار / نضج",
            "not_sure": "غير متأكد",
        },
        "C04": {
            "label": "ما نوع التربة؟",
            "sandy": "رملية",
            "loamy": "طميية",
            "clay": "طينية",
            "mixed_other": "مختلطة / أخرى",
            "not_sure": "غير متأكد",
        },
    },
}


def t(key: str, lang: Language) -> str:
    return UI_TEXT[lang.value][key]


def q_text(question_id: str, key: str, lang: Language) -> str:
    return SHARED_QUESTIONS[lang.value][question_id][key]


def direction(lang: Language) -> str:
    return "rtl" if lang == Language.AR else "ltr"


def is_rtl(lang: Language) -> bool:
    return lang == Language.AR


def step_label(screen: Screen, lang: Language) -> str:
    mapping = {
        Screen.DISEASE: "step_disease",
        Screen.WATERING: "step_watering",
        Screen.NUTRIENT: "step_nutrient",
    }
    return t(mapping[screen], lang)


ORDERED_STEPS: list[Screen] = [Screen.SHARED_CONTEXT, Screen.DISEASE, Screen.WATERING, Screen.NUTRIENT, Screen.RESULTS]
MAIN_STEPS: list[Screen] = [Screen.DISEASE, Screen.WATERING, Screen.NUTRIENT]
