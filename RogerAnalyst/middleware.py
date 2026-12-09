class PermissionsPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        response["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=(), fullscreen=*"
        )

        return response


class KiloMarkerMiddleware:
    """johon marker: every response carries x-kilo: johon."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response["x-kilo"] = "johon"
        return response
