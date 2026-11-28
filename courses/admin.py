from django.contrib import admin
from .models import Course, LectureNote


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    search_fields = ('name', 'user__username')
    list_filter = ('created_at',)


@admin.register(LectureNote)
class LectureNoteAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'course',
        'page_count',
        'completed_pages',
        'estimated_minutes',
        'progress'
    )

    search_fields = ('title', 'course__name')
    list_filter = ('course', 'progress')