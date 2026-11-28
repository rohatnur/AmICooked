from django.utils.translation import gettext_lazy as _
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone


class Course(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='courses'
    )

    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class LectureNote(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='lecture_notes'
    )

    title = models.CharField(max_length=150)

    page_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)]
    )

    completed_pages = models.PositiveIntegerField(
        default=0
    )

    estimated_minutes = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)]
    )

    progress = models.PositiveIntegerField(
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()

        if self.page_count is not None:
            if self.completed_pages is not None and self.completed_pages > self.page_count:
                raise ValidationError({
                    'completed_pages':
                    _('Completed pages cannot exceed total pages.')
                })
        elif self.completed_pages not in (None, 0):
            raise ValidationError({
                'completed_pages':
                _('Enter the total page count first.')
            })

    def save(self, *args, **kwargs):
        if self.page_count:
            self.progress = (
                self.completed_pages * 100
            ) // self.page_count

        if self.progress == 100 and self.completed_at is None:
            self.completed_at = timezone.now()
        elif self.progress < 100:
            self.completed_at = None
        self.full_clean()
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"progress", "completed_at", "updated_at"}
        super().save(*args, **kwargs)