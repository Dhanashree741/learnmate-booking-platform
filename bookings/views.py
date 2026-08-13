from django.db import transaction

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BookingRequest, LSAProfile, Payment
from .serializers import (
    BookingCreateSerializer,
    LSASearchSerializer,
    PaymentWebhookSerializer,
)
from .services.payment import PaymentService

class LSASearchView(APIView):

    def get(self, request):
        skill = request.query_params.get("skill")

        if not skill:
            return Response(
                {"error": "skill query parameter is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        lsas = (
            LSAProfile.objects
            .filter(
                is_active=True,
                skills__name__iexact=skill,
            )
            .prefetch_related("skills")
            .distinct()
        )

        serializer = LSASearchSerializer(lsas, many=True)

        return Response(serializer.data)
    

class BookingCreateView(APIView):

    @transaction.atomic
    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        booking = serializer.save(
            parent_id=serializer.validated_data["parent_id"],
            lsa_id=serializer.validated_data["lsa_id"],
        )

        payment_reference = f"pending_{booking.id}"

        payment = Payment.objects.create(
            booking=booking,
            payment_reference=payment_reference,
            amount=booking.lsa.hourly_rate,
            status=Payment.PaymentStatus.PENDING,
        )

        payment_service = PaymentService()

        result = payment_service.create_payment(
            amount=payment.amount,
            booking_id=booking.id,
        )

        if not result["success"]:
            return Response(
                {
                    "error": result["error"],
                    "booking_id": str(booking.id),
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        payment.payment_reference = result["payment_reference"]
        payment.save(update_fields=["payment_reference"])

        return Response(
            {
                "booking_id": str(booking.id),
                "payment_id": str(payment.id),
                "payment_reference": payment.payment_reference,
                "amount": str(payment.amount),
                "booking_status": booking.status,
                "payment_status": payment.status,
            },
            status=status.HTTP_201_CREATED,
        )
        
        
class PaymentWebhookView(APIView):

    authentication_classes = []
    permission_classes = []

    @transaction.atomic
    def post(self, request):
        serializer = PaymentWebhookSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment_reference = serializer.validated_data[
            "payment_reference"
        ]
        payment_status = serializer.validated_data["status"]

        try:
            payment = (
                Payment.objects
                .select_for_update()
                .select_related("booking")
                .get(
                    payment_reference=payment_reference
                )
            )
        except Payment.DoesNotExist:
            return Response(
                {
                    "error": "Payment not found."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        payment.status = payment_status
        payment.save(update_fields=["status"])

        booking = payment.booking

        if payment_status == Payment.PaymentStatus.SUCCESS:
            booking.status = BookingRequest.BookingStatus.CONFIRMED
            booking.save(update_fields=["status"])

        elif payment_status == Payment.PaymentStatus.FAILED:
            booking.status = BookingRequest.BookingStatus.CANCELLED
            booking.save(update_fields=["status"])

        return Response(
            {
                "message": "Payment webhook processed successfully.",
                "payment_reference": payment.payment_reference,
                "payment_status": payment.status,
                "booking_id": str(booking.id),
                "booking_status": booking.status,
            },
            status=status.HTTP_200_OK,
        )