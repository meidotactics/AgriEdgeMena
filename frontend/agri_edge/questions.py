"""Questionnaire schema (single source of truth): ids follow the V4 contract in the design
(C01–C04, W01–W15, N01–N19). Each option is (value, EN label, AR label)."""
from dataclasses import dataclass, field

UNSURE = ("unsure", "Not sure", "غير متأكد")


@dataclass
class Q:
    id: str
    kind: str                 # "radio" | "multi" | "select"
    en: str
    ar: str
    opts: list
    placeholder: tuple = ("Select an option...", "اختر خياراً...")
    exclusive: tuple = ()     # multi: values that clear every other choice


QS: dict[str, Q] = {q.id: q for q in [
    # ───────────── Shared context ─────────────
    Q("C01", "radio", "Which crop are you assessing?", "ما المحصول الذي تقوم بتقييمه؟",
      [("tomato", "Tomato", "طماطم"), ("other", "Other crop", "محصول آخر"), UNSURE]),
    Q("C02", "select", "Where is it growing?", "أين ينمو المحصول؟",
      [("open_field", "Open field", "حقل مفتوح"),
       ("greenhouse", "Soil-grown greenhouse", "بيت محمي مزروع بالتربة"),
       ("container", "Soil-filled container", "أصيص أو وعاء مملوء بالتربة"),
       ("hydroponic", "Hydroponic or soilless", "زراعة مائية أو بدون تربة"), UNSURE],
      placeholder=("Select growing environment...", "اختر بيئة الزراعة...")),
    Q("C03", "select", "What is the growth stage?", "ما مرحلة النمو الحالية؟",
      [("seedling", "Seedling", "شتلة"), ("vegetative", "Vegetative", "نمو خضري"),
       ("flowering", "Flowering", "إزهار"), ("fruiting", "Fruiting or ripening", "إثمار أو نضج"), UNSURE],
      placeholder=("Select growth stage...", "اختر مرحلة النمو...")),
    Q("C04", "radio", "What is the soil type?", "ما نوع التربة؟",
      [("sandy", "Sandy", "رملية"), ("loamy", "Loamy", "طميية"), ("clay", "Clay", "طينية"),
       ("mixed", "Mixed or other soil", "تربة مختلطة أو أخرى"), UNSURE]),

    # ───────────── Watering — Section A ─────────────
    Q("W01", "radio", "How moist is the soil around the roots, below the surface?",
      "عندما تفحص التربة تحت السطح قرب الجذور، كيف تجد رطوبتها؟",
      [("dry", "Dry", "جافة"), ("slight", "Slightly moist", "رطبة قليلاً"),
       ("adequate", "Adequately moist", "رطبة بما يكفي"),
       ("saturated", "Very wet / saturated", "مبللة جداً / مشبعة بالماء"),
       ("unknown", "Not checked / Not sure", "لم أفحصها أو لست متأكداً")]),
    Q("W02", "radio", "How did you check the soil?", "كيف فحصت رطوبة التربة؟",
      [("below", "Checked below the surface near roots", "فحصت تحت السطح بالقرب من الجذور"),
       ("surface", "Only checked the surface", "فحصت السطح فقط"),
       ("unknown", "Not checked / Not sure", "لم أفحصها أو لست متأكداً")]),
    Q("W03", "radio", "How well does water drain?", "كيف يتصرّف الماء بعد الري؟",
      [("normal", "Drains normally", "يتسرّب في التربة بشكل طبيعي"), ("slow", "Drains slowly", "يتسرّب ببطء"),
       ("standing", "Standing water / waterlogged", "يبقى الماء راكداً أو تظلّ التربة مشبعة بالماء"), UNSURE]),
    # Section B
    Q("W04", "radio", "Are leaves or stems wilting?", "هل تلاحظ ذبولاً في الأوراق أو السيقان؟",
      [("no", "No", "لا"), ("mild", "Mildly", "ذبول خفيف"), ("severe", "Severely", "ذبول شديد"), UNSURE]),
    Q("W05", "radio", "When does wilting occur?", "متى يحدث الذبول؟",
      [("midday", "Midday only and recovers in cooler hours", "وقت الظهيرة فقط، ويزول عندما يبرد الجو"),
       ("morning_evening", "Morning / evening", "في الصباح / المساء"),
       ("persistent", "Persists throughout the day", "يستمر طوال اليوم"), UNSURE]),
    # Section C
    Q("W06", "select", "When was the last irrigation?", "متى رويت النبات آخر مرة؟",
      [("24h", "Within 24 hours", "خلال الساعات الأربع والعشرين الماضية"), ("1_2d", "1–2 days ago", "منذ يوم أو يومين"),
       ("3_4d", "3–4 days ago", "منذ 3–4 أيام"), ("5d_plus", "5+ days ago", "منذ 5 أيام فأكثر"), UNSURE]),
    Q("W07", "radio", "Has rain reached the soil recently (last 2 days)?",
      "هل وصل المطر إلى التربة خلال اليومين الماضيين؟",
      [("none", "None", "لم يهطل مطر"), ("light", "Light", "خفيف"), ("substantial", "Substantial", "غزير"),
       ("not_reached", "Rain did not reach the soil", "لم تصل الأمطار إلى التربة"), UNSURE]),
    Q("W08", "select", "How is the crop watered?", "كيف تروي المحصول؟",
      [("drip", "Drip", "بالتنقيط"), ("manual", "Manual/hose", "يدوياً / بالخرطوم"),
       ("sprinkler", "Sprinkler", "بالرش"), ("other", "Other", "أخرى"), UNSURE]),
    # Additional conditions (optional)
    Q("W09", "select", "How warm is the air around the plant now?", "ما درجة حرارة الهواء قرب النبات الآن؟",
      [("cold", "Cold (below 15°C)", "بارد (أقل من 15°م)"), ("mild", "Mild (15–24°C)", "معتدل (15–24°م)"),
       ("warm", "Warm (25–29°C)", "دافئ (25–29°م)"), ("hot", "Hot (30–34°C)", "حار (30–34°م)"),
       ("very_hot", "Very hot (35°C or more)", "شديد الحرارة (35°م فأكثر)"), UNSURE],
      placeholder=("Select temperature range...", "اختر نطاق درجة الحرارة...")),
    Q("W10", "select", "What is the air humidity like?", "ما مستوى رطوبة الهواء؟",
      [("low", "Low (below 40%)", "منخفضة (أقل من 40%)"), ("moderate", "Moderate (40–70%)", "متوسطة (40–70%)"),
       ("high", "High (above 70%)", "مرتفعة (أعلى من 70%)"), UNSURE],
      placeholder=("Select humidity range...", "اختر مستوى الرطوبة...")),
    Q("W11", "radio", "How much sunlight reaches the plant?", "ما مقدار ضوء الشمس الذي يصل إلى النبات؟",
      [("full", "Full / direct sun", "شمس مباشرة"), ("partial", "Partial shade", "ظل جزئي"),
       ("shade", "Mostly shade", "في الظل معظم الوقت"), UNSURE]),
    Q("W12", "radio", "How windy is it around the plant?", "ما شدّة الرياح حول النبات؟",
      [("calm", "Calm", "هادئة"), ("moderate", "Moderate", "متوسطة"), ("strong", "Strong", "قوية"), UNSURE]),
    Q("W13", "radio", "Is the soil surface covered with mulch?", "هل تغطّي التربة بطبقة واقية، مثل القشّ أو غطاء التربة الزراعي؟",
      [("yes", "Yes", "نعم"), ("no", "No", "لا"), UNSURE]),
    Q("W14", "radio", "Do you see a possible irrigation problem?", "هل تلاحظ مشكلة محتملة في الري؟",
      [("blocked", "Blocked dripper or uneven watering", "نقّاطة مسدودة أو توزيع غير متساوٍ للماء"),
       ("leaks", "Leaks", "تسريبات"), ("none", "No obvious issue", "لا توجد مشكلة واضحة"), UNSURE]),
    Q("W15", "multi", "Are any of these warning signs present?", "هل تظهر أي من علامات التحذير التالية؟",
      [("rapid", "Rapid decline", "تدهور سريع"), ("lesions", "Dark lesions", "بقع داكنة"),
       ("stem", "Stem damage", "تلف في الساق"),
       ("several", "Several nearby plants affected", "تأثر عدة نباتات مجاورة"),
       ("none", "None observed", "لم يُلاحظ أي منها"), UNSURE],
      exclusive=("none", "unsure")),

    # ───────────── Nutrient — Section 01 ─────────────
    Q("N01", "radio", "Are there any abnormal leaf symptoms?", "هل توجد أي أعراض غير طبيعية على الأوراق؟",
      [("yes", "Yes", "نعم"), ("no", "No", "لا"), UNSURE]),
    Q("N02", "radio", "Which leaves showed symptoms first?", "أي الأوراق أظهرت الأعراض أولاً؟",
      [("older", "Older lower leaves", "الأوراق السفلية الأكبر سناً"),
       ("younger", "Younger upper leaves", "الأوراق العلوية الأصغر سناً"),
       ("both", "Both at about the same time", "كلاهما في الوقت نفسه تقريباً"), UNSURE]),
    Q("N03", "multi", "Which leaf colors do you notice?", "ما ألوان الأوراق التي تلاحظها؟",
      [("green", "Normal green", "أخضر طبيعي"), ("pale", "Pale green", "أخضر باهت"),
       ("yellow", "Yellow", "أصفر"), ("brown", "Brown/gray", "بني / رمادي"),
       ("purple", "Purple/reddish", "أرجواني / محمر"), ("mixed", "Mixed/other", "مختلط / أخرى"), UNSURE],
      exclusive=("unsure",)),
    Q("N04", "radio", "Where is the discoloration located?", "أين يتركز تغيّر اللون؟",
      [("whole", "Across the whole leaf", "على كامل الورقة"), ("between_veins", "Between veins", "بين العروق"),
       ("edges", "Along edges/tips", "على الحواف / الأطراف"), ("spots", "Distinct spots/patches", "بقع محددة"),
       ("none", "No discoloration", "لا يوجد تغيّر في اللون"), UNSURE]),
    Q("N05", "radio", "What color are the veins relative to the tissue?", "ما لون العروق مقارنة بالنسيج؟",  # AR-DRAFT
      [("greener", "Greener than surrounding tissue", "أكثر خضرة من النسيج المحيط"),
       ("pale", "Also pale/yellow", "باهتة / صفراء أيضاً"), ("dark", "Brown/dark", "بنية / داكنة"),
       ("normal", "Same normal green", "نفس الأخضر الطبيعي"), UNSURE]),
    Q("N06", "radio", "What do the leaf margins look like?", "كيف تبدو حواف الأوراق؟",
      [("normal", "Normal", "طبيعية"), ("yellow", "Yellow", "صفراء"),
       ("scorched", "Brown/dry/scorched", "بنية / جافة / محترقة"), UNSURE]),
    Q("N07", "radio", "What do the leaf tips look like?", "كيف تبدو أطراف الأوراق؟",
      [("normal", "Normal", "طبيعية"), ("yellow", "Yellow", "صفراء"), ("dry", "Dry/brown", "جافة / بنية"), UNSURE]),
    Q("N08", "radio", "Are the leaves changing shape?", "هل يتغير شكل الأوراق؟",
      [("normal", "Normal", "طبيعي"), ("curled", "Curled/rolled", "ملتف / مجعد"),
       ("distorted", "Distorted new growth", "نمو جديد مشوه"), UNSURE]),
    # Section 02
    Q("N09", "radio", "How is the plant growing?", "كيف ينمو النبات؟",
      [("normal", "Normally", "بشكل طبيعي"), ("stunted", "Slower than expected/stunted", "أبطأ من المتوقع / متقزم"), UNSURE]),
    Q("N10", "radio", "What is the stem condition?", "ما حالة الساق؟",
      [("normal", "Normal", "طبيعي"), ("thin", "Unusually thin", "رفيع بشكل غير معتاد"),
       ("damaged", "Discolored/damaged", "متغير اللون / تالف"), UNSURE]),
    # Section 03
    Q("N11", "multi", "Do you see disease-like lesions or fungal growth?", "هل ترى بقعاً تشبه الأمراض أو نمواً فطرياً؟",
      [("no", "No", "لا"), ("dark", "Dark/brown spots", "بقع داكنة / بنية"), ("fuzzy", "Fuzzy growth", "نمو زغبي"),
       ("water", "Water-soaked patches", "بقع مشبعة بالماء"), UNSURE]),
    Q("N12", "radio", "How widespread are the symptoms?", "ما مدى انتشار الأعراض؟",
      [("few", "One or a few old leaves", "ورقة واحدة أو بضع أوراق قديمة"),
       ("many", "Many leaves on one plant", "عدة أوراق في نبات واحد"),
       ("several", "Several plants", "عدة نباتات"), UNSURE]),
    Q("N13", "radio", "Are the symptoms progressing?", "هل تتطور الأعراض؟",
      [("stable", "Stable", "مستقرة"), ("gradual", "Gradually spreading", "تنتشر تدريجياً"),
       ("rapid", "Rapidly worsening", "تتفاقم بسرعة"), UNSURE]),
    Q("N14", "radio", "How moist is the root zone?", "ما مدى رطوبة منطقة الجذور؟",
      [("dry", "Dry", "جافة"), ("slight", "Slightly moist", "رطبة قليلاً"),
       ("adequate", "Adequately moist", "رطبة بشكل كافٍ"),
       ("saturated", "Very wet/saturated", "مبللة جداً / مشبعة بالماء"),
       ("unknown", "Not checked/not sure", "لم يتم الفحص / غير متأكد")]),
    Q("N15", "radio", "Is drainage adequate?", "هل التصريف جيد؟",
      [("good", "Good", "جيد"), ("slow", "Slow", "بطيء"), ("standing", "Standing water", "مياه راكدة"), UNSURE]),
    # Section 04 (optional)
    Q("N16", "select", "When was fertilizer last applied?", "متى تمت إضافة السماد آخر مرة؟",
      [("7d", "Within 7 days", "خلال 7 أيام"), ("8_30d", "8–30 days ago", "منذ 8–30 يوماً"),
       ("30d_plus", "More than 30 days ago", "منذ أكثر من 30 يوماً"), ("never", "Never", "لم يُضف أبداً"), UNSURE]),
    Q("N17", "multi", "Are there signs of possible salt/fertilizer stress?", "هل توجد علامات محتملة لإجهاد الملوحة أو التسميد؟",  # AR-DRAFT
      [("heavy", "Recent heavy application or spill", "إضافة كثيفة أو انسكاب حديث"),
       ("crust", "White crust on soil", "قشرة بيضاء على التربة"),
       ("neither", "Neither observed", "لم يُلاحظ أي منهما"), UNSURE],
      exclusive=("neither", "unsure")),
    Q("N18", "select", "Has soil pH been tested?", "هل تم فحص درجة حموضة التربة (pH)؟",
      [("low", "Reported low", "منخفضة حسب التقرير"), ("ok", "Reported in suitable range", "ضمن النطاق المناسب حسب التقرير"),
       ("high", "Reported high", "مرتفعة حسب التقرير"), ("none", "Not tested/not sure", "لم يتم الفحص / غير متأكد")]),
    Q("N19", "radio", "Has a soil or leaf tissue test been done?", "هل تم إجراء فحص للتربة أو لأنسجة الأوراق؟",  # AR-DRAFT
      [("no", "No", "لا"), ("not_understood", "Tested but results not understood", "تم الفحص لكن النتائج غير مفهومة"),
       ("expert", "Expert reviewed", "تمت مراجعتها من خبير"), UNSURE]),
]}


def label(opts: list, value: str, lang: str) -> str:
    for v, en, ar in opts:
        if v == value:
            return ar if lang == "ar" else en
    return value
