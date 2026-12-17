from django.db import models


class Part(models.Model):
    identity_key = models.CharField(max_length=512, unique=True)
    description = models.CharField(max_length=500, blank=True)
    part_type = models.CharField(max_length=80, blank=True)
    customer_part_number = models.CharField(max_length=200, blank=True)
    vendor_part_numbers = models.JSONField(default=dict, blank=True)
    manual_price = models.DecimalField(
        max_digits=12, decimal_places=4, null=True, blank=True
    )
    price_currency = models.CharField(max_length=3, default="USD")
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.description or self.identity_key


class PartNumber(models.Model):
    registry_key = models.CharField(max_length=512, unique=True)
    part_number = models.CharField(max_length=120, db_index=True)
    revision = models.CharField(max_length=24)
    description = models.CharField(max_length=500, blank=True)
    category = models.CharField(max_length=80, blank=True)
    descriptor = models.CharField(max_length=120, blank=True)
    chassis = models.CharField(max_length=80, blank=True)
    history = models.JSONField(default=list, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["part_number", "registry_key"], name="unique_part_number_registry_key"
            )
        ]

    def __str__(self):
        return self.part_number


class Release(models.Model):
    class Status(models.TextChoices):
        IMPORTED = "imported", "Imported"
        PUBLISHED = "published", "Published"
        WITHDRAWN = "withdrawn", "Withdrawn"

    key = models.CharField(max_length=120, unique=True)
    chassis = models.CharField(max_length=80)
    revision = models.CharField(max_length=24)
    source_tag = models.CharField(max_length=120, blank=True)
    source_url = models.URLField(max_length=500, blank=True)
    source_hash = models.CharField(max_length=64)
    manifest = models.JSONField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.IMPORTED)
    imported_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["chassis", "-revision"]

    @property
    def variants(self):
        artifacts = self.manifest.get("artifacts", {})
        names = set(artifacts.get("variants", {}))
        names.update(artifacts.get("builds", {}))
        if artifacts.get("vendor_boms", {}).get("consolidated"):
            names.add("base")
        return sorted(names)

    @property
    def build_variants(self):
        return self.manifest.get("artifacts", {}).get("build_variants", [])

    @property
    def price_estimate(self):
        return self.manifest.get("artifacts", {}).get("price_estimate", {})

    def __str__(self):
        return self.key


class BomLine(models.Model):
    release = models.ForeignKey(Release, on_delete=models.CASCADE, related_name="bom_lines")
    variant = models.CharField(max_length=80, default="base")
    position = models.PositiveIntegerField()
    quantity = models.DecimalField(max_digits=12, decimal_places=4)
    order_quantity = models.DecimalField(
        max_digits=12, decimal_places=4, null=True, blank=True
    )
    pack_size = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    internal_part_number = models.CharField(max_length=120, blank=True)
    description = models.CharField(max_length=500, blank=True)
    customer_part_number = models.CharField(max_length=200, blank=True)
    manufacturer_part_number = models.CharField(max_length=300, blank=True)
    vendor = models.CharField(max_length=120, blank=True)
    vendor_part_number = models.CharField(max_length=300, blank=True)
    unit_price = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    line_total = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)

    class Meta:
        ordering = ["variant", "position"]
        constraints = [
            models.UniqueConstraint(
                fields=["release", "variant", "position"], name="unique_release_bom_position"
            )
        ]

    def __str__(self):
        return self.internal_part_number or self.description


class GuideDocument(models.Model):
    release = models.ForeignKey(Release, on_delete=models.CASCADE, related_name="guide_documents")
    doc_id = models.CharField(max_length=160)
    version = models.CharField(max_length=40)
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    source_path = models.CharField(max_length=500)
    body = models.TextField()
    content_html = models.TextField()
    nav_order = models.IntegerField(default=0)
    step_order = models.PositiveIntegerField(null=True, blank=True)
    is_index = models.BooleanField(default=False)

    class Meta:
        ordering = ["nav_order", "doc_id"]
        constraints = [
            models.UniqueConstraint(fields=["release", "doc_id"], name="unique_release_document")
        ]

    def __str__(self):
        return f"{self.doc_id} v{self.version}"
