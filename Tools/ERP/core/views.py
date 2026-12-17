from uuid import uuid4

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from catalog.models import Release

from .forms import RegistrationForm
from .models import AuditEvent, Membership, Workspace


@transaction.atomic
def register(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        base_slug = slugify(f"{user.username}-builds") or "builder"
        slug = base_slug
        if Workspace.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{uuid4().hex[:8]}"
        workspace = Workspace.objects.create(
            name=form.cleaned_data["workspace_name"] or f"{user.username}'s builds",
            slug=slug,
        )
        Membership.objects.create(workspace=workspace, user=user, role=Membership.Role.OWNER)
        AuditEvent.objects.create(
            workspace=workspace,
            actor=user,
            action="workspace.created",
            entity_type="workspace",
            entity_id=str(workspace.pk),
        )
        login(request, user)
        return redirect("core:dashboard")
    return render(request, "core/register.html", {"form": form})


@login_required
def dashboard(request):
    memberships = Membership.objects.filter(user=request.user).select_related("workspace")
    releases = Release.objects.filter(status=Release.Status.PUBLISHED)[:5]
    return render(
        request,
        "core/dashboard.html",
        {"memberships": memberships, "recent_releases": releases},
    )


@login_required
def workspace_detail(request, slug):
    workspace = get_object_or_404(Workspace, slug=slug)
    if not Membership.objects.filter(workspace=workspace, user=request.user).exists():
        raise Http404
    events = AuditEvent.objects.filter(workspace=workspace)[:20]
    return render(request, "core/workspace.html", {"workspace": workspace, "events": events})
