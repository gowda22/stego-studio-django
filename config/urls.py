from django.urls import path

from studio import views

urlpatterns = [
    path("", views.home, name="home"),
    path("hide/", views.hide, name="hide"),
    path("recover/", views.recover, name="recover"),
]
