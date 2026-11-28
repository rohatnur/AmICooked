from django import forms
from .models import Course, LectureNote


class CourseForm(forms.ModelForm):

    class Meta:
        model = Course
        fields = ['name', 'description']

        labels = {
            'name': 'Course Name',
            'description': 'Description (Optional)',
        }


class LectureNoteForm(forms.ModelForm):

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
            'title': 'Lecture Name',
            'page_count': 'Total Pages (Optional)',
            'completed_pages': 'Completed Pages',
            'estimated_minutes': 'Estimated Minutes (Optional)',
            'progress': 'Progress (%)',
        }