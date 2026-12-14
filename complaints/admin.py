from django.contrib import admin
from .models import Complaint, Notification

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'get_content', 'category', 'priority', 'status', 'is_anonymous', 'created_at')
    list_filter = ('status', 'priority', 'category', 'is_anonymous')
    search_fields = ('title',)

    def get_content(self, obj):
        return obj.decrypted_content
    get_content.short_description = 'نص الشكوى'

    def save_model(self, request, obj, form, change):
        # إذا كان المدير يقوم بتعديل الشكوى وتغيير حالتها
        if change and 'status' in form.changed_data:
            # إذا كانت الشكوى ليست مجهولة (لها مستخدم)
            if obj.user:
                status_display = obj.get_status_display()
                # إنشاء إشعار جديد للموظف
                Notification.objects.create(
                    user=obj.user,
                    complaint=obj,
                    message=f"تم تحديث حالة شكواك رقم ({obj.id}) إلى: {status_display}."
                )
        super().save_model(request, obj, form, change)

    class Media:
        css = {
            'all': (
                'https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap',
                'css/admin_custom.css',
            )
        }