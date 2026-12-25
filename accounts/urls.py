from django.urls import path
from django.contrib.auth import views as auth_views
from . import views, deletion, password_change

app_name = 'accounts'

urlpatterns = [
    path('privacy/', views.privacy, name='privacy'),
    path('delete-account/', deletion.request_delete, name='delete_request'),
    path('delete-account/confirm/<str:token>/', deletion.confirm_delete, name='delete_confirm'),
    path('password-change/', password_change.request_change, name='password_change'),
    path('password-change/confirm/<str:token>/', password_change.confirm_change, name='password_change_confirm'),
    path('profile/', views.profile, name='profile'),
    path('language/', views.language, name='language'),
    path('register/', views.register, name='register'),

    path('login/', auth_views.LoginView.as_view(
        template_name='accounts/login.html'
    ), name='login'),

    path('logout/', auth_views.LogoutView.as_view(),
         name='logout'),

    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='accounts/password_reset.html',
        email_template_name='accounts/password_reset_email.html',
        success_url='/accounts/password-reset/done/'
    ), name='password_reset'),

    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='accounts/password_reset_done.html'
    ), name='password_reset_done'),

    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='accounts/password_reset_confirm.html',
        success_url='/accounts/reset/done/'
    ), name='password_reset_confirm'),

    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='accounts/password_reset_complete.html'
    ), name='password_reset_complete'),
]