from django.db import migrations, models
from django.core.validators import MinValueValidator, MaxValueValidator

class Migration(migrations.Migration):
    dependencies = [('progress', '0001_initial')]
    operations = [
        migrations.AddField(model_name='studysession', name='pages_studied', field=models.PositiveIntegerField(null=True, blank=True)),
        migrations.AddField(model_name='studysession', name='total_pages_at_study', field=models.PositiveIntegerField(null=True, blank=True)),
        migrations.AlterField(model_name='studysession', name='units', field=models.PositiveSmallIntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])),
    ]
