from django.contrib.auth.middleware import LoginRequiredMiddleware
from django.http import JsonResponse

from .texts import t


class LoginMiddleware(LoginRequiredMiddleware):
    """Every page needs a login. The API answers 401 instead of sending the login page."""

    def handle_no_permission(self, request, view_func):
        if request.path.startswith("/api/"):
            return JsonResponse({"error": t("Please log in again.")}, status=401)
        return super().handle_no_permission(request, view_func)
