import csv

from django import forms                
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import render, redirect

from .classifier import classify_complaint, detect_priority
from .models import Complaint, Survey, Notification
from django.utils import timezone
from datetime import timedelta


# ---------- دوال مساعدة ----------
def is_admin(user):
    """المدير = superuser أو role == 'admin'."""
    return user.is_superuser or getattr(user, 'role', None) == 'admin'


def csv_response(filename):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


# ---------- نموذج الاستبيان ----------
class SurveyForm(forms.ModelForm):
    class Meta:
        model = Survey
        fields = [
            'q1_procedural',
            'q2_procedural',
            'q3_interactional',
            'q4_system',
            'q5_satisfaction',
        ]
        widgets = {f: forms.Select(attrs={'class': 'form-select'}) for f in fields}


# ---------- الصفحة الرئيسية ----------
def home(request):
    return render(request, 'index.html')


# ---------- الشكاوى ----------
@login_required(login_url='login')
def submit_complaint(request):
    if request.method == 'POST':
        title = (request.POST.get('title') or '').strip()
        content = (request.POST.get('content') or '').strip()
        is_anonymous = request.POST.get('is_anonymous') == 'on'

        if not title or not content:
            return render(request, 'complaints/submit_complaints.html', {
                'error': 'يرجى تعبئة العنوان والتفاصيل',
                'title': title,
                'content': content,
            })

        text = f"{title} {content}"          # التصنيف على النص الأصلي قبل التشفير
        complaint = Complaint(
            title=title,
            content=content,
            is_anonymous=is_anonymous,
            category=classify_complaint(text),
            priority=detect_priority(text),
            status='pending',
        )
        if not is_anonymous:
            complaint.user = request.user
        complaint.save()                     # التشفير يتم داخل save() للمجهولة

        return render(request, 'complaints/success.html', {'is_survey': False})

    return render(request, 'complaints/submit_complaints.html')


@login_required(login_url='login')
def my_complaints(request):
    if is_admin(request.user):
        return redirect('dashboard')

    complaints = Complaint.objects.filter(user=request.user).order_by('-created_at')
    notifications = list(
        Notification.objects.filter(user=request.user, is_read=False).order_by('-created_at')
    )

    response = render(request, 'complaints/my_complaints.html', {
        'complaints': complaints,
        'notifications': notifications,
    })
    # تعليم الإشعارات المعروضة كمقروءة
    Notification.objects.filter(pk__in=[n.pk for n in notifications]).update(is_read=True)
    return response

@login_required(login_url='login')
def dashboard(request):
    if not is_admin(request.user):
        return redirect('my_complaints')

    # ---------------- إعدادات الإشعارات ----------------
    # التنبيه الوحيد: وصول شكوى جديدة لم يطّلع عليها المدير بعد.
    # يختفي التنبيه تلقائيًا عند فتح المدير لقائمة الشكاوى أو لتفاصيل الشكوى.
    DAYS_TO_WARN = 7

    # 1. الشكاوى الجديدة (غير المطّلع عليها)
    new_complaints_count = Complaint.objects.filter(is_seen=False).count()

    # 2. تم إيقاف تنبيه الشكاوى المتأخرة (تبقى المتغيرات فارغة حتى لا يتأثر القالب)
    delayed_complaints_count = 0
    delayed_complaints = []
    # ---------------------------------------------------

    # جلب إحصائيات الأقسام
    top_categories = (
        Complaint.objects.values('category')
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    # تحويل إحصائيات الأقسام إلى قاموس
    categories_dict = {item['category']: item['total'] for item in top_categories}

    return render(request, 'complaints/dashboard.html', {
        'total': Complaint.objects.count(),
        'pending': Complaint.objects.filter(status='pending').count(),
        'in_progress': Complaint.objects.filter(status='in_progress').count(),
        'resolved': Complaint.objects.filter(status='resolved').count(),
        'surveys': Survey.objects.order_by('-created_at')[:10],
        'total_surveys': Survey.objects.count(),
        'top_categories': top_categories,
        'categories_dict': categories_dict,

        # تمرير بيانات الإشعارات الجديدة
        'new_complaints_count': new_complaints_count,
        'delayed_complaints_count': delayed_complaints_count,
        'delayed_complaints': delayed_complaints,
        'days_to_warn': DAYS_TO_WARN,
    })

@login_required(login_url='login')
def complaint_list(request):
    if not is_admin(request.user):
        return redirect('my_complaints')

    complaints = Complaint.objects.all().order_by('-created_at')

    # قراءة القيم من الرابط
    status = request.GET.get('status')
    category = request.GET.get('category')

    # تطبيق الفلترة حسب الحالة
    if status:
        complaints = complaints.filter(status=status)

    # تطبيق الفلترة حسب القسم
    if category:
        complaints = complaints.filter(category=category)

    # تعليم الشكاوى المعروضة كمطّلع عليها (يُخفي تنبيه "شكوى جديدة")
    Complaint.objects.filter(
        pk__in=complaints.filter(is_seen=False).values('pk')
    ).update(is_seen=True)

    return render(request, 'complaints/complaint_list.html', {
        'complaints': complaints
    })


# ---------- تصدير الشكاوى ----------
@login_required(login_url='login')
def export_excel(request):
    if not is_admin(request.user):
        return redirect('my_complaints')
    response = csv_response('complaints_export.csv')
    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'العنوان',
        'النص',
        'التصنيف',
        'الأولوية',
        'الحالة',
        'مجهول؟',
        'تاريخ التقديم',
    ])

    for c in Complaint.objects.all().order_by('-created_at'):
        writer.writerow([
            c.id,
            c.title,
            c.decrypted_content,
            c.category,
            c.get_priority_display(),
            c.get_status_display(),
            'نعم' if c.is_anonymous else 'لا',
            c.created_at.strftime("%Y-%m-%d %H:%M"),
        ])
    return response


