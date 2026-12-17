"""UI strings (EN / AR). Arabic copy taken from the Figma 'Arabic — RTL' canvas where it
exists; entries marked [AR-DRAFT] were not in the design file and need native review."""

S = {
 "app": ("Agri-Edge MENA", "Agri-Edge MENA"),
 "step_of": ("Step {n} of 3", "الخطوة {n} من 3"),
 "common_q": ("Common Questions", "الأسئلة العامة"),
 "continue_disease": ("Continue to Disease Classification", "المتابعة إلى تصنيف الأمراض"),
 "select_err": ("Please select a valid option before continuing.", "يرجى اختيار خيار صالح قبل المتابعة."),  # [AR-DRAFT]
 # nav
 "back": ("Back", "رجوع"), "skip": ("Skip", "تخطي"), "next": ("Next", "التالي"),
 # stepper
 "st_disease": ("Disease Classification", "تصنيف الأمراض"),
 "st_watering": ("Watering Assessment", "تقييم الري"),
 "st_nutrient": ("Nutrient Screening", "فحص العناصر الغذائية"),
 # disease
 "disease_title": ("Disease Classification", "تصنيف الأمراض"),
 "disease_submit": ("Run Disease Classification", "تشغيل تصنيف المرض"),  # [AR-DRAFT]
 "disease_running": ("Checking your leaf photo…", "جارٍ فحص صورة الورقة…"),
 "disease_ready": ("Backend prediction ready", "تنبؤ الخادم جاهز"),  # [AR-DRAFT]
 "disease_error": ("Could not classify the photo.", "تعذّر تصنيف الصورة."),  # [AR-DRAFT]
 "disease_retry": ("Try again", "حاول مرة أخرى"),  # [AR-DRAFT]
 "disease_need_prediction": ("Run disease classification before continuing, or tap Skip.", "شغّل تصنيف المرض قبل المتابعة، أو اضغط تخطي."),  # [AR-DRAFT]
 "add_photo": ("Add Tomato Leaf Photo", "أضف صورة ورقة طماطم"),
 "take_photo": ("Take Photo", "التقاط صورة"),
 "gallery": ("Choose from Gallery", "اختيار من المعرض"),
 "photo_selected": ("Leaf Photo Selected", "تم اختيار صورة الورقة"),
 "replace": ("Replace Image", "استبدال الصورة"),
 "remove": ("Remove Image", "إزالة الصورة"),
 "photo_required": ("Add a leaf photo or tap Skip to continue.", "أضف صورة ورقة أو اضغط تخطي للمتابعة."),  # [AR-DRAFT]
 "disease_sub": ("Use a photo of one tomato leaf to check for signs of disease.", "استخدم صورة لورقة طماطم واحدة للتحقق من علامات المرض."),
 "photo_hint": ("Choose a clear, well-lit photo of a single tomato leaf.", "اختر صورة واضحة وجيدة الإضاءة لورقة طماطم واحدة."),  # EN: [EN-DRAFT]
 "photo_note": ("Your photo is sent for analysis when you run the check.", "تُرسل صورتك للتحليل عند بدء الفحص."),
 "staged_chip": ("Staged", "مجهّزة"),  # EN: [EN-DRAFT]
 "staged_msg": ("Your photo is ready to check.", "صورتك جاهزة للفحص."),
 "soil_suffix": (" soil", ""),
 "upload_label": ("Upload a leaf photo", "ارفع صورة الورقة"),  # [AR-DRAFT]
 # watering
 "w_title": ("Watering Assessment", "تقييم الري"),
 "w_sub": ("Record your soil, plant, and irrigation observations. All answers stay on this device until the final step.",
           "سجّل ملاحظاتك حول التربة والنبات والري. تبقى جميع الإجابات محفوظة على هذا الجهاز حتى الخطوة النهائية."),
 "ctx_title": ("Shared Context (C01–C04)", "بيانات الزراعة"),  # [AR-DRAFT]
 "ctx_reused": ("Reused from session setup:", "بحسب إجاباتك السابقة:"),  # [AR-DRAFT]
 "sec_a": ("Section A — Root-Zone Observations", "القسم أ — التربة حول الجذور"),
 "sec_a_hint": ("Check soil beneath the surface in the active root zone, not just the dry crust. Inspect a few representative places near plants without damaging roots.",
                "افحص التربة تحت السطح في عدّة مواضع قرب النباتات. تحسّس رطوبتها برفق حتى لا تتضرّر الجذور."),
 "sec_b": ("Section B — Plant Condition", "القسم ب — حالة النبات"),
 "sec_c": ("Section C — Watering History", "القسم ج — سجل الري"),
 "addl": ("Additional Conditions", "ظروف إضافية"),
 "addl_sub": ("Optional observations that help provide more context.", "يمكنك إضافة ملاحظات عن الطقس وطريقة الري."),
 "optional": ("OPTIONAL", "اختياري"),
 "local_note": ("Observations are saved locally as you answer. Final submission happens after Nutrient Screening.",
                "تُحفظ الملاحظات محلياً أثناء الإجابة. يتم الإرسال النهائي بعد فحص العناصر الغذائية."),
 # nutrient
 "n_title": ("Nutrient Screening", "فحص العناصر الغذائية"),
 "n_sub": ("Answer a few questions about your tomato plant's leaf symptoms and growing conditions.",
           "أجب عن بعض الأسئلة حول أعراض أوراق نبات الطماطم وظروف الزراعة."),
 "n_sec1": ("Leaf Symptoms", "أعراض الأوراق"),
 "n_sec2": ("Plant Condition", "حالة النبات"),
 "n_sec3": ("Other Possible Causes", "أسباب محتملة أخرى"),
 "n_sec3_hint": ("Checks for non-nutrient explanations such as disease, spread, or root-zone moisture.",
                 "يتحقق من التفسيرات غير الغذائية مثل الأمراض أو الانتشار أو رطوبة منطقة الجذور."),
 "n_sec4": ("Additional Information", "معلومات إضافية"),
 "section": ("SECTION", "القسم"),
 "answered": ("answered", "تمت الإجابة"),  # [AR-DRAFT]
 "guide_symptoms": ("Visual Guide: Leaf Symptom Patterns", "الدليل البصري: أنماط أعراض الأوراق"),
 "guide_yellow": ("Visual Guide: Yellowing Patterns", "الدليل البصري: أنماط الاصفرار"),  # [AR-DRAFT]
 "guide_uniform": ("Uniform Yellowing — the whole leaf turns pale or yellow, veins included.",
                   "اصفرار متجانس — تتحول الورقة بأكملها إلى الشحوب أو الأصفر بما فيها العروق."),  # [AR-DRAFT]
 "guide_between": ("Yellow Between Green Veins — tissue yellows while the veins stay green.",
                   "اصفرار بين العروق الخضراء — يصفر النسيج بينما تبقى العروق خضراء."),  # [AR-DRAFT]
 "guide_text": ("Older lower leaves vs. younger upper leaves · whole-leaf vs. between-veins · edges and tips scorched · curled or distorted new growth.",
                "الأوراق السفلية الأكبر سناً مقابل العلوية الأصغر سناً · الورقة كاملة مقابل بين العروق · حواف وأطراف محترقة · نمو جديد ملتف أو مشوه."),  # [AR-DRAFT]
 "n01_skip": ("Leaf details skipped because you reported no symptoms.", "تم تخطي تفاصيل الأوراق لأنك لم تلاحظ أي أعراض."),
 "reuse_w12": ("If you checked soil moisture earlier, your answer appears here.", "إذا فحصت رطوبة التربة سابقاً، تظهر إجابتك هنا."),
 "reuse_w3": ("If you checked drainage earlier, your answer appears here.", "إذا فحصت التصريف سابقاً، تظهر إجابتك هنا."),
 "n11_conflict": ('Select either “No” or the signs you observed.', 'اختر «لا» أو حدّد العلامات التي لاحظتها.'),
 # review
 "ready": ("Ready to Submit", "جاهز للإرسال"),
 "final_sub": ("Final Submission", "الإرسال النهائي"),
 "final_sub_text": ("Review the checks you want to submit. Missing observations can limit the result.",
                    "راجع الفحوصات التي تريد إرسالها. قد تؤثّر الملاحظات الناقصة في دقّة النتيجة."),
 "not_applicable": ("Outside scope", "خارج نطاق الفحص"),
 "needs_answers": ("Needs answers", "بحاجة إلى إجابات"),
 "photo_scope": ("The photo check is for tomato leaves. Go back to review the crop, or continue without a photo check.",
                "فحص الصورة مخصّص لأوراق الطماطم. يمكنك الرجوع لمراجعة المحصول أو المتابعة من دون فحص الصورة."),
 "edit_answers": ("Edit answers", "تعديل الإجابات"),
 "included": ("Included Assessment Modules", "وحدات التقييم المضمنة"),
 "photo_staged": ("Photo staged", "تم تجهيز الصورة"),
 "completed": ("Completed", "مكتمل"),
 "skipped": ("Skipped", "تم التخطي"),
 "skipped_note": ("Only the checks you included will appear in your results.", "ستظهر في نتائجك الفحوصات التي أدرجتها فقط."),
 "crop": ("Crop", "المحصول"),
 "submit": ("Submit Assessment", "إرسال التقييم"),
 "submitting": ("Submitting assessment…", "جارٍ إرسال التقييم…"),
 "watering_error": ("Could not complete watering assessment.", "تعذّر إكمال تقييم الري."),  # [AR-DRAFT]
 "watering_result_title": ("Watering assessment result", "نتيجة تقييم الري"),  # [AR-DRAFT]
 # results
 "mock_badge": ("PREVIEW / MIXED DATA", "معاينة / بيانات مختلطة"),  # [AR-DRAFT]
 "r_title": ("Assessment Results", "نتائج التقييم"),
 "nutrient_error": ("Could not complete nutrient screening. Please try again.", "تعذّر إكمال فحص العناصر الغذائية. حاول مرة أخرى."),
 "r_sub": ("Decision-support summary for your submitted modules.", "ملخص دعم القرار للوحدات التي أرسلتها."),
 "r_preview": ("Preview Result State (Mock)", "معاينة حالة النتيجة (تجريبي)"),
 "r_summary": ("Assessment Summary", "ملخص التقييم"),
 "r_summary_text": ("Each completed module is reported independently below based on your submitted photo and observations.",
                    "يُعرض كل نموذج مكتمل بشكل مستقل أدناه استناداً إلى صورتك وملاحظاتك."),
 "m_disease": ("Disease", "الأمراض"), "m_watering": ("Watering", "الري"), "m_nutrients": ("Nutrients", "العناصر"),
 "submitted_photo": ("Submitted Photo", "الصورة المرسلة"),
 "prediction_result": ("Prediction Result", "نتيجة التنبؤ"),  # [AR-DRAFT]
 "predicted_class": ("Predicted class", "الفئة المتوقعة"),  # [AR-DRAFT]
 "confidence": ("Confidence", "الثقة"),  # [AR-DRAFT]
 "probabilities": ("Class probabilities", "احتمالات الفئات"),  # [AR-DRAFT]
 "model_meta": ("Model metadata", "بيانات النموذج"),  # [AR-DRAFT]
 "api_unavailable": ("The photo check is unavailable. Please try again.", "فحص الصورة غير متاح حالياً. حاول مرة أخرى."),
 "invalid_image": ("The selected image is invalid or unreadable.", "الصورة المحددة غير صالحة أو غير قابلة للقراءة."),  # [AR-DRAFT]
 "image_too_large": ("Image is too large. Maximum size is 10 MB.", "الصورة كبيرة جداً. الحد الأقصى 10 ميجابايت."),  # [AR-DRAFT]
 "image_too_many_pixels": ("Image dimensions are too large. Maximum is 20 megapixels.", "أبعاد الصورة كبيرة جداً. الحد الأقصى 20 ميجابكسل."),  # [AR-DRAFT]
 "bad_image_type": ("Unsupported image type. Use JPG, PNG, or WEBP.", "نوع الصورة غير مدعوم. استخدم JPG أو PNG أو WEBP."),  # [AR-DRAFT]
 "malformed_response": ("The prediction service returned an invalid response.", "أرجعت خدمة التنبؤ استجابة غير صالحة."),  # [AR-DRAFT]
 "r_explain": ("Prediction Details", "تفاصيل التنبؤ"),  # [AR-DRAFT]
 "r_evidence": ("Evidence & Next Steps", "الأدلة والخطوات التالية"),
 "r_next": ("What to do next", "الخطوة التالية"),
 "dry_title": ("Your plant may need water", "قد يحتاج نباتك إلى الري"),
 "dry_reason": ("You found dry soil near the roots and reported that water drains normally.", "وجدت أن التربة جافة بالقرب من الجذور وأن الماء يتصَرّف بشكل طبيعي."),
 "watering_notes": ("More about this watering result", "المزيد عن نتيجة الري"),
 "nutrient_notes": ("Observations behind this result", "الملاحظات التي يستند إليها الفحص"),
 "recheck_answers": ("Questions to revisit", "أسئلة تحتاج إلى مراجعة"),
 "mixed_signs": ("The symptoms do not point to one nutrient", "لا تشير الأعراض إلى عنصر غذائي واحد"),
 "no_clear_signs": ("No clear signs of a nutrient problem", "لا توجد علامات واضحة على مشكلة في التغذية"),
 "N11_unassessed": ("Leaf spots or fungal growth were not assessed.", "لم تُفحص بقع الأوراق أو النمو الفطري."),
 "N17_unassessed": ("Signs of salt or fertilizer stress were not assessed.", "لم تُفحص علامات الإجهاد الناتج عن الملوحة أو التسميد."),
 "ph_may_affect_availability": ("Soil acidity can affect how the roots take up nutrients.", "قد تؤثر حموضة التربة في امتصاص الجذور للعناصر الغذائية."),
 "slow_drainage": ("You reported that the soil drains slowly.", "ذكرت أن تصريف الماء في التربة بطيء."),
 "unsupported_or_unknown_scope": ("This check covers tomatoes grown in soil.", "يشمل هذا الفحص الطماطم المزروعة في التربة."),
 "vein_color_unverified": ("The color of the leaf veins still needs checking.", "ما زال لون عروق الأوراق بحاجة إلى فحص."),
 "leaf_photo": ("Leaf classification", "تصنيف الورقة"),
 "leaf_healthy": ("Healthy", "سليمة"),
 "leaf_blight": ("Late Blight", "اللفحة المتأخرة"),
 "leaf_mold": ("Leaf Mold", "عفن الأوراق"),
 "leaf_confidence": ("Classification confidence: {score}", "درجة الثقة في التصنيف: {score}"),
 "leaf_unclear": ("The photo result is unclear", "نتيجة فحص الصورة غير واضحة"),
 "photo_result_note": ("The photo check looks for late blight and leaf mold. Other conditions can look similar.", "يبحث فحص الصورة عن اللفحة المتأخرة وعفن الأوراق. قد تبدو حالات أخرى مشابهة."),
 "r_sources": ("Source References & Submitted Info", "المراجع والمعلومات المرسلة"),
 "r_disclaimer": ("These findings are preliminary. A specialist may need to examine the plant or test a sample to confirm the cause.",
                  "هذه نتائج أولية. قد يحتاج المختص إلى فحص النبات أو تحليل عينة للتأكّد من السبب."),
 "scope_both": ("Watering and nutrients", "الري وتغذية النبات"),
 "scope_title": ("This check is for tomatoes grown in soil", "هذا الفحص مخصّص للطماطم المزروعة في التربة"),
 "scope_other": ("You selected a crop other than tomato.", "اخترت محصولاً غير الطماطم."),
 "scope_crop_unknown": ("The crop type is still unknown.", "لم تحدّد نوع المحصول."),
 "scope_soilless": ("You selected hydroponic or soilless growing.", "اخترت الزراعة المائية أو الزراعة من دون تربة."),
 "scope_system_unknown": ("We need to know whether the plant grows in soil.", "يلزم تحديد ما إذا كان النبات مزروعاً في التربة."),
 "scope_edit": ("Review growing details", "مراجعة بيانات الزراعة"),
 "nutrient_recheck": ("More observations are needed", "نحتاج إلى ملاحظات إضافية لتقييم تغذية النبات"),
 "review_observations": ("Review the questions below and submit your observations again.", "راجع الأسئلة أدناه ثم أعد إرسال ملاحظاتك."),
 "r_note": ("Note: The proposed V4 screening rules have not been independently expert-validated.",
            "ملاحظة: لم يتم التحقق من قواعد الفحص المقترحة (V4) بشكل مستقل من قبل خبراء."),
 "r_restart": ("Start New Assessment", "بدء تقييم جديد"),
 "observed": ("observed_evidence", "observed_evidence"),
}


def s(key: str, lang: str, **kw) -> str:
    en, ar = S[key]
    txt = ar if lang == "ar" else en
    return txt.format(**kw) if kw else txt
