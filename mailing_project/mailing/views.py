import secrets

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.http import urlsafe_base64_decode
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
    UserLoginForm,
    UserRegistrationForm,
)
from .models import Client, Message, Mailing, MailingAttempt, UserProfile


MANAGER_GROUP = 'Менеджеры'


def is_manager(user):
    """ Проверка, является ли пользователь менеджером """
    return user.is_authenticated and (
        user.groups.filter(name=MANAGER_GROUP).exists() or user.is_superuser
    )


# ─── Аутентификация ───────────────────────────────────────

def register_view(request):
    """Регистрация пользователя с подтверждением email."""
    if request.user.is_authenticated:
        return redirect('mailing:mailing_list')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Создаём профиль с токеном активации
            token = secrets.token_urlsafe(32)
            UserProfile.objects.create(
                user=user,
                email_confirmed=False,
                activation_token=token,
            )
            # Отправляем письмо для подтверждения
            subject = 'Подтверждение email'
            confirmation_url = request.build_absolute_uri(
                reverse_lazy('mailing:confirm_email', args=[token])
            )
            message = (
                f'Здравствуйте, {user.username}!\n\n'
                f'Для подтверждения вашего email перейдите по ссылке:\n'
                f'{confirmation_url}\n\n'
                f'С уважением, команда сервиса рассылок.'
            )
            send_mail(subject, message, None, [user.email], fail_silently=True)

            messages.success(
                request,
                'Регистрация прошла успешно! На ваш email отправлено письмо '
                'для подтверждения адреса. После подтверждения вы сможете войти.',
            )
            return redirect('mailing:login')
    else:
        form = UserRegistrationForm()

    return render(request, 'mailing/register.html', {'form': form})


def login_view(request):
    """ Вход пользователя в систему """
    if request.user.is_authenticated:
        return redirect('mailing:mailing_list')

    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                profile = getattr(user, 'profile', None)
                if profile and not profile.email_confirmed:
                    messages.warning(
                        request,
                        'Ваш email не подтверждён. Пожалуйста, подтвердите email, '
                        'чтобы войти в систему.',
                    )
                else:
                    login(request, user)
                    return redirect('mailing:mailing_list')
            else:
                messages.error(request, 'Неверное имя пользователя или пароль.')
    else:
        form = UserLoginForm()

    return render(request, 'mailing/login.html', {'form': form})


@login_required
def logout_view(request):
    """ Выход пользователя из системы """
    logout(request)
    return redirect('mailing:login')


def confirm_email_view(request, token):
    """ Подтверждение email по токену """
    profile = get_object_or_404(UserProfile, activation_token=token)
    profile.email_confirmed = True
    profile.activation_token = None
    profile.save()
    messages.success(request, 'Ваш email подтверждён. Теперь вы можете войти.')
    return redirect('mailing:login')


# ─── Восстановление пароля ────────────────────────────────

def password_reset_view(request):
    """ Восстановление пароля """
    if request.method == 'POST':
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            form.save(
                subject_template_name='mailing/password_reset_subject.txt',
                email_template_name='mailing/password_reset_email.txt',
                use_https=request.is_secure(),
                request=request,
            )
            messages.success(
                request,
                'Если пользователь с таким email существует, мы отправили '
                'инструкции по восстановлению пароля.',
            )
            return redirect('mailing:login')
    else:
        form = PasswordResetForm()

    return render(request, 'mailing/password_reset_form.html', {'form': form})


def password_reset_confirm_view(request, uidb64, token):
    """ Страница ввода нового пароля после перехода по ссылке """
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            form = SetPasswordForm(user, request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, 'Пароль успешно изменён. Войдите в систему.')
                return redirect('mailing:login')
        else:
            form = SetPasswordForm(user)
        return render(
            request,
            'mailing/password_reset_confirm.html',
            {'form': form, 'validlink': True},
        )
    return render(
        request,
        'mailing/password_reset_confirm.html',
        {'form': None, 'validlink': False},
    )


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


# ─── Управление пользователями (менеджер) ───────

def manager_required(user):
    """Проверка прав менеджера."""
    return is_manager(user)


@user_passes_test(manager_required)
def user_list_view(request):
    """ Список пользователей сервиса (только менеджер) """
    users = User.objects.all().order_by('username')
    return render(request, 'mailing/user_list.html', {'users': users})


@user_passes_test(manager_required)
def user_block_view(request, pk):
    """ Блокировка/разблокировка пользователя (только менеджер) """
    user = get_object_or_404(User, pk=pk)
    if user != request.user:
        user.is_active = not user.is_active
        user.save()
        state = 'заблокирован' if not user.is_active else 'разблокирован'
        messages.success(request, f'Пользователь {user.username} {state}.')
    else:
        messages.warning(request, 'Нельзя заблокировать самого себя.')
    return redirect('mailing:user_list')


@user_passes_test(manager_required)
def mailing_disable_view(request, pk):
    """ Отключение рассылки менеджером """
    mailing = get_object_or_404(Mailing, pk=pk)
    mailing.disable()
    messages.success(request, f'Рассылка "{mailing.message.subject}" отключена.')
    return redirect('mailing:mailing_list')


# ─── Главная ──────

def index_view(request):
    if request.user.is_authenticated:
        return redirect('mailing:mailing_list')
    return redirect('mailing:login')
