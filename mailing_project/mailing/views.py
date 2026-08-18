from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView,
)

from .forms import (
    ClientForm,
    MessageForm,
    MailingForm,
)

from .models import Client, Message, Mailing, MailingAttempt
from users.views import is_manager


# ─── Хелперы доступа ──────

def get_accessible_queryset(model, user):
    """ Возвращает queryset с учётом прав: менеджер видит всё, пользователь - своё """
    if is_manager(user):
        return model.objects.all()
    return model.objects.filter(owner=user)

# ─── Клиенты ────────

class ClientListView(LoginRequiredMixin, ListView):
    model = Client
    template_name = 'mailing/client_list.html'
    context_object_name = 'clients'

    def get_queryset(self):
        return get_accessible_queryset(Client, self.request.user)


class ClientDetailView(LoginRequiredMixin, DetailView):
    model = Client
    template_name = 'mailing/client_detail.html'
    context_object_name = 'client'

    def get_queryset(self):
        return get_accessible_queryset(Client, self.request.user)


class ClientCreateView(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailing/client_form.html'
    success_url = reverse_lazy('mailing:client_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class ClientUpdateView(LoginRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailing/client_form.html'
    success_url = reverse_lazy('mailing:client_list')

    def get_queryset(self):
        if is_manager(self.request.user):
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)


class ClientDeleteView(LoginRequiredMixin, DeleteView):
    model = Client
    template_name = 'mailing/client_confirm_delete.html'
    success_url = reverse_lazy('mailing:client_list')
    context_object_name = 'client'

    def get_queryset(self):
        if is_manager(self.request.user):
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)


# ─── Сообщения ─────

class MessageListView(LoginRequiredMixin, ListView):
    model = Message
    template_name = 'mailing/message_list.html'
    context_object_name = 'messages'

    def get_queryset(self):
        return get_accessible_queryset(Message, self.request.user)


class MessageDetailView(LoginRequiredMixin, DetailView):
    model = Message
    template_name = 'mailing/message_detail.html'
    context_object_name = 'message'

    def get_queryset(self):
        return get_accessible_queryset(Message, self.request.user)


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailing/message_form.html'
    success_url = reverse_lazy('mailing:message_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageUpdateView(LoginRequiredMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailing/message_form.html'
    success_url = reverse_lazy('mailing:message_list')

    def get_queryset(self):
        if is_manager(self.request.user):
            return Message.objects.all()
        return Message.objects.filter(owner=self.request.user)


class MessageDeleteView(LoginRequiredMixin, DeleteView):
    model = Message
    template_name = 'mailing/message_confirm_delete.html'
    success_url = reverse_lazy('mailing:message_list')
    context_object_name = 'message'

    def get_queryset(self):
        if is_manager(self.request.user):
            return Message.objects.all()
        return Message.objects.filter(owner=self.request.user)


# ─── Рассылки ─────

class MailingListView(LoginRequiredMixin, ListView):
    model = Mailing
    template_name = 'mailing/mailing_list.html'
    context_object_name = 'mailings'

    def get_queryset(self):
        return get_accessible_queryset(Mailing, self.request.user)


class MailingDetailView(LoginRequiredMixin, DetailView):
    model = Mailing
    template_name = 'mailing/mailing_detail.html'
    context_object_name = 'mailing'

    def get_queryset(self):
        return get_accessible_queryset(Mailing, self.request.user)

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status()
        return obj


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailing/mailing_form.html'
    success_url = reverse_lazy('mailing:mailing_list')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Пользователь может выбирать только свои сообщения и клиентов
        if not is_manager(self.request.user):
            form.fields['message'].queryset = Message.objects.filter(owner=self.request.user)
            form.fields['recipients'].queryset = Client.objects.filter(owner=self.request.user)
        return form

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MailingUpdateView(LoginRequiredMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailing/mailing_form.html'
    success_url = reverse_lazy('mailing:mailing_list')

    def get_queryset(self):
        if is_manager(self.request.user):
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=self.request.user)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not is_manager(self.request.user):
            form.fields['message'].queryset = Message.objects.filter(owner=self.request.user)
            form.fields['recipients'].queryset = Client.objects.filter(owner=self.request.user)
        return form


class MailingDeleteView(LoginRequiredMixin, DeleteView):
    model = Mailing
    template_name = 'mailing/mailing_confirm_delete.html'
    success_url = reverse_lazy('mailing:mailing_list')
    context_object_name = 'mailing'

    def get_queryset(self):
        if is_manager(self.request.user):
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=self.request.user)

