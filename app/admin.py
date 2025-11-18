from django.contrib import admin, messages
from django import forms
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm
from django.utils.html import format_html
from solo.admin import SingletonModelAdmin
import secrets

from .models import User, Company, SocialNetworks
from app.api.core import generate_password
from app.api.v1.celery_tasks import send_email_task

from app.redis_client import redis_client


class CustomUserCreationForm(UserCreationForm):
    """
    Позволяет оставить поля password1/password2 пустыми в add_view админки.
    Если пароли указаны - проверяем совпадение. Если не указаны - это ок
    """
    password1 = forms.CharField(label="Пароль", required=False, widget=forms.PasswordInput)
    password2 = forms.CharField(label="Подтвердите пароль", required=False, widget=forms.PasswordInput)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name")

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        # Если админ заполнил хотя бы одно поле пароля — оба должны быть и совпадать
        if p1 or p2:
            if not p1 or not p2:
                raise forms.ValidationError("Оба поля пароля должны быть заполнены.")
            if p1 != p2:
                raise forms.ValidationError("Пароли не совпадают.")
        return cleaned


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form = CustomUserCreationForm

    fieldsets = (
        (None, {'fields': ('username', 'password', 'companies', 'role', 'email', 'phone', 'photo')}),
        ('Персональные данные', {
            'fields': ('first_name', 'last_name', 'middle_name'),
            'classes': ('collapse',),
        })
    )

    add_fieldsets = (
        (None, {'fields': ('username', 'password1', 'password2', 'companies', 'role', 'email', 'phone', 'photo'),
                'description': (
                    "Если вы оставите поля пароля пустыми, система автоматически "
                    "сгенерирует безопасный пароль и отправит его на почту пользователю. "
                    "Если вы укажете пароль вручную, именно он будет установлен и отправлен."
                ),
                }),
        ('Персональные данные', {
            'fields': ('first_name', 'last_name', 'middle_name'),
            'classes': ('collapse',),
        }),
    )

    list_display = (
        'username', 'first_name', 'last_name', 'middle_name', 'role', 'email',
        'email_sent', 'phone', 'photo_preview'
    )
    filter_horizontal = ('companies',)

    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" width="50" height="50" />', obj.photo.url)
        return "-"

    photo_preview.short_description = 'Фото'

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields['first_name'].required = True
        form.base_fields['last_name'].required = True
        form.base_fields['middle_name'].required = True
        return form

    # Отправка письма при сохранении
    def save_model(self, request, obj, form, change):
        if not change:  # создаётся новый пользователь
            raw_password = form.cleaned_data.get("password1")
            if not raw_password:
                raw_password = generate_password()

            obj.set_unusable_password()
            super().save_model(request, obj, form, change)

            token = secrets.token_urlsafe(8)
            tmp_key = f"user_password_tmp:{obj.id}:{token}"
            redis_client.set(tmp_key, raw_password, ex=300)
            send_email_task.apply_async(
                kwargs=dict(
                    email_type="creation",
                    subject="Ваш личный кабинет успешно создан",
                    username=obj.username,
                    recipient=obj.email,
                    user_id=obj.id,
                    raw_password_link=tmp_key
                )
            )
        else:
            super().save_model(request, obj, form, change)

    actions = ["change_password_and_notify"]

    # Отправка письма при редактировании
    def change_password_and_notify(self, request, queryset):
        for user in queryset:
            raw_password = generate_password()

            token = secrets.token_urlsafe(8)
            tmp_key = f"user_password_tmp:{user.id}:{token}"
            redis_client.set(tmp_key, raw_password, ex=300)
            send_email_task.apply_async(
                kwargs=dict(
                    email_type="editing",
                    subject="Ваш пароль изменён",
                    username=user.username,
                    recipient=user.email,
                    user_id=user.id,
                    raw_password_link=tmp_key,
                )
            )
        self.message_user(request, "Пароли были обновлены и отправлены пользователям.", messages.SUCCESS)

    change_password_and_notify.short_description = "Сбросить пароль и уведомить по email"


class CompanyForm(forms.ModelForm):
    SYSTEMS_CHOICES = [(s, s) for s in Company.SYSTEMS_CHOICES]

    systems = forms.MultipleChoiceField(
        choices=SYSTEMS_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Системы",
        help_text="Выберите одну или несколько систем из списка. Можно оставить пусто."
    )

    class Meta:
        model = Company
        fields = '__all__'


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    form = CompanyForm
    readonly_fields = ('id',)
    fields = ('name', 'bitrix_id', 'id', 'selex', 'systems')
    actions = ['clear_systems']

    @admin.action(description="Очистить поле 'Системы'")
    def clear_systems(self, request, queryset):
        """
        Очищает поле systems для выбранных компаний.
        """
        updated = queryset.update(systems=[])
        self.message_user(request, f"Очищено {updated} компаний — поле 'Системы' теперь пустое.")


@admin.register(SocialNetworks)
class SocialNetworksAdmin(SingletonModelAdmin):
    fields = ('youtube', 'telegram', 'vk')
