from django.db import models
from django.utils import timezone
from django.conf import settings

class UserProfile(models.Model):
    """ Модель профиля юзвера (подтверждение email) """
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


class Client(models.Model):
    """ Модель получатель рассылки """
    email = models.EmailField(unique=True, verbose_name='Email')
    full_name = models.CharField(max_length=255, verbose_name='Ф. И. О.')
    comment = models.TextField(blank=True, verbose_name='Комментарий')
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='clients',
        null=True,
        blank=True,
        verbose_name='Владелец',
    )

    class Meta:
        verbose_name = 'Получатель рассылки'
        verbose_name_plural = 'Получатели рассылки'

    def __str__(self):
        return f'{self.full_name} ({self.email})'


class Message(models.Model):
    """Модель сообщение """
    subject = models.CharField(max_length=255, verbose_name='Тема письма')
    body = models.TextField(verbose_name='Тело письма')
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='messages',
        null=True,
        blank=True,
        verbose_name='Владелец',
    )

    class Meta:
        verbose_name = 'Сообщение'
        verbose_name_plural = 'Сообщения'

    def __str__(self):
        return self.subject


class Mailing(models.Model):
    """Модель рассылка """

    STATUS_CREATED = 'Создана'
    STATUS_STARTED = 'Запущена'
    STATUS_COMPLETED = 'Завершена'
    STATUS_DISABLED = 'Отключена'

    STATUS_CHOICES = [
        (STATUS_CREATED, 'Создана'),
        (STATUS_STARTED, 'Запущена'),
        (STATUS_COMPLETED, 'Завершена'),
        (STATUS_DISABLED, 'Отключена'),
    ]

    start_time = models.DateTimeField(verbose_name='Дата и время начала отправки')
    end_time = models.DateTimeField(verbose_name='Дата и время окончания отправки')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_CREATED,
        verbose_name='Статус',
    )
    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name='mailings',
        verbose_name='Сообщение',
    )
    recipients = models.ManyToManyField(
        Client,
        related_name='mailings',
        verbose_name='Получатели',
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='mailings',
        null=True,
        blank=True,
        verbose_name='Владелец',
    )

    class Meta:
        verbose_name = 'Рассылка'
        verbose_name_plural = 'Рассылки'

    def __str__(self):
        return f'Рассылка "{self.message.subject}" от {self.start_time.strftime("%d.%m.%Y %H:%M")}'

    def update_status(self):
        """ Обновляет статус рассылки на основе текущего времени """
        if self.status == self.STATUS_DISABLED:
            return
        now = timezone.now()
        new_status = self.status

        if now < self.start_time:
            new_status = self.STATUS_CREATED
        elif self.start_time <= now <= self.end_time:
            new_status = self.STATUS_STARTED
        elif now > self.end_time:
            new_status = self.STATUS_COMPLETED

        if new_status != self.status:
            self.status = new_status
            self.save(update_fields=['status'])

    def disable(self):
        """ Отключает рассылку, используется менеджером """
        self.status = self.STATUS_DISABLED
        self.save(update_fields=['status'])

class MailingAttempt(models.Model):
    """ Модель  Попытка рассылки """

    STATUS_SUCCESS = 'Успешно'
    STATUS_FAILED = 'Не успешно'

    STATUS_CHOICES = [
        (STATUS_SUCCESS, 'Успешно'),
        (STATUS_FAILED, 'Не успешно'),
    ]

    attempt_time = models.DateTimeField(auto_now_add=True, verbose_name='Дата и время попытки')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        verbose_name='Статус',
    )
    server_response = models.TextField(verbose_name='Ответ почтового сервера')
    count_sent = models.IntegerField(
        default=0,
        verbose_name='Количество отправленных сообщений',
    )
    mailing = models.ForeignKey(
        Mailing,
        on_delete=models.CASCADE,
        related_name='attempts',
        verbose_name='Рассылка',
    )

    class Meta:
        verbose_name = 'Попытка рассылки'
        verbose_name_plural = 'Попытки рассылки'
        ordering = ['-attempt_time']

    def __str__(self):
        return f'Попытка {self.attempt_time} - {self.status}'
