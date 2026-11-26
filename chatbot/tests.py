from unittest.mock import patch

from django.test import SimpleTestCase
from django.urls import reverse

from chatbot.services.chatbot_service import detect_intent, extract_order_id, handle_message
from chatbot.services.sentiment_service import analyze_sentiment
from chatbot.services.ticket_service import get_all_tickets, reset_tickets


def _sentiment(label: str, confidence: float = 0.9) -> dict:
    return {"sentiment": label, "confidence": confidence}


class ChatApiTests(SimpleTestCase):
    def setUp(self) -> None:
        reset_tickets()

    @patch("chatbot.services.chatbot_service.analyze_sentiment", return_value=_sentiment("NEUTRAL"))
    def test_order_status_intent(self, _mock) -> None:
        result = handle_message("Where is order 123?")
        self.assertEqual(result["intent"], "ORDER_STATUS")
        self.assertIn("Out for Delivery", result["message"])
        self.assertIn("Pizza Palace", result["message"])
        self.assertEqual(result["order"]["order_id"], "123")
        self.assertEqual(result["order"]["restaurant"], "Pizza Palace")

    @patch("chatbot.services.chatbot_service.analyze_sentiment", return_value=_sentiment("NEUTRAL"))
    def test_direct_order_id_lookup(self, _mock) -> None:
        # User directly typing order ID e.g. "123" or "#123"
        result1 = handle_message("123")
        self.assertEqual(result1["intent"], "ORDER_STATUS")
        self.assertEqual(result1["order"]["order_id"], "123")

        result2 = handle_message("#123")
        self.assertEqual(result2["intent"], "ORDER_STATUS")
        self.assertEqual(result2["order"]["order_id"], "123")

    @patch("chatbot.services.chatbot_service.analyze_sentiment", return_value=_sentiment("NEUTRAL"))
    def test_unknown_order_not_found(self, _mock) -> None:
        result = handle_message("Where is order 999?")
        self.assertEqual(result["intent"], "ORDER_STATUS")
        self.assertIn("couldn't find order #999", result["message"].lower())

    @patch("chatbot.services.chatbot_service.analyze_sentiment", return_value=_sentiment("NEUTRAL"))
    def test_coupon_intent(self, _mock) -> None:
        result = handle_message("Do you have coupons?")
        self.assertEqual(result["intent"], "COUPON")
        self.assertIn("WELCOME50", result["message"])
        self.assertTrue(any(item["code"] == "WELCOME50" for item in result["coupons"]))

    @patch("chatbot.services.chatbot_service.analyze_sentiment", return_value=_sentiment("ANGRY"))
    def test_delivery_issue_creates_ticket(self, _mock) -> None:
        result = handle_message("My food is very late")
        self.assertEqual(result["intent"], "DELIVERY_ISSUE")
        self.assertTrue(result["ticket_created"])
        self.assertEqual(result["ticket_id"], "TKT-1001")
        tickets = get_all_tickets()
        self.assertEqual(len(tickets), 1)
        self.assertEqual(tickets[0]["priority"], "HIGH")
        self.assertEqual(tickets[0]["issue_type"], "DELIVERY_DELAY")

    @patch("chatbot.services.chatbot_service.analyze_sentiment", return_value=_sentiment("ANGRY"))
    def test_minutes_not_extracted_as_order_id(self, _mock) -> None:
        result = handle_message("My food is 45 minutes late")
        self.assertEqual(result["intent"], "DELIVERY_ISSUE")
        self.assertTrue(result["ticket_created"])
        self.assertIsNone(result["ticket"]["order_id"])

    @patch("chatbot.services.chatbot_service.analyze_sentiment", return_value=_sentiment("NEGATIVE"))
    def test_food_quality_complaint_creates_ticket(self, _mock) -> None:
        result = handle_message("The food was cold and disappointing.")
        self.assertEqual(result["intent"], "COMPLAINT")
        self.assertTrue(result["ticket_created"])
        self.assertEqual(result["ticket"]["issue_type"], "COMPLAINT")

    @patch("chatbot.services.chatbot_service.analyze_sentiment", return_value=_sentiment("NEUTRAL"))
    def test_empty_input(self, _mock) -> None:
        response = self.client.post(
            reverse("api-chat"),
            data={"message": ""},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message"], "Please enter a message so I can help you.")

    @patch("chatbot.services.chatbot_service.analyze_sentiment", return_value=_sentiment("NEUTRAL"))
    def test_non_string_message_payload(self, _mock) -> None:
        # Testing integer and null message payloads do not crash
        response_int = self.client.post(
            reverse("api-chat"),
            data={"message": 123},
            content_type="application/json",
        )
        self.assertEqual(response_int.status_code, 200)
        self.assertEqual(response_int.json()["intent"], "ORDER_STATUS")

        response_null = self.client.post(
            reverse("api-chat"),
            data={"message": None},
            content_type="application/json",
        )
        self.assertEqual(response_null.status_code, 200)
        self.assertEqual(response_null.json()["intent"], "UNKNOWN")

    def test_missing_order_id_prompts_user(self) -> None:
        with patch(
            "chatbot.services.chatbot_service.analyze_sentiment",
            return_value=_sentiment("NEUTRAL"),
        ):
            result = handle_message("Where is my order?")
        self.assertEqual(result["intent"], "ORDER_STATUS")
        self.assertIn("provide your order ID", result["message"])

    def test_orders_and_coupons_and_tickets_endpoints(self) -> None:
        orders = self.client.get(reverse("api-orders"))
        coupons = self.client.get(reverse("api-coupons"))
        tickets = self.client.get(reverse("api-tickets"))
        self.assertEqual(orders.status_code, 200)
        self.assertIn("123", orders.json())
        self.assertEqual(coupons.status_code, 200)
        self.assertTrue(any(item["code"] == "FOOD20" for item in coupons.json()))
        self.assertEqual(tickets.status_code, 200)
        self.assertIsInstance(tickets.json(), list)


class IntentTests(SimpleTestCase):
    def test_detect_order_status(self) -> None:
        self.assertEqual(detect_intent("Where is order 123?"), "ORDER_STATUS")
        self.assertEqual(detect_intent("123"), "ORDER_STATUS")
        self.assertEqual(detect_intent("#123"), "ORDER_STATUS")
        self.assertEqual(detect_intent("track 123"), "ORDER_STATUS")

    def test_detect_coupon(self) -> None:
        self.assertEqual(detect_intent("Do you have coupons?"), "COUPON")

    def test_detect_delivery_issue(self) -> None:
        self.assertEqual(detect_intent("My food is very late"), "DELIVERY_ISSUE")

    def test_detect_not_ready(self) -> None:
        self.assertEqual(detect_intent("My order is still not ready"), "ORDER_NOT_READY")

    def test_word_boundary_safety(self) -> None:
        # "chocolate" contains "late", but should NOT trigger DELIVERY_ISSUE
        self.assertNotEqual(detect_intent("I want chocolate cake"), "DELIVERY_ISSUE")
        # "this" contains "hi", but should NOT trigger GENERAL_QUERY
        self.assertNotEqual(detect_intent("Can you check this?"), "GENERAL_QUERY")


class OrderExtractionTests(SimpleTestCase):
    def test_extract_order_id(self) -> None:
        self.assertEqual(extract_order_id("Where is order 123?"), "123")
        self.assertEqual(extract_order_id("Track order #456"), "456")
        self.assertEqual(extract_order_id("123"), "123")
        self.assertEqual(extract_order_id("#123"), "123")
        self.assertEqual(extract_order_id("Where is 123?"), "123")
        self.assertEqual(extract_order_id("track 789"), "789")
        self.assertIsNone(extract_order_id("My food is 45 minutes late"))
        self.assertIsNone(extract_order_id("Can I get 20% discount"))


class SentimentTests(SimpleTestCase):
    @patch("chatbot.services.sentiment_service.requests.post")
    def test_positive_neutral_negative_angry(self, mock_post) -> None:
        cases = {
            "Thanks, the delivery was really fast!": "POSITIVE",
            "Where is my order 123?": "NEUTRAL",
            "The food was cold and disappointing.": "NEGATIVE",
            "My order is extremely late. This is ridiculous!": "ANGRY",
        }
        for message, expected in cases.items():
            mock_post.return_value.status_code = 200
            mock_post.return_value.raise_for_status.return_value = None
            mock_post.return_value.json.return_value = {
                "choices": [
                    {
                        "message": {
                            "content": f'{{"sentiment": "{expected}", "confidence": 0.94}}'
                        }
                    }
                ]
            }
            with self.settings(NVIDIA_API_KEY="test-key"):
                result = analyze_sentiment(message)
            self.assertEqual(result["sentiment"], expected)

    @patch("chatbot.services.sentiment_service.requests.post", side_effect=Exception("down"))
    def test_nvidia_failure_falls_back_to_neutral(self, _mock) -> None:
        with self.settings(NVIDIA_API_KEY="test-key"):
            result = analyze_sentiment("This is ridiculous")
        self.assertEqual(result["sentiment"], "NEUTRAL")
