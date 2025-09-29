from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'authentification'
urlpatterns = [
    path('', views.acceuil_view, name='acceuil'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('verify-email/<int:uid>/<str:token>/', views.verify_email_view, name='verify_email'),
    path('profile-completion/<int:uid>/', views.profile_completion_view, name='profile_completion'),
    path('login-code-lecteur/', views.login_code_lecteur_view, name='login_code_lecteur'),
    path('resend-verification-email/', views.resend_verification_email_view, name='resend_verification_email'),
    path('password-reset/', views.CustomPasswordResetView.as_view(), name='password_reset'),
    path('reset/<uidb64>/<token>/', views.CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password-change/', auth_views.PasswordChangeView.as_view(template_name='password_change.html', success_url='/login/'), name='password_change'),
    path('password-change-done/', auth_views.PasswordChangeDoneView.as_view(template_name='password_change_done.html'), name='password_change_done'),
]
