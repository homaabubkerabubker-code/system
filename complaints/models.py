from django.db import models
from django.conf import settings
from cryptography.fernet import Fernet, InvalidToken


def _cipher():
    return Fernet(settings.FERNET_KEY.encode())


class Complaint(models.Model):
    # ... (كود Complaint كما هو بدون تغيير) ...
    STATUS_CHOICES = (
        ('pending', 'قيد الانتظار'),
        ('in_progress', 'قيد المعالجة'),
        ('resolved', 'تم الحل'),

    )

    PRIORITY_CHOICES = (
        ('low', 'منخفضة'),
        ('medium', 'متوسطة'),
        ('high', 'عالية'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, verbose_name="مقدم الشكوى")
    is_anonymous = models.BooleanField(default=False, verbose_name="شكوى مجهولة الهوية")

    title = models.CharField(max_length=200, verbose_name="عنوان الشكوى")
    content = models.TextField(verbose_name="نص الشكوى")

    category = models.CharField(max_length=100, blank=True, null=True, verbose_name="التصنيف الآلي")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium', verbose_name="الأولوية")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="الحالة")

    # جديد: هل اطّلع المدير على الشكوى؟ (يُستخدم لتنبيه "شكوى جديدة" فقط)
    is_seen = models.BooleanField(default=False, verbose_name="اطّلع عليها المدير")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ التقديم")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="آخر تحديث")

    def save(self, *args, **kwargs):
        if self.is_anonymous and self.content:
            try:
                _cipher().decrypt(self.content.encode())
            except InvalidToken:
                self.content = _cipher().encrypt(self.content.encode()).decode()
        super().save(*args, **kwargs)

    @property
    def decrypted_content(self):
        if not self.content:
            return ""
        try:
            return _cipher().decrypt(self.content.encode()).decode()
        except InvalidToken:
            return self.content

    def str(self):
        return f"شكوى #{self.id} - {self.title}"


class Survey(models.Model):
    SCALE_CHOICES = (
        ('5', 'موافق بشدة'),
        ('4', 'موافق'),
        ('3', 'محايد'),
        ('2', 'غير موافق'),
        ('1', 'غير موافق بشدة'),
    )

    # ✅ التعديل هنا: ForeignKey يسمح للمستخدم بتعبئة الاستبيان أكثر من مرة
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name="الموظف",
        related_name="system_surveys" # استخدمنا الجمع لأنه قد يكون هناك أكثر من استبيان
    )

    q1_procedural = models.CharField(max_length=1, choices=SCALE_CHOICES, verbose_name="1. إجراءات تقديم الشكوى كانت واضحة وسهلة.")
    q2_procedural = models.CharField(max_length=1, choices=SCALE_CHOICES, verbose_name="2. تمت معالجة شكواي في وقت معقول.")
    q3_interactional = models.CharField(max_length=1, choices=SCALE_CHOICES, verbose_name="3. تم التعامل معي باحترام واهتمام من قبل الإدارة.")
    q4_system = models.CharField(max_length=1, choices=SCALE_CHOICES, verbose_name="4. النظام الجديد أسرع وأفضل من الطرق التقليدية.")
    q5_satisfaction = models.CharField(max_length=1, choices=SCALE_CHOICES, verbose_name="5. بشكل عام، أنا راضٍ عن تجربة استخدام النظام.")

    created_at = models.DateTimeField(auto_now_add=True)

    def str(self):
        return f"استبيان #{self.id} - {self.user.username}"


class Notification(models.Model):
    # ... (كود Notification كما هو بدون تغيير) ...
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="المستخدم")
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, verbose_name="الشكوى")
    message = models.CharField(max_length=255, verbose_name="نص الإشعار")
    is_read = models.BooleanField(default=False, verbose_name="تمت القراءة")
    created_at = models.DateTimeField(auto_now_add=True)

    def str(self):
        return f"إشعار لـ {self.user.username} - {self.message}"
