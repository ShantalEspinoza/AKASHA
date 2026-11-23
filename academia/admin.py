from django.contrib import admin

from .models import Course, CourseVersion, Institution, InstitutionPolicy, Membership, ReviewEvent


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "institution", "role")
    list_filter = ("institution", "role")


@admin.register(InstitutionPolicy)
class InstitutionPolicyAdmin(admin.ModelAdmin):
    list_display = ("institution", "revision", "title")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "institution", "owner")
    list_filter = ("institution",)


@admin.register(CourseVersion)
class CourseVersionAdmin(admin.ModelAdmin):
    list_display = ("course", "number", "status", "created_at")
    list_filter = ("status",)
    readonly_fields = ("submitted_at", "policy_revision")


@admin.register(ReviewEvent)
class ReviewEventAdmin(admin.ModelAdmin):
    list_display = ("version", "reviewer", "decision", "created_at")
    readonly_fields = ("version", "reviewer", "decision", "note", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
