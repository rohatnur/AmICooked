from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from .models import DateOverride
DAYS=[_('Monday'),_('Tuesday'),_('Wednesday'),_('Thursday'),_('Friday'),_('Saturday'),_('Sunday')]
class WeeklyForm(forms.Form):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for i,day in enumerate(DAYS):
            self.fields[f'day{i}']=forms.IntegerField(label=day,min_value=0,max_value=30,initial=2)
            self.fields[f'minutes{i}']=forms.IntegerField(label=_('Optional minutes'),required=False,min_value=0,max_value=1440)
class OverrideForm(forms.ModelForm):
    class Meta:
        model=DateOverride
        fields=['date','capacity','minutes']
        widgets={'date':forms.DateInput(attrs={'type':'date'})}
        labels={'capacity':_('Lecture capacity'),'minutes':_('Optional minutes')}
    def clean_date(self):
        date=self.cleaned_data['date']
        if date<timezone.localdate(): raise forms.ValidationError(_('Choose today or a future date.'))
        return date
