from django.contrib import admin
from .models import WeeklyAvailability, DateOverride, StudyPlan, PlanTask
admin.site.register(WeeklyAvailability)
admin.site.register(DateOverride)
admin.site.register(StudyPlan)
admin.site.register(PlanTask)
from .models import DailyGoal
admin.site.register(DailyGoal)
