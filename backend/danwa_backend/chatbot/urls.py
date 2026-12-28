from django.urls import path
from . import views

urlpatterns = [
    path("chat/", views.chat),
    path("shop-image/", views.shop_image),
]