from django.core.management.base import BaseCommand

from mailing.models import Mailing, MailingAttempt


class Command(BaseCommand):
    help = 'Запуск рассылок, находящихся в статусе "Создана" и подлежащих отправке.'

    def handle(self, *args, **options):
        mailings = Mailing.objects.filter(status=Mailing.STATUS_CREATED)

        sent = 0
        errors = 0

        for mailing in mailings:
            # Проверяем, что наступило время начала рассылки
            if mailing.start_time is None:
                continue

            try:
                from django.core.mail import send_mail
                recipients = [client.email for client in mailing.recipients.all()]
                send_mail(
                    mailing.message.subject,
                    mailing.message.body,
                    None,
                    recipients,
                    fail_silently=False,
                )
                mailing.status = Mailing.STATUS_STARTED
                mailing.save(update_fields=['status'])
                MailingAttempt.objects.create(
                    mailing=mailing,
                    status=MailingAttempt.STATUS_SUCCESS,
                    server_response='Рассылка успешно отправлена.',
                    count_sent=len(recipients),
                )
                sent += 1
            except Exception as e:
                mailing.status = Mailing.STATUS_COMPLETED
                mailing.save(update_fields=['status'])
                MailingAttempt.objects.create(
                    mailing=mailing,
                    status=MailingAttempt.STATUS_FAILED,
                    server_response=str(e),
                    count_sent=0,
                )
                errors += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Готово. Отправлено рассылок: {sent}, ошибок: {errors}.'
            )
        )
