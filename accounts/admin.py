from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

class CustomUserAdmin(UserAdmin):
    # هذا الجزء الخاص بشاشة "التعديل" (التي جربتها)
    fieldsets = UserAdmin.fieldsets + (
        ('معلومات إضافية', {'fields': ('role', 'department')}),
    )
    # هذا الجزء الجديد الخاص بشاشة "الإضافة"
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('معلومات إضافية', {'fields': ('role', 'department')}),
    )
    list_display = ('username', 'email', 'role', 'department', 'is_staff')

admin.site.register(User, CustomUserAdmin)