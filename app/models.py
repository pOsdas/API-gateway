from cryptography.fernet import Fernet
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.postgres.fields import ArrayField
from solo.models import SingletonModel
from dotenv import load_dotenv
import os

load_dotenv(encoding="utf-8")
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")

fernet = Fernet(ENCRYPTION_KEY)


class Model(models.Model):
    id: int | None


class User(AbstractUser):
    id: int | None
    companies = models.ManyToManyField("Company", verbose_name="Компании", related_name="users")
    phone = models.CharField(max_length=11, blank=True, null=True)
    email = models.EmailField(unique=True, blank=True, null=True)
    email_sent = models.BooleanField(default=False, editable=False)
    photo = models.ImageField(upload_to="users_photos/", blank=True, null=True)
    middle_name = models.CharField(max_length=150, verbose_name="Отчество", blank=True, null=True)

    ROLE_CHOICES = [
        ('administrator', 'Администратор'),
        ('employee', 'Сотрудник'),
    ]
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        blank=False,
        null=True,
        default=None
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"


class Company(Model):
    name = models.CharField("Название", max_length=255)
    bitrix_id = models.IntegerField("ID в Битрикс", null=False, blank=False)
    selex = models.BooleanField(default=False)
    systems = ArrayField(models.CharField(max_length=50), blank=True, default=list)

    SYSTEMS_CHOICES = [
        "AFI", "Delpro", "Dairy Comp", "DairyPlan", "Дашуля",
        "Молоко 2.0", "ARKA", "М-комплекс", "Musoft", "Другие"
    ]

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id}, name={self.name})"

    class Meta:
        verbose_name = "Компания"
        verbose_name_plural = "Компании"


class Token(Model):
    _refresh_token = models.CharField(db_column="refresh_token")
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def refresh_token(self) -> str:
        return fernet.decrypt(self._refresh_token.encode()).decode()

    @refresh_token.setter
    def refresh_token(self, value: str) -> None:
        self._refresh_token = fernet.encrypt(value.encode()).decode()


class SocialNetworks(SingletonModel):
    vk = models.URLField("VK", blank=True, null=True)
    telegram = models.URLField("Telegram", blank=True, null=True)
    youtube = models.URLField("YouTube", blank=True, null=True)

    def __str__(self):
        return "Социальные сети сайта"

    class Meta:
        verbose_name = "Социальные сети"
