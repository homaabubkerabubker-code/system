"""
classifier.py — التصنيف الآلي وتحديد الأولوية.

الاستراتيجية: الكلمات المفتاحية أولاً، ثم النموذج المدرّب (تعلّم آلي) كسند
احتياطي عند عدم وجود تطابق مفتاحي. تُطبَّع النصوص والكلمات بنفس الدالة
قبل المقارنة.
"""
import os
import re

import joblib
from django.conf import settings


def normalize(text):
    """إزالة التشكيل والتطويل وتوحيد الهمزات والياء والتاء المربوطة."""
    text = re.sub(r'[ً-ْـ]', '', (text or '').lower())
    text = re.sub('[إأآ]', 'ا', text)
    return text.replace('ى', 'ي').replace('ة', 'ه')


def _norm_list(words):
    return [normalize(w) for w in words]


# الترتيب مهم: أول فئة تتطابق تُرجَع.
CATEGORY_KEYWORDS = [
    ("السلامة والصحة المهنية", _norm_list(
        ['سلامة', 'حريق', 'طفاية', 'كهرباء', 'أسلاك', 'تسرب', 'إصابة', 'كمامة', 'تهوية'])),
    ("العمليات والإنتاج", _norm_list(
        ['صمغ', 'غربال', 'ماكينة', 'تعبئة', 'ميزان', 'مخزن', 'إنتاج', 'تصدير', 'خط الإنتاج'])),
    ("الرواتب والمستحقات", _norm_list(
        ['راتب', 'رواتب', 'بدل', 'سلفة', 'مستحقات', 'مكافأة', 'خصم', 'علاوة', 'حوافز', 'أجور'])),
    ("الموارد البشرية والإجازات", _norm_list(
        ['إجازة', 'اجازه', 'مرض', 'مريض', 'مستشفى', 'غياب', 'ترقية', 'تدريب', 'دورة', 'تثبيت', 'ساعات', 'دوام'])),
    ("الإدارة والتعامل", _norm_list(
        ['مدير', 'مشرف', 'إدارة', 'رئيس', 'معاملة', 'محاباة', 'ظلم', 'تمييز', 'تحرش'])),
    ("بيئة العمل", _norm_list(
        ['تكييف', 'مكيف', 'مكتب', 'بيئة', 'كرسي', 'إضاءة', 'نظافة', 'حرارة', 'ضوضاء'])),
    ("الدعم التقني", _norm_list(
        ['جهاز', 'حاسوب', 'كمبيوتر', 'انترنت', 'شبكة', 'برنامج', 'طابعة', 'تقنية'])),
]
DEFAULT_CATEGORY = "غير مصنف"

HIGH_WORDS = _norm_list(['حريق', 'تسرب', 'مكشوفة', 'إصابة', 'خطر', 'خطير', 'توقف', 'تلف',
                         'طارئ', 'عاجل', 'فوري', 'انفجار', 'تحرش', 'تهديد', 'اعتداء', 'ظلم', 'تمييز'])
MEDIUM_WORDS = _norm_list(['تأخر', 'رفض', 'خصم', 'شكوى', 'عطل'])
LOW_WORDS = _norm_list(['اقتراح', 'ملاحظة', 'تحسين', 'استفسار'])


# ---------- النموذج المدرّب (تعلّم آلي) ----------
# يُحمَّل مرة واحدة فقط ويُخزَّن في الذاكرة لتجنّب إعادة تحميله مع كل طلب.
_MODEL = None
_MODEL_LOAD_ATTEMPTED = False


def _get_model():
    """تحميل النموذج المدرّب (ml_model.pkl) بشكل كسول مع رجوع آمن عند الفشل."""
    global _MODEL, _MODEL_LOAD_ATTEMPTED
    if not _MODEL_LOAD_ATTEMPTED:
        _MODEL_LOAD_ATTEMPTED = True
        try:
            model_path = os.path.join(settings.BASE_DIR, 'complaints', 'ml_model.pkl')
            _MODEL = joblib.load(model_path)
        except Exception:
            _MODEL = None
    return _MODEL


def classify_complaint(text):
    """يرجع التصنيف: الكلمات المفتاحية أولاً، ثم النموذج المدرّب عند عدم المطابقة."""
    normalized = normalize(text)

    # 1) المطابقة بالكلمات المفتاحية (السلوك الأصلي)
    for category, words in CATEGORY_KEYWORDS:
        if any(w in normalized for w in words):
            return category

    # 2) لا يوجد تطابق مفتاحي → الاستعانة بالنموذج المدرّب
    model = _get_model()
    if model is not None:
        try:
            prediction = model.predict([normalize(text)])[0]
            return str(prediction)
        except Exception:
            pass

    # 3) في حال عدم توفّر النموذج أو فشل تنبّؤه
    return DEFAULT_CATEGORY


def detect_priority(text):
    """يرجع 'high' أو 'medium' أو 'low' (الافتراضي medium مطابقاً للنموذج)."""
    text = normalize(text)
    if any(w in text for w in HIGH_WORDS):
        return "high"
    if any(w in text for w in LOW_WORDS):
        return "low"
    return "medium"