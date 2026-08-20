from django.urls import path

from .views import (
    register_view,
    login_view,
    logout_view,
    confirm_email_view,
    password_reset_view,
    password_reset_confirm_view,
    user_list_view,
    user_block_view,
)

app_name = 'users'

urlpatterns = [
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

    # Управление пользователями (менеджер)
    path('users/', user_list_view, name='user_list'),
    path('users/<int:pk>/block/', user_block_view, name='user_block'),
]