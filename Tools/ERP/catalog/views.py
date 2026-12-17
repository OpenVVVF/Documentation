from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models import AuditEvent

from .models import BomLine, GuideDocument, Release
from .permissions import can_manage_releases


def _visible_release(request, key):
    release = get_object_or_404(Release, key=key)
    if release.status != Release.Status.PUBLISHED and not can_manage_releases(request.user):
        raise Http404
    return release


def release_list(request):
    releases = Release.objects.all()
    if not can_manage_releases(request.user):
        releases = releases.filter(status=Release.Status.PUBLISHED)
    return render(request, "catalog/release_list.html", {"releases": releases})


def release_detail(request, key):
    release = _visible_release(request, key)
    variants = release.variants
    selected_variant = request.GET.get("variant", "base" if "base" in variants else "")
    if selected_variant not in variants and variants:
        selected_variant = variants[0]
    bom_lines = BomLine.objects.filter(release=release, variant=selected_variant)
    documents = GuideDocument.objects.filter(release=release, step_order__isnull=False)
    consolidated_path = ""
    if selected_variant == "base":
        consolidated_path = release.manifest.get("artifacts", {}).get("vendor_boms", {}).get(
            "consolidated", ""
        )
    else:
        artifacts = release.manifest.get("artifacts", {})
        consolidated_path = artifacts.get("builds", {}).get(selected_variant, {}).get(
            "consolidated", ""
        ) or artifacts.get("variants", {}).get(selected_variant, {}).get("consolidated", "")
    return render(
        request,
        "catalog/release_detail.html",
        {
            "release": release,
            "variants": variants,
            "selected_variant": selected_variant,
            "bom_lines": bom_lines,
            "documents": documents,
            "consolidated_path": consolidated_path,
            "can_manage": can_manage_releases(request.user),
        },
    )


def guide_detail(request, key, doc_id):
    release = _visible_release(request, key)
    document = get_object_or_404(GuideDocument, release=release, doc_id=doc_id)
    documents = list(GuideDocument.objects.filter(release=release, step_order__isnull=False))
    current_index = next(
        (index for index, item in enumerate(documents) if item.pk == document.pk), None
    )
    previous_document = documents[current_index - 1] if current_index else None
    next_document = (
        documents[current_index + 1]
        if current_index is not None and current_index + 1 < len(documents)
        else None
    )
    return render(
        request,
        "catalog/guide_detail.html",
        {
            "release": release,
            "document": document,
            "previous_document": previous_document,
            "next_document": next_document,
        },
    )


def release_asset(request, key, path):
    from django.conf import settings

    release = _visible_release(request, key)
    snapshot_root = Path(settings.RELEASE_STORAGE_ROOT) / release.key
    candidate = (snapshot_root / path).resolve()
    allowed_roots = [
        (snapshot_root / "Data" / "Releases").resolve(),
        (snapshot_root / "Docs").resolve(),
    ]
    if not any(candidate.is_relative_to(root) for root in allowed_roots) or not candidate.is_file():
        raise Http404
    return FileResponse(candidate.open("rb"), as_attachment=path.startswith("Data/Releases/"))


@login_required
@require_POST
def publish_release(request, key):
    if not can_manage_releases(request.user):
        raise Http404
    release = get_object_or_404(Release, key=key)
    if release.status == Release.Status.IMPORTED:
        release.status = Release.Status.PUBLISHED
        release.published_at = timezone.now()
        release.save(update_fields=["status", "published_at"])
        AuditEvent.objects.create(
            actor=request.user,
            action="release.published",
            entity_type="release",
            entity_id=release.key,
            metadata={"source_hash": release.source_hash},
        )
        messages.success(request, f"{release.key} is now public.")
    return redirect("catalog:release_detail", key=release.key)
