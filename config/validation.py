"""Shared plain-text label validation for user-entered academic data."""
from django import forms
from django.utils.html import strip_tags
from django.utils.translation import get_language


def plain_label(value):
    value = value.strip()
    if not value or strip_tags(value) != value or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise forms.ValidationError("HTML etiketi veya kontrol karakteri içermeyen bir ad gir." if get_language() == "tr" else "Use a plain-text name without HTML tags or control characters.")
    return value
