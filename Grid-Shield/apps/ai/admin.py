from django.contrib import admin

from apps.ai.models import AnomalyFinding, ModelPerformance, ThreatDetection


@admin.register(AnomalyFinding)
class AnomalyFindingAdmin(admin.ModelAdmin):
    list_display = ("detected_at", "severity", "kind", "title", "asset", "status", "score", "organization")
    list_filter = ("kind", "severity", "status", "detector", "organization")
    search_fields = ("title", "description", "asset__name", "asset__asset_id")
    date_hierarchy = "detected_at"
    readonly_fields = ("created_at", "updated_at")


@admin.register(ThreatDetection)
class ThreatDetectionAdmin(admin.ModelAdmin):
    list_display = ("detected_at", "risk_score", "category", "title", "status", "model_name", "organization")
    list_filter = ("category", "status", "model_name", "organization")
    search_fields = ("title", "explanation", "asset__name")
    date_hierarchy = "detected_at"
    readonly_fields = ("created_at",)


@admin.register(ModelPerformance)
class ModelPerformanceAdmin(admin.ModelAdmin):
    list_display = ("trained_at", "model_name", "model_type", "dataset_size", "accuracy", "f1_score")
    list_filter = ("model_name", "model_type")
    search_fields = ("model_name", "model_type")
    date_hierarchy = "trained_at"
