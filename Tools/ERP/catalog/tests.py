import json
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import AuditEvent, Membership, Workspace

from .models import GuideDocument, Part, PartNumber, Release
from .services import ReleaseImportError, import_release


class ImportFixtureMixin:
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.repository = Path(self.temporary_directory.name)
        self.settings_override = override_settings(
            RELEASE_STORAGE_ROOT=self.repository / "snapshot-storage"
        )
        self.settings_override.enable()
        release_dir = self.repository / "Data" / "Releases" / "T" / "A"
        release_dir.mkdir(parents=True)
        parts_dir = self.repository / "Data" / "Parts"
        parts_dir.mkdir(parents=True)
        self.manifest_entry = {
            "chassis": "T",
            "rev": "A",
            "source_tag": "T-A",
            "source_url": "https://example.com/T-A",
            "dir": "Data/Releases/T/A",
            "artifacts": {
                "vendor_boms": {"consolidated": "BOMs/Consolidated_BOM.csv"},
                "builds": {
                    "control-automotive": {
                        "consolidated": "Builds/control-automotive/BOMs/Consolidated_BOM.csv"
                    }
                },
                "price_estimate": {"total": "12.50"},
            },
        }
        (self.repository / "Data" / "Releases" / "manifest.json").write_text(
            json.dumps({"CHASSIS-T-A": self.manifest_entry}), encoding="utf-8"
        )
        bom_dir = release_dir / "BOMs"
        bom_dir.mkdir()
        self.bom_path = bom_dir / "Consolidated_BOM.csv"
        self.bom_path.write_text(
            "Quantity,Order Qty,Pack Size,Internal P/N,Description,Vendor,Vendor P/N\n"
            "2,2,,HW-T-RES-10K-A,10k resistor,mouser,71-TEST\n",
            encoding="utf-8",
        )
        build_bom = release_dir / "Builds" / "control-automotive" / "BOMs" / "Consolidated_BOM.csv"
        build_bom.parent.mkdir(parents=True)
        build_bom.write_text(self.bom_path.read_text(encoding="utf-8"), encoding="utf-8")
        (parts_dir / "Database.json").write_text(
            json.dumps(
                {
                    "r_0603|10k": {
                        "description": "10k resistor",
                        "type": "resistor",
                        "customer_part": "CBPN-TEST",
                        "mouser_part": "71-TEST",
                        "manual_price": "0.10",
                    }
                }
            ),
            encoding="utf-8",
        )
        (parts_dir / "Numbers.json").write_text(
            json.dumps(
                {
                    "t|resistor|r_0603|10k": {
                        "part_number": "HW-T-RES-10K-A",
                        "revision": "A",
                        "description": "10k resistor",
                        "history": [{"rev": "A", "note": "created"}],
                    }
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self):
        self.settings_override.disable()
        self.temporary_directory.cleanup()


class ReleaseImportTests(ImportFixtureMixin, TestCase):
    def test_import_loads_release_bom_parts_and_part_numbers(self):
        release, created = import_release(self.repository, "CHASSIS-T-A")

        self.assertTrue(created)
        self.assertEqual(release.status, Release.Status.IMPORTED)
        self.assertEqual(release.bom_lines.count(), 2)
        self.assertEqual(release.bom_lines.get(variant="base").quantity, 2)
        self.assertEqual(release.bom_lines.filter(variant="control-automotive").count(), 1)
        self.assertIn("control-automotive", release.variants)
        self.assertEqual(Part.objects.get().identity_key, "r_0603|10k")
        self.assertEqual(PartNumber.objects.get().part_number, "HW-T-RES-10K-A")

    def test_reimport_is_idempotent(self):
        release, _ = import_release(self.repository, "CHASSIS-T-A")
        imported_again, created = import_release(self.repository, "CHASSIS-T-A")

        self.assertFalse(created)
        self.assertEqual(release.pk, imported_again.pk)
        self.assertEqual(Release.objects.count(), 1)
        self.assertEqual(Part.objects.count(), 1)

    def test_changed_content_cannot_replace_existing_snapshot(self):
        import_release(self.repository, "CHASSIS-T-A")
        self.bom_path.write_text(
            self.bom_path.read_text(encoding="utf-8").replace("2,2,", "3,3,"),
            encoding="utf-8",
        )

        with self.assertRaises(ReleaseImportError):
            import_release(self.repository, "CHASSIS-T-A")

        self.assertEqual(Release.objects.get().bom_lines.get(variant="base").quantity, 2)


class ReleaseVisibilityTests(TestCase):
    def setUp(self):
        self.release = Release.objects.create(
            key="CHASSIS-T-A",
            chassis="T",
            revision="A",
            source_hash="a" * 64,
            manifest={"artifacts": {}},
        )

    def test_unpublished_release_is_not_public(self):
        response = self.client.get(reverse("catalog:release_detail", args=[self.release.key]))
        self.assertEqual(response.status_code, 404)

    def test_only_release_manager_or_superuser_can_publish(self):
        builder = User.objects.create_user("builder", password="password")
        staff = User.objects.create_user("staff", password="password")
        workspace = Workspace.objects.create(name="Staff", slug="staff", kind=Workspace.Kind.STAFF)
        Membership.objects.create(
            workspace=workspace, user=staff, role=Membership.Role.RELEASE_MANAGER
        )

        self.client.force_login(builder)
        forbidden = self.client.post(reverse("catalog:publish_release", args=[self.release.key]))
        self.assertEqual(forbidden.status_code, 404)

        self.client.force_login(staff)
        published = self.client.post(reverse("catalog:publish_release", args=[self.release.key]))
        self.assertRedirects(
            published, reverse("catalog:release_detail", args=[self.release.key])
        )
        self.release.refresh_from_db()
        self.assertEqual(self.release.status, Release.Status.PUBLISHED)
        self.assertTrue(
            AuditEvent.objects.filter(
                actor=staff, action="release.published", entity_id=self.release.key
            ).exists()
        )


class RealC2ImportTests(TestCase):
    def test_real_c2_release_import_and_public_guide(self):
        with tempfile.TemporaryDirectory() as storage, override_settings(RELEASE_STORAGE_ROOT=storage):
            release, created = import_release(settings.REPOSITORY_ROOT, "CHASSIS-C2-C")

            self.assertTrue(created)
            self.assertEqual(release.bom_lines.filter(variant="base").count(), 118)
            self.assertEqual(release.bom_lines.filter(variant="standard").count(), 118)
            self.assertEqual(release.bom_lines.filter(variant="generous").count(), 118)
            self.assertEqual(release.guide_documents.filter(step_order__isnull=False).count(), 16)
            preparation = GuideDocument.objects.get(release=release, doc_id="OV-C2-AG-01")
            self.assertIn("Workspace.jpg", preparation.content_html)
            self.assertIn(
                "/catalog/releases/CHASSIS-C2-C/assets/Docs/", preparation.content_html
            )

            release.status = Release.Status.PUBLISHED
            release.save(update_fields=["status"])
            response = self.client.get(
                reverse("catalog:guide_detail", args=[release.key, preparation.doc_id])
            )
            self.assertContains(response, "Preparation")

            asset_url = reverse(
                "catalog:release_asset",
                args=[
                    release.key,
                    "Docs/Hardware/Power-Stages/C2/Assembly-Guide/3_DC-Link-Capacitor-Board/Workspace.jpg",
                ],
            )
            self.assertEqual(self.client.get(asset_url).status_code, 200)
