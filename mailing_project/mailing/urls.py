from django.urls import path

from .views import (
    ClientListView, ClientDetailView, ClientCreateView, ClientUpdateView,
    ClientDeleteView, MessageListView, MessageCreateView, MessageDetailView,
    MessageUpdateView, MessageDeleteView, MailingListView, MailingDetailView,
    MailingCreateView, MailingUpdateView, MailingDeleteView,
    register_view, login_view, logout_view, confirm_email_view,
    password_reset_view, password_reset_confirm_view, statistics_view,
    user_list_view, user_block_view, mailing_disable_view, index_view,
)

app_name = 'mailing'

urlpatterns = [
    # Аутентификация
    path('', index_view, name='index'),
    path('register/', register_view, name='register'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('confirm-email/<str:token>/', confirm_email_view, name='confirm_email'),
    path('password-reset/', password_reset_view, name='password_reset'),
    path(
        'password-reset-confirm/<str:uidb64>/<str:token>/',
        password_reset_confirm_view,
        name='password_reset_confirm',
    ),

    # Статистика
    path('statistics/', statistics_view, name='statistics'),

    # Управление пользователями (менеджер)
    path('users/', user_list_view, name='user_list'),
    path('users/<int:pk>/block/', user_block_view, name='user_block'),
    path('mailings/<int:pk>/disable/', mailing_disable_view, name='mailing_disable'),

    # Клиенты
    path('clients/', ClientListView.as_view(), name='client_list'),
    path('clients/<int:pk>/', ClientDetailView.as_view(), name='client_detail'),
    path('clients/create/', ClientCreateView.as_view(), name='client_create'),
    path('clients/<int:pk>/update/', ClientUpdateView.as_view(), name='client_update'),
    path('clients/<int:pk>/delete/', ClientDeleteView.as_view(), name='client_delete'),

    # Сообщения
    path('messages/', MessageListView.as_view(), name='message_list'),
    path('messages/<int:pk>/', MessageDetailView.as_view(), name='message_detail'),
    path('messages/create/', MessageCreateView.as_view(), name='message_create'),
    path('messages/<int:pk>/update/', MessageUpdateView.as_view(), name='message_update'),
    path('messages/<int:pk>/delete/', MessageDeleteView.as_view(), name='message_delete'),

    # Рассылки
    path('mailings/', MailingListView.as_view(), name='mailing_list'),
    path('mailings/<int:pk>/', MailingDetailView.as_view(), name='mailing_detail'),
    path('mailings/create/', MailingCreateView.as_view(), name='mailing_create'),
    path('mailings/<int:pk>/update/', MailingUpdateView.as_view(), name='mailing_update'),
    path('mailings/<int:pk>/delete/', MailingDeleteView.as_view(), name='mailing_delete'),
]
