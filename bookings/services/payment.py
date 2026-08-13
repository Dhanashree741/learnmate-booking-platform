import logging

import requests

logger = logging.getLogger(__name__)


class PaymentService:

    def __init__(self):
        self.url = "https://httpbin.org/post"

    def create_payment(self, amount, booking_id):
        payload = {
            "amount": str(amount),
            "booking_id": str(booking_id),
        }

        try:
            response = requests.post(
                self.url,
                json=payload,
                timeout=5,
            )

            response.raise_for_status()

            data = response.json()

            logger.info(
                "Payment request successful for booking %s",
                booking_id,
            )

            return {
                "success": True,
                "payment_reference": f"mock_{booking_id}",
                "response": data,
            }

        except requests.Timeout:
            logger.exception(
                "Payment request timed out for booking %s",
                booking_id,
            )

            return {
                "success": False,
                "error": "Payment service timed out.",
            }

        except requests.RequestException:
            logger.exception(
                "Payment request failed for booking %s",
                booking_id,
            )

            return {
                "success": False,
                "error": "Payment service unavailable.",
            }