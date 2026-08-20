import secrets

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.http import urlsafe_base64_decode

from .context_processors import MANAGER_GROUP
from .forms import UserLoginForm, UserRegistrationForm
from .models import UserProfile


def is_manager(user):
    """Проверка, является ли пользователь менеджером"""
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
                reverse_lazy('users:confirm_email', args=[token])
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
            return redirect('users:login')
    else:
        form = UserRegistrationForm()

    return render(request, 'users/register.html', {'form': form})


def login_view(request):
    """Вход пользователя в систему"""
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

    return render(request, 'users/login.html', {'form': form})


@login_required
def logout_view(request):
    """Выход пользователя из системы"""
    logout(request)
    return redirect('users:login')


def confirm_email_view(request, token):
    """Подтверждение email по токену"""
    profile = get_object_or_404(UserProfile, activation_token=token)
    profile.email_confirmed = True
    profile.activation_token = None
    profile.save()
    messages.success(request, 'Ваш email подтверждён. Теперь вы можете войти.')
    return redirect('users:login')


# ─── Восстановление пароля ────────────────────────────────

def password_reset_view(request):
    """Восстановление пароля"""
    if request.method == 'POST':
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            form.save(
                subject_template_name='users/password_reset_subject.txt',
                email_template_name='users/password_reset_email.txt',
                use_https=request.is_secure(),
                request=request,
            )
            messages.success(
                request,
                'Если пользователь с таким email существует, мы отправили '
                'инструкции по восстановлению пароля.',
            )
            return redirect('users:login')
    else:
        form = PasswordResetForm()

    return render(request, 'users/password_reset_form.html', {'form': form})


def password_reset_confirm_view(request, uidb64, token):
    """Страница ввода нового пароля после перехода по ссылке"""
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
                return redirect('users:login')
        else:
            form = SetPasswordForm(user)
        return render(
            request,
            'users/password_reset_confirm.html',
            {'form': form, 'validlink': True},
        )
    return render(
        request,
        'users/password_reset_confirm.html',
        {'form': None, 'validlink': False},
    )


# ─── Управление пользователями (менеджер) ───────

def manager_required(user):
    """Проверка прав менеджера."""
    return is_manager(user)


@user_passes_test(manager_required)
def user_list_view(request):
    """Список пользователей сервиса (только менеджер)"""
    users = User.objects.all().order_by('username')
    return render(request, 'users/user_list.html', {'users': users})


@user_passes_test(manager_required)
def user_block_view(request, pk):
    """Блокировка/разблокировка пользователя (только менеджер)"""
    user = get_object_or_404(User, pk=pk)
    if user != request.user:
        user.is_active = not user.is_active
        user.save()
        state = 'заблокирован' if not user.is_active else 'разблокирован'
        messages.success(request, f'Пользователь {user.username} {state}.')
    else:
        messages.warning(request, 'Нельзя заблокировать самого себя.')
    return redirect('users:user_list')