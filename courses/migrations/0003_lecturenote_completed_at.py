from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('courses','0002_lecturenote_completed_pages')]
    operations=[migrations.AddField(model_name='lecturenote',name='completed_at',field=models.DateTimeField(null=True,blank=True))]
