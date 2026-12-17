from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import AuditEvent, Membership, Workspace


class RegistrationTests(TestCase):
    def test_registration_creates_isolated_personal_workspace_and_audit_event(self):
        response = self.client.post(
            reverse("core:register"),
            {
                "username": "builder",
                "email": "builder@example.com",
                "workspace_name": "My inverter build",
                "password1": "a-strong-local-password",
                "password2": "a-strong-local-password",
            },
        )

        self.assertRedirects(response, reverse("core:dashboard"))
        user = User.objects.get(username="builder")
        workspace = Workspace.objects.get(name="My inverter build")
        self.assertEqual(workspace.kind, Workspace.Kind.PERSONAL)
        self.assertTrue(
            Membership.objects.filter(
                user=user, workspace=workspace, role=Membership.Role.OWNER
            ).exists()
        )
        self.assertTrue(
            AuditEvent.objects.filter(
                workspace=workspace, actor=user, action="workspace.created"
            ).exists()
        )

    def test_user_cannot_open_another_users_workspace(self):
        owner = User.objects.create_user("owner", password="password")
        stranger = User.objects.create_user("stranger", password="password")
        workspace = Workspace.objects.create(name="Private", slug="private")
        Membership.objects.create(
            workspace=workspace, user=owner, role=Membership.Role.OWNER
        )
        self.client.force_login(stranger)

        response = self.client.get(reverse("core:workspace_detail", args=[workspace.slug]))

        self.assertEqual(response.status_code, 404)


class AuditEventTests(TestCase):
    def test_events_cannot_be_changed_or_deleted(self):
        event = AuditEvent.objects.create(action="test.created", entity_type="test")
        event.action = "test.changed"
        with self.assertRaises(ValueError):
            event.save()
        with self.assertRaises(ValueError):
            event.delete()

    def test_health_endpoint(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_site_uses_shared_openvvvf_brand_assets(self):
        response = self.client.get(reverse("catalog:release_list"))
        self.assertContains(response, "/static/brand/logo.png")
        self.assertContains(response, "/static/brand/icon.svg")
