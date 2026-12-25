from django.db import models
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from courses.models import LectureNote, Course

class WeeklyAvailability(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    weekday = models.PositiveSmallIntegerField(validators=[MaxValueValidator(6)])
    capacity = models.PositiveSmallIntegerField(default=2, validators=[MaxValueValidator(30)])
    minutes = models.PositiveIntegerField(null=True, blank=True, validators=[MaxValueValidator(1440)])
    class Meta:
        unique_together = ('user','weekday')
        constraints = [
            models.CheckConstraint(condition=models.Q(weekday__lte=6, capacity__lte=30), name="weekly_capacity_valid"),
            models.CheckConstraint(condition=models.Q(minutes__isnull=True) | models.Q(minutes__lte=1440), name="weekly_minutes_valid"),
        ]

class DateOverride(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    date = models.DateField()
    capacity = models.PositiveSmallIntegerField(validators=[MaxValueValidator(30)])
    minutes = models.PositiveIntegerField(null=True, blank=True, validators=[MaxValueValidator(1440)])
    class Meta:
        unique_together = ('user','date')
        constraints = [
            models.CheckConstraint(condition=models.Q(capacity__lte=30), name="override_capacity_valid"),
            models.CheckConstraint(condition=models.Q(minutes__isnull=True) | models.Q(minutes__lte=1440), name="override_minutes_valid"),
        ]

class StudyPlan(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=True)
    snapshot = models.JSONField(default=dict)
    priority = models.ForeignKey(Course,on_delete=models.SET_NULL,null=True,blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['user'],condition=models.Q(active=True),name='one_active_study_plan')]

class PlanTask(models.Model):
    plan = models.ForeignKey(StudyPlan, on_delete=models.CASCADE, related_name='tasks')
    lecture = models.ForeignKey(LectureNote, on_delete=models.SET_NULL, null=True, blank=True)
    course_label = models.CharField(max_length=150,default='')
    lecture_label = models.CharField(max_length=150,default='')
    date = models.DateField()
    target_progress = models.PositiveSmallIntegerField(validators=[MinValueValidator(1),MaxValueValidator(100)])
    units = models.PositiveSmallIntegerField(validators=[MinValueValidator(1),MaxValueValidator(100)])
    estimated_minutes = models.PositiveIntegerField(null=True,blank=True)
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

class DailyGoal(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    date = models.DateField()
    units = models.PositiveIntegerField(default=0)
    class Meta:
        unique_together=('user','date')
