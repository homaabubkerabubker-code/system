from django.shortcuts import render, redirect
from .models import Complaint, Survey, Notification
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django import forms
from django.db.models import Count
import csv

# استيراد دوال الذكاء الاصطناعي من الملف المنفصل
from .classifier import classify_complaint, detect_priority

# --- إعداد نموذج الاستبيان ---
class SurveyForm(forms.ModelForm):
    class Meta:
        model = Survey
        fields = ['q1_procedural', 'q2_procedural', 'q3_interactional', 'q4_system', 'q5_satisfaction']
        widgets = {
            'q1_procedural': forms.Select(attrs={'class': 'form-select'}),
            'q2_procedural': forms.Select(attrs={'class': 'form-select'}),
            'q3_interactional': forms.Select(attrs={'class': 'form-select'}),
            'q4_system': forms.Select(attrs={'class': 'form-select'}),
            'q5_satisfaction': forms.Select(attrs={'class': 'form-select'}),
        }

# --- دوال الشكاوى ---

@login_required(login_url='login')
def submit_complaint(request):
    if request.method == 'POST':
        title = (request.POST.get('title') or '').strip()
        content = (request.POST.get('content') or '').strip()
        is_anonymous = request.POST.get('is_anonymous') == 'on'

        if not title or not content:
            return render(request, 'complaints/submit_complaints.html',
                          {'error': 'يرجى تعبئة العنوان والتفاصيل'})

        text = f"{title} {content}"
        complaint = Complaint(
            title=title,
            content=content,
            is_anonymous=is_anonymous,
            category=classify_complaint(text),
            priority=detect_priority(text),
            status='pending' 
        )
        if not is_anonymous:
            complaint.user = request.user
        complaint.save()

        # هذا السطر يعمل فقط عند إرسال الشكوى بنجاح
        return render(request, 'complaints/success.html', {'is_survey': False})

    # هذا السطر يعمل عند فتح الصفحة (GET) لكي يعرض النموذج
    return render(request, 'complaints/submit_complaints.html')


@login_required(login_url='login')
def my_complaints(request):
    if request.user.is_superuser or request.user.role == 'admin':
        return redirect('dashboard')
        
    complaints = Complaint.objects.filter(user=request.user).order_by('-created_at')
    
    # جلب الإشعارات غير المقروءة لهذا الموظف
    notifications = Notification.objects.filter(user=request.user, is_read=False).order_by('-created_at')
    
    return render(request, 'complaints/my_complaints.html', {
        'complaints': complaints,
        'notifications': notifications
    })


@login_required(login_url='login')
def dashboard(request):
    if not request.user.is_superuser and request.user.role != 'admin':
        return redirect('my_complaints')
        
    # إحصائيات الشكاوى
    total = Complaint.objects.count()
    pending = Complaint.objects.filter(status='pending').count()
    resolved = Complaint.objects.filter(status='resolved').count()
    
    # إحصائيات الاستبيان (جديد)
    surveys = Survey.objects.all().order_by('-created_at')[:10] # آخر 10 تقييمات
    total_surveys = Survey.objects.count() # إجمالي التقييمات
    top_categories = Complaint.objects.values('category').annotate(total=Count('category')).order_by('-total')
    return render(request, 'complaints/dashboard.html', {
        'total': total, 
        'pending': pending, 
        'resolved': resolved,
        'surveys': surveys,
        'total_surveys': total_surveys,
        'top_categories': top_categories,
    })


@login_required(login_url='login')
def export_excel(request):
    if not request.user.is_superuser and request.user.role != 'admin':
        return redirect('my_complaints')

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="complaints_export.csv"'

    writer = csv.writer(response)
    writer.writerow(['ID', 'العنوان', 'النص', 'التصنيف', 'الأولوية', 'الحالة', 'مجهول؟', 'تاريخ التقديم'])

    complaints = Complaint.objects.all().order_by('-created_at')
    
    for complaint in complaints:
        writer.writerow([
            complaint.id,
            complaint.title,
            complaint.decrypted_content,
            complaint.category,
            complaint.get_priority_display(),
            complaint.get_status_display(),
            'نعم' if complaint.is_anonymous else 'لا',
            complaint.created_at.strftime("%Y-%m-%d %H:%M")
        ])
    return response
    # --- دالة الصفحة الرئيسية ---
def home(request):    
    # توجيه لصفحة index.html الموجودة في المجلد الرئيسي للقوالب
    return render(request, 'index.html') 


# --- دوال الاستبيان ---
@login_required(login_url='login')
def survey(request):
    if request.method == 'POST':
        form = SurveyForm(request.POST)
        if form.is_valid():
            form.save()
            return render(request, 'complaints/success.html', {'is_survey': True})
    else:
        form = SurveyForm()
    return render(request, 'complaints/survey.html', {'form': form})


@login_required(login_url='login')
def export_survey(request):
    if not request.user.is_superuser and request.user.role != 'admin':
        return redirect('my_complaints')

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="survey_results.csv"'
    writer = csv.writer(response)
    
    writer.writerow(['ID', 'سهولة الإجراءات', 'وقت المعالجة', 'الاحترام', 'سرعة النظام', 'الرضا العام', 'التاريخ'])
    surveys = Survey.objects.all()
    
    for s in surveys:
        writer.writerow([
            s.id, 
            s.get_q1_procedural_display(), 
            s.get_q2_procedural_display(), 
            s.get_q3_interactional_display(), 
            s.get_q4_system_display(), 
            s.get_q5_satisfaction_display(), 
            s.created_at.strftime("%Y-%m-%d")
        ])
    return response