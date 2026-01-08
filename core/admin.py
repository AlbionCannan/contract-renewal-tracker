import csv
import io
from datetime import datetime

from django.contrib import admin, messages
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import path

from .forms import ContractCSVImportForm
from .models import Contract, ReminderLog, Organization, Membership


def user_orgs(user):
    return Organization.objects.filter(membership__user=user).distinct()


def default_org_for_user(user):
    return user_orgs(user).first()


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    list_display = ("name", "created_at")


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "organization", "role", "created_at")
    list_filter = ("role", "organization")
    search_fields = ("user__username", "user__email", "organization__name")


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = (
        "vendor_name",
        "service_name",
        "organization",
        "renewal_date",
        "cancel_by_date",
        "amount",
        "currency",
        "is_active",
    )
    list_filter = ("is_active", "currency", "organization")
    search_fields = ("vendor_name", "service_name", "owner_email")
    ordering = ("renewal_date",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(organization__in=user_orgs(request.user))

    def save_model(self, request, obj, form, change):
        # If a normal user creates a contract, auto-assign their default org
        if not request.user.is_superuser and obj.organization is None:
            obj.organization = default_org_for_user(request.user)
        super().save_model(request, obj, form, change)

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path(
                "import-csv/",
                self.admin_site.admin_view(self.import_csv),
                name="contracts_import_csv",
            ),
        ]
        return my_urls + urls

    def import_csv(self, request):
        if request.method == "POST":
            form = ContractCSVImportForm(request.POST, request.FILES)
            if form.is_valid():
                org = default_org_for_user(
                    request.user) if not request.user.is_superuser else None
                if not request.user.is_superuser and org is None:
                    messages.error(
                        request, "You must belong to an Organization before importing.")
                    return HttpResponseRedirect(".")

                f = form.cleaned_data["csv_file"]
                data = f.read().decode("utf-8")
                reader = csv.DictReader(io.StringIO(data))

                created = 0
                for row in reader:
                    vendor_name = (row.get("vendor_name") or "").strip()
                    owner_email = (row.get("owner_email") or "").strip()
                    renewal_date_raw = (row.get("renewal_date") or "").strip()

                    if not vendor_name or not owner_email or not renewal_date_raw:
                        continue

                    renewal_date = datetime.strptime(
                        renewal_date_raw, "%Y-%m-%d").date()

                    Contract.objects.create(
                        organization=org,  # superusers can edit later
                        vendor_name=vendor_name,
                        service_name=(row.get("service_name") or "").strip(),
                        owner_email=owner_email,
                        amount=row.get("amount") or 0,
                        currency=(row.get("currency") or "USD").strip(),
                        renewal_date=renewal_date,
                        cancel_by_date=row.get("cancel_by_date") or None,
                        start_date=row.get("start_date") or None,
                        notes=(row.get("notes") or "").strip(),
                        is_active=(str(row.get("is_active")
                                   or "true").lower() != "false"),
                    )
                    created += 1

                messages.success(request, f"Imported {created} contract(s).")
                return HttpResponseRedirect("../")
        else:
            form = ContractCSVImportForm()

        context = {"form": form, "title": "Import Contracts from CSV"}
        return render(request, "admin/csv_form.html", context)


@admin.register(ReminderLog)
class ReminderLogAdmin(admin.ModelAdmin):
    list_display = ("contract", "to_email",
                    "days_before", "sent_at", "subject")
    list_filter = ("days_before",)
