from django.db import models
from courses.models import Course, LectureNote

class Exam(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='exams')
    title = models.CharField(max_length=150)
    exam_datetime = models.DateTimeField()
    notes = models.ManyToManyField(LectureNote, blank=True, related_name='exams')
    def __str__(self): return f'{self.course.name} — {self.title}'
