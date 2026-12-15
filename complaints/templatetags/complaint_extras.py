"""وسوم وفلاتر مساعدة للعرض فقط (لا تعدّل أي منطق عمل).

تُستخدم لإحصاءات الواجهات (بطاقات إحصائية) دون الحاجة لتعديل الـ Views القائمة.
"""
from django import template

from complaints.models import Complaint, Survey

register = template.Library()


# --- فلاتر إحصاء حالات الشكاوى لقائمة معيّنة (مثل شكاوى الموظف) ---
@register.filter
def length_pending(complaints):
    return sum(1 for c in complaints if c.status == 'pending')


@register.filter
def length_processing(complaints):
    return sum(1 for c in complaints if c.status == 'in_progress')


@register.filter
def length_resolved(complaints):
    return sum(1 for c in complaints if c.status == 'resolved')


@register.filter
def length_closed(complaints):
    return sum(1 for c in complaints if c.status == 'closed')


# --- وسوم إحصاء عامة للوحة المدير (قراءة فقط) ---
@register.simple_tag
def complaint_count(**filters):
    return Complaint.objects.filter(**filters).count()


@register.simple_tag
def survey_total():
    return Survey.objects.count()


@register.simple_tag
def recent_complaints(limit=5):
    return Complaint.objects.order_by('-created_at')[:int(limit)]


@register.simple_tag
def recent_surveys(limit=10):
    return Survey.objects.order_by('-created_at')[:int(limit)]


@register.simple_tag
def survey_average(question):
    """متوسط إجابة سؤال استبيان (1..5) مع التغيّر عند غياب البيانات."""
    values = Survey.objects.exclude(**{question: None}).values_list(question, flat=True)
    numbers = [int(v) for v in values if v not in (None, '')]
    if not numbers:
        return None
    return round(sum(numbers) / len(numbers), 2)
