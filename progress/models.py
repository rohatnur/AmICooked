from django.db import models
from django.conf import settings
from courses.models import LectureNote
from django.core.validators import MinValueValidator, MaxValueValidator

class StudySession(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='study_sessions')
    lecture = models.ForeignKey(LectureNote,on_delete=models.SET_NULL,null=True,blank=True,related_name='sessions')
    course_label = models.CharField(max_length=150)
    lecture_label = models.CharField(max_length=150)
    date = models.DateField()
    units = models.PositiveSmallIntegerField(validators=[MinValueValidator(0),MaxValueValidator(100)])
    pages_studied = models.PositiveIntegerField(null=True, blank=True)
    total_pages_at_study = models.PositiveIntegerField(null=True, blank=True)
    actual_minutes = models.PositiveIntegerField(null=True,blank=True,validators=[MinValueValidator(1)])
    estimated_minutes = models.PositiveIntegerField(null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
