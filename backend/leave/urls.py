from django.shortcuts import render
from django.urls import path
from rest_framework.permissions import AllowAny
from rest_framework.routers import APIRootView, DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    LeavePolicyViewSet,
    LeaveRequestViewSet,
    LoginView,
    PasswordResetRequestViewSet,
    PublicHolidayViewSet,
    SystemSettingViewSet,
    UpcomingEventViewSet,
    UserManagementViewSet,
    change_password,
    forgot_password,
    leave_entitlements,
    profile_picture,
)


class PublicAPIRootView(APIRootView):
    permission_classes = (AllowAny,)

    endpoint_details = {
        "leave-requests": (
            "Leave requests",
            "Submit time off and follow request decisions.",
            "Employees and HR",
            "Leave management",
        ),
        "users": (
            "People and accounts",
            "Manage employee accounts, roles, and active status.",
            "HR only",
            "People",
        ),
        "password-reset-requests": (
            "Password help",
            "Review password-help requests and issue temporary passwords.",
            "HR only",
            "People",
        ),
        "public-holidays": (
            "Public holidays",
            "View and maintain the organization's holiday calendar.",
            "Signed-in users",
            "Configuration",
        ),
        "leave-policy": (
            "Leave policy",
            "Review and manage leave entitlement settings.",
            "Signed-in users",
            "Configuration",
        ),
        "system-settings": (
            "System settings",
            "Read and update application-wide settings.",
            "HR only",
            "Configuration",
        ),
        "upcoming-events": (
            "Upcoming events",
            "Share and maintain events visible to employees.",
            "Signed-in users",
            "Communication",
        ),
    }

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        if request.accepted_renderer.format != "api":
            return response

        endpoints = []
        for endpoint_id, url in response.data.items():
            title, description, access, category = self.endpoint_details[endpoint_id]
            endpoints.append(
                {
                    "title": title,
                    "description": description,
                    "access": access,
                    "category": category,
                    "url": url,
                }
            )

        return render(
            request,
            "leave/api_root.html",
            {"endpoints": endpoints},
        )


class PublicRootRouter(DefaultRouter):
    APIRootView = PublicAPIRootView


router = PublicRootRouter()
router.register("leave-requests", LeaveRequestViewSet, basename="leave-request")
router.register("users", UserManagementViewSet, basename="user")
router.register("password-reset-requests", PasswordResetRequestViewSet, basename="password-reset-request")
router.register("public-holidays", PublicHolidayViewSet, basename="public-holiday")
router.register("leave-policy", LeavePolicyViewSet, basename="leave-policy")
router.register("system-settings", SystemSettingViewSet, basename="system-setting")
router.register("upcoming-events", UpcomingEventViewSet, basename="upcoming-event")

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="refresh"),
    path("auth/forgot-password/", forgot_password, name="forgot-password"),
    path("auth/change-password/", change_password, name="change-password"),
    path("auth/profile-picture/", profile_picture, name="profile-picture"),
    path("leave-entitlements/", leave_entitlements, name="leave-entitlements"),
] + router.urls
