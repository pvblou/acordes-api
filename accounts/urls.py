from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path("token/", views.LoginView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", views.RefreshView.as_view(), name="token_refresh"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("google/", views.GoogleLoginView.as_view(), name="google_login"),
    path("me/", views.MeView.as_view(), name="me"),
]
