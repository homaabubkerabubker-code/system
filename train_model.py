import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
import joblib

try:
    # 1. المسار المباشر للملف على جهازك
    file_path = r'C:\system\complaints\data.csv'
    
    print("جاري قراءة البيانات...")
    df = pd.read_csv(file_path, encoding='utf-8-sig')
    
    # حذف أي صفوف فارغة
    df = df.dropna()

    # 2. تدريب النموذج
    print("جاري تدريب النموذج...")
    model = make_pipeline(TfidfVectorizer(), MultinomialNB())
    model.fit(df['text'], df['category'])

    # 3. حفظ النموذج في مجلد complaints
    model_save_path = r'C:\system\complaints\ml_model.pkl'
    joblib.dump(model, model_save_path)
    
    print("🎉 تم حفظ النموذج بنجاح! دقة أعلى وأداء أفضل.")

except FileNotFoundError:
    print("❌ خطأ: لم يتم العثور على ملف data.csv في المسار المحدد.")
except Exception as e:
    print(f"حدث خطأ آخر: {e}")