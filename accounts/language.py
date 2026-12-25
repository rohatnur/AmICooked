from django.utils import translation
from django.db import DatabaseError
from config.safety import failure_response, log_failure
from .models import Profile

class SavedLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            if request.user.is_authenticated:
                lang = Profile.objects.filter(user=request.user).values_list("preferred_language", flat=True).first()
                if lang:
                    translation.activate(lang)
                    request.LANGUAGE_CODE = lang
        except DatabaseError as exc:
            log_failure("saved_language", exc)
            return failure_response(503)
        return self.get_response(request)
