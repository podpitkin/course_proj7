from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """ Модель профиля пользователя (подтверждение email) """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name='Пользователь',
    )
    email_confirmed = models.BooleanField(
        default=False,
        verbose_name='Email подтверждён',
    )
    activation_token = models.CharField(
        max_length=128,
        blank=True,
        null=True,
        verbose_name='Токен активации',
    )

    class Meta:
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'

    def __str__(self):
        return f'Профиль: {self.user.email}'
