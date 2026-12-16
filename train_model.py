"""
train_model.py — تدريب نموذج تصنيف الشكاوى + قياس دقته فعليًا.

التشغيل (من C:\\system):   python train_model.py

ما يفعله:
1) يقرأ complaints/data.csv
2) يقيس الدقة بالتحقق المتقاطع (5 طيات × 3 تكرارات): كل عينة تُختبر وهي غير موجودة في التدريب
3) إن وُجد الملف complaints/test_labeled.csv (الشكاوى المصنّفة يدويًا) يقيس الدقة عليه أيضًا
4) يكتب complaints/misclassified_report.csv لمراجعة العينات التي يخطئ فيها النموذج (غالبًا تصنيفها في data.csv هو الخطأ)
5) يدرّب النموذج النهائي على كل البيانات ويحفظه في complaints/ml_model.pkl
"""
import os
import re

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import (
    RepeatedStratifiedKFold, StratifiedKFold, cross_val_predict, cross_val_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

BASE = os.getcwd()   # شغّل السكربت من C:\\system
DATA_PATH = os.path.join(BASE, 'complaints', 'data.csv')
TEST_PATH = os.path.join(BASE, 'complaints', 'test_labeled.csv')   # اختياري: text,category
MODEL_PATH = os.path.join(BASE, 'complaints', 'ml_model.pkl')
REPORT_PATH = os.path.join(BASE, 'complaints', 'misclassified_report.csv')


def normalize(text):
    """مطابقة لدالة normalize في classifier.py (مكتوبة بأكواد يونيكود لتجنب مشاكل النسخ)."""
    text = re.sub('[\u064B-\u0652\u0640]', '', (text or '').lower())   # التشكيل والتطويل
    text = re.sub('[\u0625\u0623\u0622]', '\u0627', text)              # إأآ -> ا
    return text.replace('\u0649', '\u064A').replace('\u0629', '\u0647')  # ى -> ي ، ة -> ه


def build_model():
    # n-grams على مستوى الحروف تتحمل اختلاف التصريف والإملاء في العربية أفضل من الكلمات الكاملة
    return make_pipeline(
        TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), sublinear_tf=True),
        LinearSVC(),
    )


def load(path):
    df = pd.read_csv(path, encoding='utf-8-sig').dropna()
    df['text'] = df['text'].astype(str).str.strip()
    df['category'] = df['category'].astype(str).str.strip()
    df['norm'] = df['text'].map(normalize)
    return df


def main():
    print('جاري قراءة البيانات...')
    df = load(DATA_PATH)
    print(f'عدد العينات: {len(df)}')
    print(df['category'].value_counts().to_string(), '\n')

    X, y = df['norm'], df['category']

    # ---- 1) التحقق المتقاطع ----
    print('جاري قياس الدقة (تحقق متقاطع)...')
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=1)
    scores = cross_val_score(build_model(), X, y, cv=cv)
    print(f'الدقة (Accuracy) = {scores.mean():.1%}  (±{scores.std():.1%})\n')

    pred = cross_val_predict(build_model(), X, y,
                             cv=StratifiedKFold(5, shuffle=True, random_state=42))
    print(classification_report(y, pred, zero_division=0))

    wrong = df.assign(predicted=pred)
    wrong = wrong[wrong['category'] != wrong['predicted']]
    wrong.assign(row_in_csv=wrong.index + 2)[
        ['row_in_csv', 'text', 'category', 'predicted']
    ].to_csv(REPORT_PATH, index=False, encoding='utf-8-sig')
    print(f'تم حفظ {len(wrong)} عينة مختلف عليها في: {REPORT_PATH}\n')

    # ---- 2) مجموعة اختبار مصنّفة يدويًا (إن وُجدت) ----
    if os.path.exists(TEST_PATH):
        test = load(TEST_PATH)
        m = build_model().fit(X, y)
        acc = accuracy_score(test['category'], m.predict(test['norm']))
        print(f'الدقة على مجموعة الاختبار المصنّفة يدويًا ({len(test)} شكوى) = {acc:.1%}\n')
    else:
        print('ملاحظة: لا يوجد test_labeled.csv — أضفه (text,category) لقياس الدقة على شكاوى حقيقية.\n')

    # ---- 3) النموذج النهائي ----
    model = build_model().fit(X, y)
    joblib.dump(model, MODEL_PATH)
    print('تم حفظ النموذج بنجاح:', MODEL_PATH)


try:
    main()
except FileNotFoundError as e:
    print('خطأ: ملف غير موجود:', e)