# ─── Статистика ───────

@login_required
def statistics_view(request):
    """ Статистика и отчёты по рассылкам пользователя """
    queryset = get_accessible_queryset(Mailing, request.user)

    total_mailings = queryset.count()

    attempts = MailingAttempt.objects.filter(mailing__in=queryset)
    successful_attempts = attempts.filter(status=MailingAttempt.STATUS_SUCCESS).count()
    failed_attempts = attempts.filter(status=MailingAttempt.STATUS_FAILED).count()

    total_messages_sent = sum(
        a.count_sent
        for a in attempts.filter(status=MailingAttempt.STATUS_SUCCESS)
    )

    # Статистика по каждой рассылке
    mailing_stats = []
    for mailing in queryset:
        m_attempts = mailing.attempts.all()
        mailing_stats.append({
            'mailing': mailing,
            'total_attempts': m_attempts.count(),
            'successful': m_attempts.filter(status=MailingAttempt.STATUS_SUCCESS).count(),
            'failed': m_attempts.filter(status=MailingAttempt.STATUS_FAILED).count(),
            'sent_count': sum(
                a.count_sent for a in m_attempts.filter(status=MailingAttempt.STATUS_SUCCESS)
            ),
        })

    context = {
        'total_mailings': total_mailings,
        'total_messages_sent': total_messages_sent,
        'successful_attempts': successful_attempts,
        'failed_attempts': failed_attempts,
        'mailing_stats': mailing_stats,
        'is_manager': is_manager(request.user),
    }
    return render(request, 'mailing/statistics.html', context)


# ─── Отключение рассылки менеджером ───────

@user_passes_test(is_manager)
def mailing_disable_view(request, pk):
    """ Отключение рассылки менеджером """
    mailing = get_object_or_404(Mailing, pk=pk)
    mailing.disable()
    messages.success(request, f'Рассылка "{mailing.message.subject}" отключена.')
    return redirect('mailing:mailing_list')


# ─── Запуск рассылки ───────

@login_required
def mailing_run_view(request, pk):
    """ Ручной запуск рассылки через интерфейс """
    mailing = get_object_or_404(Mailing, pk=pk)
    if not is_manager(request.user) and mailing.owner != request.user:
        messages.error(request, 'У вас нет прав на запуск этой рассылки.')
        return redirect('mailing:mailing_list')

    if mailing.status != Mailing.STATUS_CREATED:
        messages.warning(request, 'Рассылка может быть запущена только в статусе "Создана".')
        return redirect('mailing:mailing_detail', pk=mailing.pk)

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
        messages.success(request, f'Рассылка "{mailing.message.subject}" успешно запущена.')
    except Exception as e:
        mailing.status = Mailing.STATUS_COMPLETED
        mailing.save(update_fields=['status'])
        MailingAttempt.objects.create(
            mailing=mailing,
            status=MailingAttempt.STATUS_FAILED,
            server_response=str(e),
            count_sent=0,
        )
        messages.error(request, f'Ошибка при отправке рассылки: {e}')

    return redirect('mailing:mailing_detail', pk=mailing.pk)


# ─── Главная ──────

def index_view(request):
    if request.user.is_authenticated:
        return redirect('mailing:mailing_list')
    return redirect('users:login')
