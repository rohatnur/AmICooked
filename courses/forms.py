from django.utils.translation import gettext_lazy as _
from django import forms
from .models import Course, LectureNote


class CourseForm(forms.ModelForm):

    class Meta:
        model = Course
        fields = ['name', 'description']

        labels = {
            'name': _('Course Name'),
            'description': _('Description (Optional)'),
        }


class LectureNoteForm(forms.ModelForm):
    completed_pages = forms.IntegerField(label=_("Completed Pages"), min_value=0, required=False, initial=0)
    progress = forms.IntegerField(label=_("Progress (%)"), min_value=0, max_value=100, required=False, initial=0)

    def clean(self):
        data = super().clean()
        data["completed_pages"] = data.get("completed_pages") or 0
        data["progress"] = data.get("progress") or 0
        return data


    class Meta:
        model = LectureNote
        fields = [
            'title',
            'page_count',
            'completed_pages',
            'estimated_minutes',
            'progress',
        ]

        labels = {
            'title': _('Lecture Name'),
            'page_count': _('Total Pages (Optional)'),
            'completed_pages': _('Completed Pages'),
            'estimated_minutes': _('Estimated Minutes (Optional)'),
            'progress': _('Progress (%)'),
        }