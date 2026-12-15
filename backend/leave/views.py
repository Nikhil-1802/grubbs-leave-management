from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import LeaveRequest
from .permissions import IsEmployee, IsManager
from .serializers import (
    DecisionSerializer,
    LeaveRequestSerializer,
    LoginSerializer,
)


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = (AllowAny,)


class LeaveRequestViewSet(viewsets.ModelViewSet):
    serializer_class = LeaveRequestSerializer
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return LeaveRequest.objects.select_related("employee", "reviewed_by").all()
        return LeaveRequest.objects.select_related("employee", "reviewed_by").filter(employee=user)

    def get_permissions(self):
        if self.action == "create":
            return [IsEmployee()]
        return super().get_permissions()

    def perform_create(self, serializer):
        serializer.save(employee=self.request.user)

    @action(detail=True, methods=["post"], permission_classes=[IsManager])
    def decide(self, request, pk=None):
        leave = self.get_object()
        serializer = DecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if leave.status != LeaveRequest.Status.PENDING:
            return Response(
                {"detail": "This request has already been reviewed."},
                status=status.HTTP_409_CONFLICT,
            )

        leave.status = serializer.validated_data["decision"]
        leave.manager_note = serializer.validated_data.get("manager_note", "")
        leave.reviewed_by = request.user
        leave.reviewed_at = timezone.now()
        leave.save(update_fields=[
            "status",
            "manager_note",
            "reviewed_by",
            "reviewed_at",
            "updated_at",
        ])
        return Response(LeaveRequestSerializer(leave).data)
