from django.core.management.base import BaseCommand
from django.utils import timezone

from mailing.models import Mailing, MailingAttempt

""" Команда для отправки рассылок """

class Command(BaseCommand):
    help = 'Отправляет запланированные рассылки и фиксирует статистику попыток.'

    def handle(self, *args, **options):
        now = timezone.now()
        active_mailings = Mailing.objects.filter(
            start_time__lte=now,
            end_time__gte=now,
            status=Mailing.STATUS_STARTED,
        )

        if not active_mailings.exists():
            self.stdout.write('Нет активных рассылок для отправки.')
            return

        for mailing in active_mailings:
            recipients_count = mailing.recipients.count()

            server_response = 'Письма отправлены успешно.' if success else 'Ошибка отправки писем.'

            MailingAttempt.objects.create(
                mailing=mailing,
                status=(
                    MailingAttempt.STATUS_SUCCESS
                    if success
                    else MailingAttempt.STATUS_FAILED
                ),
                server_response=server_response,
                count_sent=recipients_count if success else 0,
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f'Рассылка "{mailing.message.subject}" обработана: '
                    f'{recipients_count} получателей.'
                )
            )