from django.http import HttpResponseForbidden
from django.urls import reverse

SAFE_METHODS = ("GET", "HEAD", "OPTIONS")


class DemoReadOnlyMiddleware:
    """Demo hesaplarının görüntüleme dışındaki isteklerini reddeder."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        exempt_paths = {reverse("login"), reverse("logout")}
        user = getattr(request, "user", None)
        if (
            user is not None
            and user.is_authenticated
            and user.is_demo
            and request.method not in SAFE_METHODS
            and request.path not in exempt_paths
        ):
            return HttpResponseForbidden("Demo hesabı: salt okunur. Bu işlem yapılamaz.")
        return self.get_response(request)
