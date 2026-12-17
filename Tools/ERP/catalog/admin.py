from django.contrib import admin

from .models import BomLine, GuideDocument, Part, PartNumber, Release


class ReadOnlyAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Release)
class ReleaseAdmin(ReadOnlyAdmin):
    list_display = ["key", "chassis", "revision", "status", "imported_at", "published_at"]
    list_filter = ["status", "chassis"]


@admin.register(Part)
class PartAdmin(ReadOnlyAdmin):
    list_display = ["identity_key", "description", "part_type", "customer_part_number"]
    search_fields = ["identity_key", "description", "customer_part_number"]


@admin.register(PartNumber)
class PartNumberAdmin(ReadOnlyAdmin):
    list_display = ["part_number", "revision", "description", "chassis"]
    search_fields = ["part_number", "description", "registry_key"]


@admin.register(BomLine)
class BomLineAdmin(ReadOnlyAdmin):
    list_display = ["release", "variant", "internal_part_number", "description", "quantity"]
    list_filter = ["release", "variant"]


@admin.register(GuideDocument)
class GuideDocumentAdmin(ReadOnlyAdmin):
    list_display = ["release", "doc_id", "version", "title", "step_order"]
