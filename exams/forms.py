from django.utils.translation import gettext_lazy as _
from django import forms
from config.validation import plain_label
from django.utils import timezone
from .models import Exam
from courses.models import Course, LectureNote
class CourseNoteCheckbox(forms.CheckboxSelectMultiple):
    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        if hasattr(value, 'instance'):
            option['attrs']['data-course'] = str(value.instance.course_id)
        return option

class ExamForm(forms.ModelForm):
    def clean_title(self):
        return plain_label(self.cleaned_data["title"])
    class Meta:
        model=Exam
        fields=['course','title','exam_datetime','notes']
        labels={'course':_('Course'),'title':_('Title'),'exam_datetime':_('Exam date and time'),'notes':_('Selected notes')}
        widgets={'exam_datetime':forms.DateTimeInput(format='%Y-%m-%dT%H:%M',attrs={'type':'datetime-local'}),'notes':CourseNoteCheckbox}
    def __init__(self,*args,user,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['course'].queryset=Course.objects.filter(user=user)
        self.fields['notes'].queryset=LectureNote.objects.filter(course__user=user).select_related('course')
        self.fields['notes'].label_from_instance=lambda note: f'{note.course.name} — {note.title}'
        self.fields['notes'].help_text=_('Leave empty to include all notes in the selected course.')
        self.fields['exam_datetime'].input_formats=['%Y-%m-%dT%H:%M']
    def clean(self):
        data=super().clean(); course=data.get('course'); notes=data.get('notes')
        if course and notes is not None and notes.exclude(course=course).exists(): self.add_error('notes',_('Choose notes from this course only.'))
        dt=data.get('exam_datetime')
        if dt and dt<=timezone.now(): self.add_error('exam_datetime',_('Choose a future date.'))
        return data
