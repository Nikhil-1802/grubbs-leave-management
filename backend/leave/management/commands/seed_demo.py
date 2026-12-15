from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from leave.models import LeaveRequest


class Command(BaseCommand):
    help = "Seeds repeatable demo users and leave requests"

    def handle(self, *args, **options):
        User = get_user_model()
        manager, _ = User.objects.get_or_create(
            username="manager",
            defaults={
                "first_name": "Morgan",
                "last_name": "Lee",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        manager.set_password("Demo!Manager123")
        manager.is_staff = True
        manager.is_superuser = True
        manager.first_name = "Morgan"
        manager.last_name = "Lee"
        manager.save()

        employees = [
            ("alex", "Alex", "Rivera"),
            ("sam", "Sam", "Patel"),
        ]
        for username, first_name, last_name in employees:
            employee, _ = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first_name, "last_name": last_name},
            )
            employee.set_password("Demo!Employee123")
            employee.is_staff = False
            employee.is_superuser = False
            employee.first_name = first_name
            employee.last_name = last_name
            employee.save()

        alex = User.objects.get(username="alex")
        if not LeaveRequest.objects.filter(employee=alex).exists():
            today = date.today()
            LeaveRequest.objects.create(
                employee=alex,
                start_date=today + timedelta(days=14),
                end_date=today + timedelta(days=16),
                leave_type="Annual",
                reason="Family trip",
                status=LeaveRequest.Status.PENDING,
            )

        sam = User.objects.get(username="sam")
        if not LeaveRequest.objects.filter(employee=sam).exists():
            today = date.today()
            LeaveRequest.objects.create(
                employee=sam,
                start_date=today + timedelta(days=7),
                end_date=today + timedelta(days=7),
                leave_type="Personal",
                reason="Appointment",
                status=LeaveRequest.Status.APPROVED,
                manager_note="Approved",
                reviewed_by=manager,
                reviewed_at=timezone.now(),
            )

        self.stdout.write(self.style.SUCCESS("Demo users and leave requests seeded"))
