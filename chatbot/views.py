from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response

from chatbot.services import coupon_service, order_service, ticket_service
from chatbot.services.chatbot_service import handle_message


def index(request):
    return render(request, "chatbot/index.html")


@api_view(["POST"])
def chat(request):
    data = request.data if isinstance(request.data, dict) else {}
    raw_message = data.get("message", "")
    message = str(raw_message) if raw_message is not None else ""
    result = handle_message(message)
    return Response(result)


@api_view(["GET"])
def orders(request):
    return Response(order_service.get_all_orders())


@api_view(["GET"])
def coupons(request):
    return Response(coupon_service.get_all_coupons())


@api_view(["GET"])
def tickets(request):
    return Response(ticket_service.get_all_tickets())
