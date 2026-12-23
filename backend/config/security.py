"""En-têtes de sécurité complémentaires (CSP) pour la production."""


class CSPMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.conf import settings

        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", settings.CSP_DEFAULT)
        return response
