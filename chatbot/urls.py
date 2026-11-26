from django.urls import path

from chatbot import views

urlpatterns = [
    path("", views.index, name="chatbot-index"),
    path("api/chat/", views.chat, name="api-chat"),
    path("api/orders/", views.orders, name="api-orders"),
    path("api/coupons/", views.coupons, name="api-coupons"),
    path("api/tickets/", views.tickets, name="api-tickets"),
]
