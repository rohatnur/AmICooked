"""Send Django's plain-text transactional emails through Brevo over HTTPS."""
import json
from config.safety import log_failure
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.core.exceptions import ImproperlyConfigured


class BrevoEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages or []:
            if not message.recipients():
                continue
            try:
                if not settings.BREVO_API_KEY or not settings.BREVO_SENDER_EMAIL:
                    raise ImproperlyConfigured('Brevo sender or API key is missing.')
                if message.cc or message.bcc or message.attachments or getattr(message, 'alternatives', []):
                    raise ValueError('This backend supports plain-text transactional emails only.')
                payload = {
                    'sender': {'name': 'AmICooked', 'email': settings.BREVO_SENDER_EMAIL},
                    'to': [{'email': address} for address in message.to],
                    'subject': message.subject,
                    'textContent': message.body,
                }
                request = Request(
                    'https://api.brevo.com/v3/smtp/email',
                    data=json.dumps(payload).encode('utf-8'),
                    headers={'api-key': settings.BREVO_API_KEY,
                             'Content-Type': 'application/json', 'Accept': 'application/json'},
                    method='POST',
                )
                with urlopen(request, timeout=10) as response:
                    if response.status != 201:
                        raise RuntimeError('Brevo did not accept the email.')
                sent += 1
            except HTTPError as exc:
                log_failure("brevo_delivery", exc)
                # Do not log the request, API key, recipient or reset link.
                if not self.fail_silently:
                    raise RuntimeError(f'Brevo email request failed (HTTP {exc.code}).') from None
            except (URLError, TimeoutError, OSError) as exc:
                log_failure("brevo_connection", exc)
                if not self.fail_silently:
                    raise RuntimeError('Brevo email connection failed.') from None
            except (ImproperlyConfigured, ValueError, RuntimeError) as exc:
                log_failure("brevo_delivery", exc)
                if not self.fail_silently:
                    raise
        return sent
