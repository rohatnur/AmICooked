from django.db import migrations, models
from django.conf import settings
import django.db.models.deletion
import django.core.validators

class Migration(migrations.Migration):
    initial = True
    dependencies = [('courses','0002_lecturenote_completed_pages')]
    operations = [
        migrations.CreateModel(name='Exam',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('course',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='exams',to='courses.course')),('title',models.CharField(max_length=150)),('exam_datetime',models.DateTimeField()),('notes',models.ManyToManyField(blank=True,related_name='exams',to='courses.lecturenote'))]),
    ]
