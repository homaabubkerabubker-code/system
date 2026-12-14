import os
import re
import joblib
from django.conf import settings

_model_path = os.path.join(settings.BASE_DIR, 'complaints', 'ml_model.pkl')
try:
    ml_model = joblib.load(_model_path)
except Exception as e:
    ml_model = None
    print(f"[classifier] تعذر تحميل النموذج: {e}")


def normalize(text):
    text = re.sub(r'[\u064B-\u0652\u0640]', '', text or '')  # تشكيل وتطويل
    text = re.sub('[إأآ]', 'ا', text)
    return text.replace('ى', 'ي').replace('ة', 'ه')


def _norm_list(words):
    return [normalize(w) for w in words]


CATEGORY_KEYWORDS = {
    "إجازات": _norm_list(["اجاز", "مرض", "مريض", "مستشفى", "تعب", "غياب"]),
    "رواتب": _norm_list(["راتب", "رواتب", "مكافأ", "خصم", "علاوة", "حوافز", "اجور"]),
    "بيئة عمل": _norm_list(["تكييف", "مكيف", "مكتب", "بيئة", "كرسي", "اضاءة", "نظافة", "حرارة", "ضوضاء"]),
    "إدارة": _norm_list(["مدير", "ادارة", "رئيس", "مشرف", "ظلم", "تمييز", "تحرش"]),
    "تقنية": _norm_list(["جهاز", "حاسوب", "كمبيوتر", "انترنت", "شبكة", "برنامج", "طابعة", "تقنية"]),
}

HIGH_WORDS = _norm_list(["عاجل", "طارئ", "طارىء", "فوري", "خطر", "خطير",
                         "تحرش", "تهديد", "اعتداء", "اصابة", "ظلم", "تمييز"])
LOW_WORDS = _norm_list(["اقتراح", "ملاحظة", "تحسين", "استفسار"])


def classify_complaint(text):
    text = text.lower()
    
    # 1. العمليات والإنتاج
    if any(w in text for w in ['صمغ', 'غربال', 'ماكينة', 'تعبئة', 'ميزان', 'مخزن', 'إنتاج', 'تصدير', 'خط']):
        return "العمليات والإنتاج"
    
    # 2. السلامة والصحة المهنية
    elif any(w in text for w in ['سلامة', 'حريق', 'طفاية', 'كهرباء', 'أسلاك', 'تسرب', 'إصابة', 'كمامة', 'تهوية']):
        return "السلامة والصحة المهنية"
    
    # 3. الرواتب والمستحقات
    elif any(w in text for w in ['راتب', 'بدل', 'سلفة', 'مستحقات', 'مكافأة', 'خصم']):
        return "الرواتب والمستحقات"
    
    # 4. الموارد البشرية والإجازات
    elif any(w in text for w in ['إجازة', 'ترقية', 'تدريب', 'دورة', 'تثبيت', 'ساعات', 'دوام']):
        return "الموارد البشرية والإجازات"
    
    # 5. الإدارة والتعامل
    elif any(w in text for w in ['مدير', 'مشرف', 'إدارة', 'معاملة', 'رسائل', 'محاباة']):
        return "الإدارة والتعامل"
        
    else:
        return "غير مصنف"

def detect_priority(text):
    text = text.lower()
    # كلمات تدل على خطر داهم أو توقف تام للإنتاج
    danger_words = ['حريق', 'تسرب', 'مكشوفة', 'إصابة', 'خطر', 'توقف', 'تلف', 'طارئ', 'انفجار']
    
    if any(w in text for w in danger_words):
        return "high"
    elif any(w in text for w in ['تأخر', 'رفض', 'خصم', 'شكوى']):
        return "medium"
    else:
        return "low"