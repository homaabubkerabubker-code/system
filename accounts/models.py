from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    ROLE_CHOICES = (
        ('employee', 'موظف'),
        ('admin', 'مدير'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='employee', verbose_name="الدور")
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name="القسم")

    def str(self):
        return f"{self.username} - {self.get_role_display()}"
        
