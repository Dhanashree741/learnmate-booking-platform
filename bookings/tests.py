from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from .models import (
    BookingRequest,
    LSAProfile,
    Parent,
    Payment,
    Skill,
)


class BookingAPITestCase(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.parent = Parent.objects.create(
            name="Test Parent",
            email="parent@test.com",
            phone="9999999999",
        )

        self.skill = Skill.objects.create(
            name="ADHD Support"
        )

        self.lsa = LSAProfile.objects.create(
            name="Test LSA",
            email="lsa@test.com",
            bio="Test LSA profile",
            hourly_rate=Decimal("900.00"),
            is_active=True,
        )

        self.lsa.skills.add(self.skill)

        self.start_time = timezone.now() + timedelta(days=1)
        self.end_time = self.start_time + timedelta(hours=1)

    def create_booking_payload(self):
        return {
            "parent_id": str(self.parent.id),
            "lsa_id": str(self.lsa.id),
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
        }

    @patch("bookings.views.PaymentService.create_payment")
    def test_successful_booking(self, mock_payment):
        mock_payment.return_value = {
            "success": True,
            "payment_reference": "mock_test_payment",
            "response": {},
        }

        response = self.client.post(
            "/api/v1/bookings/",
            self.create_booking_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            response.data["booking_status"],
            "PENDING_PAYMENT",
        )

        self.assertEqual(
            response.data["payment_status"],
            "PENDING",
        )

        self.assertTrue(
            BookingRequest.objects.filter(
                parent=self.parent,
                lsa=self.lsa,
            ).exists()
        )

        self.assertTrue(
            Payment.objects.filter(
                payment_reference="mock_test_payment"
            ).exists()
        )

    def test_invalid_time_range(self):
        payload = self.create_booking_payload()

        payload["end_time"] = self.start_time.isoformat()

        response = self.client.post(
            "/api/v1/bookings/",
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn(
            "end_time",
            response.data,
        )

    @patch("bookings.views.PaymentService.create_payment")
    def test_overlapping_booking_is_rejected(
        self,
        mock_payment,
    ):
        mock_payment.return_value = {
            "success": True,
            "payment_reference": "mock_first_payment",
            "response": {},
        }

        first_response = self.client.post(
            "/api/v1/bookings/",
            self.create_booking_payload(),
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
        )

        second_response = self.client.post(
            "/api/v1/bookings/",
            self.create_booking_payload(),
            format="json",
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn(
            "booking",
            second_response.data,
        )

    def test_lsa_search(self):
        response = self.client.get(
            "/api/v1/lsas/search/",
            {"skill": "ADHD Support"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            1,
        )

        self.assertEqual(
            response.data[0]["name"],
            "Test LSA",
        )

    def test_lsa_search_requires_skill(self):
        response = self.client.get(
            "/api/v1/lsas/search/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            response.data["error"],
            "skill query parameter is required",
        )

    @patch("bookings.views.PaymentService.create_payment")
    def test_payment_webhook_success(
        self,
        mock_payment,
    ):
        mock_payment.return_value = {
            "success": True,
            "payment_reference": "mock_webhook_payment",
            "response": {},
        }

        booking_response = self.client.post(
            "/api/v1/bookings/",
            self.create_booking_payload(),
            format="json",
        )

        self.assertEqual(
            booking_response.status_code,
            status.HTTP_201_CREATED,
        )

        payment_reference = booking_response.data[
            "payment_reference"
        ]

        response = self.client.post(
            "/api/v1/payments/webhook/",
            {
                "payment_reference": payment_reference,
                "status": "SUCCESS",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        booking = BookingRequest.objects.get(
            id=booking_response.data["booking_id"]
        )

        payment = Payment.objects.get(
            id=booking_response.data["payment_id"]
        )

        self.assertEqual(
            booking.status,
            BookingRequest.BookingStatus.CONFIRMED,
        )

        self.assertEqual(
            payment.status,
            Payment.PaymentStatus.SUCCESS,
        )

    @patch("bookings.views.PaymentService.create_payment")
    def test_payment_webhook_failure(
        self,
        mock_payment,
    ):
        mock_payment.return_value = {
            "success": True,
            "payment_reference": "mock_failed_payment",
            "response": {},
        }

        booking_response = self.client.post(
            "/api/v1/bookings/",
            self.create_booking_payload(),
            format="json",
        )

        payment_reference = booking_response.data[
            "payment_reference"
        ]

        response = self.client.post(
            "/api/v1/payments/webhook/",
            {
                "payment_reference": payment_reference,
                "status": "FAILED",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        booking = BookingRequest.objects.get(
            id=booking_response.data["booking_id"]
        )

        self.assertEqual(
            booking.status,
            BookingRequest.BookingStatus.CANCELLED,
        )