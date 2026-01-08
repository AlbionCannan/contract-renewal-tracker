from django.utils import timezone
from django.core.mail import send_mail

from .models import Contract, ReminderLog

REMINDER_DAYS = [30, 14, 7, 1]


def send_due_reminders():
    today = timezone.localdate()
    sent_count = 0

    for contract in Contract.objects.filter(is_active=True):
        days_left = (contract.renewal_date - today).days

        if days_left not in REMINDER_DAYS:
            continue

        # prevent duplicates: only send once per (contract, days_left)
        if ReminderLog.objects.filter(contract=contract, days_before=days_left).exists():
            continue

        subject = f"Renewal reminder: {contract.vendor_name} in {days_left} day(s)"
        body = (
            f"Vendor: {contract.vendor_name}\n"
            f"Service: {contract.service_name or '-'}\n"
            f"Renewal date: {contract.renewal_date}\n"
            f"Cancel-by date: {contract.cancel_by_date or '-'}\n"
            f"Amount: {contract.amount} {contract.currency}\n\n"
            f"Notes:\n{contract.notes or '-'}"
        )

        send_mail(subject, body, None, [contract.owner_email])

        ReminderLog.objects.create(
            contract=contract,
            days_before=days_left,
            to_email=contract.owner_email,
            subject=subject,
        )
        sent_count += 1

    return sent_count
