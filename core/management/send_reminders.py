from django.core.management.base import BaseCommand
from core.reminders import send_due_reminders


class Command(BaseCommand):
    help = "Send renewal reminder emails"

    def handle(self, *args, **kwargs):
        sent = send_due_reminders()
        self.stdout.write(self.style.SUCCESS(f"Reminders sent: {sent}"))
