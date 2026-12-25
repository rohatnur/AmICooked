from django import template

register = template.Library()


@register.filter
def masked_email(value):
    """Mask the account email in the navbar, including the domain label."""
    address = str(value or "")
    local, separator, domain = address.partition("@")
    if not separator or not local or not domain:
        return "•••" if address else ""
    return f"{local[0]}•••@{domain[0]}•••"
