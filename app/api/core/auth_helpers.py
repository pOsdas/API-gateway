import random
import string
import secrets
from django.db.models.signals import post_save
from django.dispatch import receiver
from app.api.v1.celery_tasks import send_email_task
from django.contrib.auth import get_user_model

User = get_user_model()


def generate_password(length=12) -> str:
    letters = string.ascii_letters
    digits = string.digits
    symbols = "!@#$%^&*()-_=+[]{};:,.<>?/"

    all_chars = letters + digits + symbols
    password = [
        secrets.choice(letters),
        secrets.choice(digits),
        secrets.choice(symbols),
    ]

    password += [secrets.choice(all_chars) for _ in range(length - 3)]
    secrets.SystemRandom().shuffle(password)

    return "".join(password)


# @receiver(post_save, sender=User)
# def send_credentials_on_create(sender, instance, created, **kwargs):
#     if created:
#         raw_password = generate_password()
#         instance.set_password(raw_password)
#         instance.save(update_fields=['password'])
#
#         send_email_task.delay(
#             subject="Ваш аккаунт создан",
#             message=f"Ваш логин: {instance.email}\nВаш пароль: {raw_password}",
#             recipient=instance.email,
#         )
#
#         instance.email_sent = True
#         instance.profile.save(update_fields=["email_sent"])

