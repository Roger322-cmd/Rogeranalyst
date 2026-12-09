# johon marker module (kilo)
from django.http import HttpResponse

JOHON_MARKER = "johon"


class JohonHeaderMiddleware:
    """Add x-kilo: johon to every response."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        try:
            response["x-kilo"] = JOHON_MARKER
        except Exception:
            pass
        return response


def johon_view(request):
    resp = HttpResponse("johon", content_type="text/plain")
    resp["x-kilo"] = JOHON_MARKER
    return resp
