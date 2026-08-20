from django.urls import path

from .views import (
    ClientListView, ClientDetailView, ClientCreateView, ClientUpdateView,
    ClientDeleteView, MessageListView, MessageCreateView, MessageDetailView,
    MessageUpdateView, MessageDeleteView, MailingListView, MailingDetailView,
    MailingCreateView, MailingUpdateView, MailingDeleteView,
    statistics_view, mailing_disable_view, mailing_run_view, index_view,
)

app_name = 'mailing'

urlpatterns = [
    path('', index_view, name='index'),

    # Статистика
    path('statistics/', statistics_view, name='statistics'),
    # Управление рассылкой (менеджер)
    path('mailings/<int:pk>/disable/', mailing_disable_view, name='mailing_disable'),
    path('mailings/<int:pk>/run/', mailing_run_view, name='mailing_run'),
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
