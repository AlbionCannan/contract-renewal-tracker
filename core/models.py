from django.conf import settings
from django.db import models
from django.utils import timezone


class Organization(models.Model):
    name = models.CharField(max_length=120, unique=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name


class Membership(models.Model):
    ROLE_CHOICES = [
        ("owner", "Owner"),
        ("admin", "Admin"),
        ("member", "Member"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    role = models.CharField(
        max_length=20, choices=ROLE_CHOICES, default="member")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ("user", "organization")

    def __str__(self):
        return f"{self.user} @ {self.organization} ({self.role})"


class Contract(models.Model):
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, null=True, blank=True
    )

    vendor_name = models.CharField(max_length=120)
    service_name = models.CharField(max_length=120, blank=True)

    owner_email = models.EmailField()

    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=8, default="USD")

    start_date = models.DateField(null=True, blank=True)
    renewal_date = models.DateField()
    cancel_by_date = models.DateField(null=True, blank=True)

    notes = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        org = self.organization.name if self.organization else "NoOrg"
        return f"[{org}] {self.vendor_name} – renews {self.renewal_date}"


class ReminderLog(models.Model):
    contract = models.ForeignKey(
        Contract, on_delete=models.CASCADE, related_name="reminders"
    )
    sent_at = models.DateTimeField(default=timezone.now)
    days_before = models.IntegerField()
    to_email = models.EmailField()
    subject = models.CharField(max_length=200)

    def __str__(self):
        return f"{self.contract.vendor_name} - {self.days_before}d - {self.sent_at:%Y-%m-%d}"
