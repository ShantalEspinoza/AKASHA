from django.contrib import admin
from .models import OfertaCarga, GrupoOferta, EvaluacionEscenario, ComentarioPiloto


@admin.register(OfertaCarga)
class OfertaCargaAdmin(admin.ModelAdmin):
    list_display = ("id", "institution", "period", "created_by", "created_at")
    list_filter = ("institution", "period")
    readonly_fields = ("institution", "period", "source_sha256", "original_filename", "created_by", "created_at")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(GrupoOferta)
class GrupoOfertaAdmin(admin.ModelAdmin):
    list_display = ("snapshot", "career", "subject_code", "section", "students", "capacity", "teaching_cost_bs")
    list_filter = ("snapshot__institution", "snapshot__period")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(EvaluacionEscenario)
class EvaluacionEscenarioAdmin(admin.ModelAdmin):
    list_display = ("snapshot", "subject_code", "capacity_compatible", "created_at")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ComentarioPiloto)
class ComentarioPilotoAdmin(admin.ModelAdmin):
    list_display = ("snapshot", "helpfulness", "created_at")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
