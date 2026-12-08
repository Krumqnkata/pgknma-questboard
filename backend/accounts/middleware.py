"""
Потребител с временна парола (внесен от CSV) не може да прави нищо друго,
докато не си смени паролата. Така временната парола, раздадена на лист,
спира да важи веднага след първия вход.

Страниците се пренасочват към /password/, а API-то отговаря с грешка 403 и
code="password_change" (уеб приложението тогава отваря смяната на паролата).
"""
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse

# Адреси, които са позволени и с временна парола
ALLOWED_PATHS = ("password_change", "terms", "privacy", "manifest", "service_worker", "offline", "favicon",
                 "app-session", "app-password", "app-logout")
ALLOWED_PREFIXES = ("/static/", "/school-logo/", "/api/app/pages/")


class ForcePasswordChangeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and user.must_change_password:
            allowed = {reverse(name) for name in ALLOWED_PATHS}
            if request.path not in allowed and not request.path.startswith(ALLOWED_PREFIXES):
                if request.path.startswith("/api/"):
                    return JsonResponse({"detail": "Първо сменете временната парола.", "code": "password_change"},
                                        status=403)
                return redirect("password_change")
        return self.get_response(request)
