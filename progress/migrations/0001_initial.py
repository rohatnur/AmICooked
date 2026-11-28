from django.db import migrations,models
from django.conf import settings
import django.db.models.deletion
import django.core.validators
class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL),('courses','0002_lecturenote_completed_pages')]
    operations=[migrations.CreateModel(name='StudySession',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='study_sessions',to=settings.AUTH_USER_MODEL)),('lecture',models.ForeignKey(on_delete=django.db.models.deletion.SET_NULL,null=True,blank=True,related_name='sessions',to='courses.lecturenote')),('course_label',models.CharField(max_length=150)),('lecture_label',models.CharField(max_length=150)),('date',models.DateField()),('units',models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1),django.core.validators.MaxValueValidator(100)])),('actual_minutes',models.PositiveIntegerField(null=True,blank=True,validators=[django.core.validators.MinValueValidator(1)])),('estimated_minutes',models.PositiveIntegerField(null=True,blank=True)),('created_at',models.DateTimeField(auto_now_add=True))])]
