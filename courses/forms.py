from django.utils.translation import gettext_lazy as _
from django import forms
from config.validation import plain_label
from .models import Course, LectureNote


class CourseForm(forms.ModelForm):
    def clean_name(self):
        return plain_label(self.cleaned_data["name"])


    class Meta:
        model = Course
        fields = ['name', 'description']

        labels = {
            'name': _('Course Name'),
            'description': _('Description (Optional)'),
        }


class LectureNoteForm(forms.ModelForm):
    def clean_title(self):
        return plain_label(self.cleaned_data["title"])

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

class BulkLectureForm(forms.Form):
    titles = forms.CharField(label=_('Lecture names (one per line)'), widget=forms.Textarea(attrs={'rows': 5}), max_length=8000)

    def clean_titles(self):
        titles = [line.strip() for line in self.cleaned_data['titles'].splitlines() if line.strip()]
        if not titles or len(titles) > 50 or any(len(title) > 150 for title in titles):
            raise forms.ValidationError(_('Enter 1 to 50 lecture names, each at most 150 characters.'))
        return [plain_label(title) for title in titles]
