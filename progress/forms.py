from django.utils.translation import gettext_lazy as _
from django import forms
from .models import StudySession
class SessionForm(forms.ModelForm):
    class Meta:
        model=StudySession
        fields=['actual_minutes']
        labels={'actual_minutes':_('Actual minutes')}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.fields['actual_minutes'].required=True