# ---------- الاستبيان ----------
@login_required(login_url='login')
def survey(request):
    if request.method == 'POST':
        form = SurveyForm(request.POST)
        if form.is_valid():
            survey_instance = form.save(commit=False) # لا تحفظ فوراً
            survey_instance.user = request.user       # اربط الاستبيان بالمستخدم الحالي
            survey_instance.save()                    # احفظ
            return render(request, 'complaints/success.html', {'is_survey': True})
    else:
        form = SurveyForm()
    return render(request, 'complaints/survey.html', {'form': form})


@login_required(login_url='login')
def export_survey(request):
    if not is_admin(request.user):
        return redirect('my_complaints')

    response = csv_response('survey_results.csv')
    writer = csv.writer(response)
    writer.writerow([
        'ID',
        'سهولة الإجراءات',
        'وقت المعالجة',
        'الاحترام',
        'سرعة النظام',
        'الرضا العام',
        'التاريخ',
    ])

    for s in Survey.objects.all():
        writer.writerow([
            s.id,
            s.get_q1_procedural_display(),
            s.get_q2_procedural_display(),
            s.get_q3_interactional_display(),
            s.get_q4_system_display(),
            s.get_q5_satisfaction_display(),
            s.created_at.strftime("%Y-%m-%d"),
        ])
    return response


# =========================================================
# دوال مساعدة إضافية للواجهات (قراءة فقط - لا تعدّل أي منطق قائم)
# =========================================================

def _is_admin(user):
    return user.is_superuser or getattr(user, 'role', None) == 'admin'


@login_required(login_url='login')
def profile(request):
    """صفحة معلومات الحساب (عرض فقط)."""
    return render(request, 'complaints/profile.html')


@login_required(login_url='login')
def notifications(request):
    """صفحة عرض إشعارات الموظف (عرض فقط دون تغيير حالة القراءة)."""
    if _is_admin(request.user):
        return redirect('dashboard')

    notes = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'complaints/notifications.html', {'notifications': notes})


@login_required(login_url='login')
def complaint_detail(request, pk):
    """صفحة تفاصيل الشكوى مع ضبط الصلاحيات (المدير أو صاحب الشكوى فقط)."""
    from django.shortcuts import get_object_or_404
    from django.http import Http404

    complaint = get_object_or_404(Complaint, pk=pk)
    admin_user = _is_admin(request.user)

    if not admin_user and complaint.user_id != request.user.id:
        raise Http404("غير مصرّح بالوصول إلى هذه الشكوى")

    # فتح المدير للشكوى = اطّلاع عليها (يُخفي تنبيه "شكوى جديدة")
    if admin_user and not complaint.is_seen:
        Complaint.objects.filter(pk=complaint.pk).update(is_seen=True)

    # نص الشكوى المجهولة لا يُعرض في لوحة التحكم حفاظاً على السرية.
    # يبقى متاحاً للمدير من لوحة الإدارة (/admin/) عبر كلمة المرور فقط.
    user_can_view_content = not complaint.is_anonymous

    related = Notification.objects.filter(complaint=complaint)
    if not admin_user:
        related = related.filter(user=request.user)
    related = related.order_by('-created_at')

    return render(request, 'complaints/complaint_detail.html', {
        'complaint': complaint,
        'related_notifications': related,
        'user_can_view_content': user_can_view_content,
    })


@login_required(login_url='login')
def reports(request):
    """صفحة التقارير والتصدير (للمدير فقط)."""
    if not _is_admin(request.user):
        return redirect('my_complaints')
    return render(request, 'complaints/reports.html')


@login_required(login_url='login')
def survey_results(request):
    """صفحة نتائج الاستبيان (للمدير فقط)."""
    if not _is_admin(request.user):
        return redirect('my_complaints')
    return render(request, 'complaints/survey_results.html')
