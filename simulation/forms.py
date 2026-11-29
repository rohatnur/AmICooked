from django import forms
from courses.models import Course
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from planner.forms import DAYS
class ScenarioForm(forms.Form):
    extra=forms.IntegerField(min_value=-30,max_value=30,initial=0,label=_('Extra or fewer notes per study day'))
    priority=forms.ModelChoiceField(queryset=Course.objects.none(),required=False,label=_('Preferred course'))
    special_date=forms.DateField(required=False,widget=forms.DateInput(attrs={'type':'date'}),label=_('Try a special date'))
    special_capacity=forms.IntegerField(required=False,min_value=0,max_value=30,label=_('Capacity on special date (0 = day off)'))
    extra_minutes=forms.IntegerField(required=False,min_value=-1440,max_value=1440,initial=0,label=_("Extra or fewer minutes per study day (existing time limits only)"))
    def __init__(self,*args,user,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['priority'].queryset=Course.objects.filter(user=user)
        for i,day in enumerate(DAYS): self.fields[f'day{i}']=forms.IntegerField(required=False,min_value=0,max_value=30,label=day)
    def clean(self):
        d=super().clean(); day=d.get('special_date'); cap=d.get('special_capacity')
        if (day is None)!=(cap is None): raise forms.ValidationError(_('Enter both special date and capacity.'))
        if day and not 0<=(day-timezone.localdate()).days<14: raise forms.ValidationError(_('Choose a date within the next 14 days.'))
        return d
class HistoricalForm(forms.Form):
    extra=forms.IntegerField(min_value=-30,max_value=30,initial=1,label=_('Extra or fewer notes per study day'))
