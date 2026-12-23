import json
import os
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from email.utils import parseaddr

from django.core.mail.backends.base import BaseEmailBackend


class BrevoEmailBackend(BaseEmailBackend):

    def send_messages(self, email_messages):
        sent_count = 0

        for message in email_messages:
            if not message.recipients():
                continue

            try:
                api_key = os.environ["BREVO_API_KEY"]
                sender_email = os.environ["BREVO_SENDER_EMAIL"]

                sender_name = os.getenv(
                    "BREVO_SENDER_NAME", "CivicAI"
                )

                if message.attachments:
                    raise ValueError(
                        "Email attachments are not supported"
                    )

                def addresses(items):
                    return [
                        {"email": parseaddr(item)[1]}
                        for item in items
                    ]

                payload = {
                    "sender": {
                        "name": sender_name,
                        "email": sender_email
                    },
                    "to": addresses(message.to),
                    "subject": message.subject,
                    "textContent": message.body
                }

                if message.cc:
                    payload["cc"] = addresses(message.cc)

                if message.bcc:
                    payload["bcc"] = addresses(message.bcc)

                request = Request(
                    "https://api.brevo.com/v3/smtp/email",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "api-key": api_key,
                        "accept": "application/json",
                        "content-type": "application/json"
                    },
                    method="POST"
                )

                with urlopen(request, timeout=15) as response:
                    if 200 <= response.status < 300:
                        sent_count += 1
                    else:
                        raise RuntimeError("Email API failed")

            except HTTPError as error:
                if not self.fail_silently:
                    raise RuntimeError(
                        f"Brevo API returned HTTP {error.code}"
                    ) from None

            except (URLError, TimeoutError, KeyError, ValueError):
                if not self.fail_silently:
                    raise RuntimeError(
                        "Brevo email delivery failed"
                    ) from None

        return sent_count