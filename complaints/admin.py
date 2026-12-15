from django.contrib import admin
from django.db.models import F, Window
from django.db.models.functions import RowNumber
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.html import format_html, escape

from .models import Complaint, Notification
from .classifier import CATEGORY_KEYWORDS, DEFAULT_CATEGORY


class CategoryFilter(admin.SimpleListFilter):
    title = 'حسب التصنيف الآلي'
    parameter_name = 'category'

    def lookups(self, request, model_admin):
        cats = [c for c, _ in CATEGORY_KEYWORDS] + [DEFAULT_CATEGORY]
        return [(c, c) for c in cats]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(category=self.value())
        return queryset


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('row_num', 'id', 'title', 'category', 'priority', 'status', 'is_anonymous')
    list_filter = ('status', 'priority', CategoryFilter, 'is_anonymous')
    search_fields = ('title',)

    # ---- الترقيم المتسلسل ----
    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _row=Window(RowNumber(), order_by=F('id').asc()))

    @admin.display(description='#')
    def row_num(self, obj):
        return obj._row

    # ---- المجهولة فقط: إخفاء النص المشفر وإظهار الزر ----
    def get_exclude(self, request, obj=None):
        if obj and obj.is_anonymous:
            return ('content',)          # غيّر الاسم لاسم حقل النص المشفر في موديلك
        return super().get_exclude(request, obj)

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.is_anonymous:
            return ('reveal_btn',)
        return super().get_readonly_fields(request, obj)

    # ---- زر إظهار الرسالة ----
    @admin.display(description='نص الشكوى')
    def reveal_btn(self, obj):
        if not obj.pk:
            return '-'
        url = reverse('admin:complaint_reveal', args=[obj.pk])
        return format_html('<a class="button" href="{}" target="_blank">إظهار الرسالة</a>', url)

    def get_urls(self):
        return [path('<int:pk>/reveal/',
                     self.admin_site.admin_view(self.reveal),
                     name='complaint_reveal')] + super().get_urls()

    def reveal(self, request, pk):
        obj = get_object_or_404(Complaint, pk=pk)
        out = ''
        if request.method == 'POST':
            if request.user.check_password(request.POST.get('password', '')):
                out = f"<p style='font-size:18px'>{escape(obj.decrypted_content)}</p>"
            else:
                out = "<p style='color:red'>كلمة المرور خاطئة</p>"
        return HttpResponse(f"""<div dir="rtl" style="font-family:sans-serif;padding:30px">
          <form method="post">
            <input type="hidden" name="csrfmiddlewaretoken" value="{get_token(request)}">
            <input type="password" name="password" placeholder="كلمة مرور حسابك">
            <button>عرض</button>
          </form>{out}</div>""")

    def save_model(self, request, obj, form, change):
        if change and 'status' in form.changed_data:
            if obj.user:
                Notification.objects.create(
                    user=obj.user,
                    complaint=obj,
                    message=f"تم تحديث حالة شكواك رقم ({obj.id}) إلى: {obj.get_status_display()}."
                )
        super().save_model(request, obj, form, change)

    class Media:
        css = {
            'all': (
                'https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap',
                'css/admin_custom.css',
            )
        }