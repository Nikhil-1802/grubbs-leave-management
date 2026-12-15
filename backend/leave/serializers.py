from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import LeaveRequest

User = get_user_model()


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = "manager" if user.is_staff else "employee"
        token["name"] = user.get_full_name() or user.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = {
            "id": self.user.id,
            "username": self.user.username,
            "name": self.user.get_full_name() or self.user.username,
            "role": "manager" if self.user.is_staff else "employee",
        }
        return data


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.get_full_name", read_only=True)
    employee_username = serializers.CharField(source="employee.username", read_only=True)
    reviewer_name = serializers.CharField(source="reviewed_by.get_full_name", read_only=True)
    duration_days = serializers.SerializerMethodField()

    class Meta:
        model = LeaveRequest
        fields = (
            "id",
            "employee",
            "employee_name",
            "employee_username",
            "start_date",
            "end_date",
            "leave_type",
            "reason",
            "status",
            "manager_note",
            "reviewed_by",
            "reviewer_name",
            "reviewed_at",
            "duration_days",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "employee",
            "status",
            "reviewed_by",
            "reviewed_at",
            "created_at",
            "updated_at",
        )

    def get_duration_days(self, obj):
        return (obj.end_date - obj.start_date).days + 1

    def validate(self, attrs):
        start = attrs.get("start_date")
        end = attrs.get("end_date")
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": "End date must be on or after start date."})
        if start and start < timezone.localdate():
            raise serializers.ValidationError({"start_date": "Start date cannot be in the past."})

        if start and end:
            request = self.context.get("request")
            overlaps = LeaveRequest.objects.filter(
                employee=request.user,
                status__in=(LeaveRequest.Status.PENDING, LeaveRequest.Status.APPROVED),
                start_date__lte=end,
                end_date__gte=start,
            )
            if overlaps.exists():
                raise serializers.ValidationError(
                    {"non_field_errors": "An existing pending or approved request overlaps these dates."}
                )
        return attrs


class DecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=("approved", "rejected"))
    manager_note = serializers.CharField(required=False, allow_blank=True, max_length=500)
