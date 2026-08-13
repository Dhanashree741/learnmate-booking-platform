from rest_framework import serializers

from .models import (
    BookingRequest,
    LSAProfile,
    Parent,
)


class LSASearchSerializer(serializers.ModelSerializer):
    skills = serializers.StringRelatedField(many=True)

    class Meta:
        model = LSAProfile
        fields = [
            "id",
            "name",
            "email",
            "bio",
            "hourly_rate",
            "is_active",
            "skills",
        ]


class BookingCreateSerializer(serializers.ModelSerializer):
    parent_id = serializers.UUIDField(write_only=True)
    lsa_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = BookingRequest
        fields = [
            "parent_id",
            "lsa_id",
            "start_time",
            "end_time",
        ]

    def validate(self, attrs):
        parent_id = attrs["parent_id"]
        lsa_id = attrs["lsa_id"]
        start_time = attrs["start_time"]
        end_time = attrs["end_time"]

        # Check parent
        if not Parent.objects.filter(id=parent_id).exists():
            raise serializers.ValidationError(
                {"parent_id": "Parent does not exist."}
            )

        # Check LSA
        try:
            lsa = LSAProfile.objects.get(id=lsa_id)
        except LSAProfile.DoesNotExist:
            raise serializers.ValidationError(
                {"lsa_id": "LSA does not exist."}
            )

        # Check whether LSA is active
        if not lsa.is_active:
            raise serializers.ValidationError(
                {"lsa_id": "This LSA is currently inactive."}
            )

        # Check time range
        if end_time <= start_time:
            raise serializers.ValidationError(
                {"end_time": "End time must be after start time."}
            )

        # Check overlapping bookings
        overlapping_booking = BookingRequest.objects.filter(
            lsa=lsa,
            start_time__lt=end_time,
            end_time__gt=start_time,
            status__in=[
                BookingRequest.BookingStatus.PENDING_PAYMENT,
                BookingRequest.BookingStatus.CONFIRMED,
            ],
        ).exists()

        if overlapping_booking:
            raise serializers.ValidationError(
                {
                    "booking": (
                        "This LSA is already booked during the "
                        "requested time."
                    )
                }
            )

        return attrs
    
    
class PaymentWebhookSerializer(serializers.Serializer):
    payment_reference = serializers.CharField()
    status = serializers.ChoiceField(
        choices=[
            "SUCCESS",
            "FAILED",
        ]
    )