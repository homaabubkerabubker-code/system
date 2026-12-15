from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import ValidationError


def is_manager(user):
    """المدير = superuser أو role == 'admin'."""
    return user.is_superuser or getattr(user, 'role', None) == 'admin'


class PortalAuthenticationForm(AuthenticationForm):
    """نموذج دخول مرتبط ببوابة محددة (الموظف / المدير)."""

    error_messages = {
        'invalid_login': 'اسم المستخدم أو كلمة المرور غير صحيحة. يرجى المحاولة مرة أخرى.',
        'inactive': 'هذا الحساب غير مُفعّل.',
    }

    def __init__(self, *args, portal=None, **kwargs):
        self.portal = portal
        super().__init__(*args, **kwargs)

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)

        if self.portal == 'manager' and not is_manager(user):
            raise ValidationError(
                'هذه البوابة مخصّصة للمدير فقط. يُرجى تسجيل الدخول من بوابة الموظف.',
                code='portal_mismatch',
            )

        if self.portal == 'employee' and is_manager(user):
            raise ValidationError(
                'هذه البوابة مخصّصة للموظفين فقط. يُرجى تسجيل الدخول من بوابة المدير.',
                code='portal_mismatch',
            )


class PortalLoginView(LoginView):
    """تسجيل الدخول من بوابة محددة مع التحقق من مطابقة دور المستخدم للبوابة."""

    template_name = 'registration/login.html'
    form_class = PortalAuthenticationForm
    portal = None  # 'employee' أو 'manager'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['portal'] = self.portal
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['portal'] = self.portal
        return context
