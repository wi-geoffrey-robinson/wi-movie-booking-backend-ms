from django.contrib import admin  # noqa
from django.contrib.admin.models import LogEntry
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from api.models import Movie, Studio, User

# Register your models here.


@admin.register(LogEntry)
class LogEntryAdmin(admin.ModelAdmin):
    list_display = [
        "action_time",
        "user",
        "content_type",
        "object_repr",
        "action_flag",
    ]
    list_filter = ["action_time", "action_flag", "content_type"]
    search_fields = ["user__username", "object_repr", "change_message"]
    readonly_fields = [
        "action_time",
        "user",
        "content_type",
        "object_id",
        "object_repr",
        "action_flag",
        "change_message",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ["username", "email", "role", "studio", "is_staff"]
    list_filter = ["role"]
    # is_staff / is_superuser follow `role`, so they are shown but not editable.
    readonly_fields = ["is_staff", "is_superuser"]
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("Booking app", {"fields": ("role", "studio")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("Booking app", {"fields": ("email", "role", "studio")}),
    )


@admin.register(Studio)
class StudioAdmin(admin.ModelAdmin):
    list_display = ["name", "status", "contact_email", "created_at"]
    list_filter = ["status"]
    search_fields = ["name", "legal_name", "registration_number"]
    actions = ["verify_studios", "suspend_studios"]

    @staticmethod
    def _set_status(queryset, status):
        # save() rather than queryset.update(): update() skips post_save, and
        # post_save is what publishes the Kafka message (see api/signals.py).
        count = 0
        for studio in queryset:
            studio.status = status
            studio.save(update_fields=["status", "updated_at"])
            count += 1
        return count

    @admin.action(description="Verify selected studios")
    def verify_studios(self, request, queryset):
        updated = self._set_status(queryset, Studio.Status.VERIFIED)
        self.message_user(request, f"{updated} studio(s) verified.")

    @admin.action(description="Suspend selected studios")
    def suspend_studios(self, request, queryset):
        updated = self._set_status(queryset, Studio.Status.SUSPENDED)
        self.message_user(request, f"{updated} studio(s) suspended.")


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ["title", "status", "studio", "language", "release_date"]
    list_filter = ["status", "studio", "language"]
    search_fields = ["title"]
