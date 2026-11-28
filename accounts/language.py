from django.conf import settings
from django.utils import translation
from .models import Profile
class SavedLanguageMiddleware:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,request):
        if request.user.is_authenticated:
            lang=Profile.objects.filter(user=request.user).values_list('preferred_language',flat=True).first()
            if lang:
                translation.activate(lang); request.LANGUAGE_CODE=lang
        return self.get_response(request)
