import csv
import hashlib
import json
import posixpath
import shutil
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit, urlunsplit

from bs4 import BeautifulSoup
from django.conf import settings
from django.db import transaction
from django.urls import reverse
from docgen.frontmatter import parse_document
from docgen.site import md_to_html

from .models import BomLine, GuideDocument, Part, PartNumber, Release

GUIDE_ROOTS = {"C2": "Docs/Hardware/Power-Stages/C2/Assembly-Guide"}


class ReleaseImportError(ValueError):
    pass


def _decimal(value):
    if value in {None, ""}:
        return None
    try:
        return Decimal(str(value).replace(",", ""))
    except InvalidOperation as error:
        raise ReleaseImportError(f"Invalid decimal value {value!r}") from error


def _bom_sources(entry):
    artifacts = entry.get("artifacts", {})
    sources = []
    consolidated = artifacts.get("vendor_boms", {}).get("consolidated")
    if consolidated:
        sources.append(("base", consolidated))
    for group in ("builds", "variants"):
        for variant, artifacts_for_variant in artifacts.get(group, {}).items():
            consolidated = artifacts_for_variant.get("consolidated")
            if consolidated:
                sources.append((variant, consolidated))
    return sources


def _source_hash(entry, bom_sources, guide_paths, guide_assets):
    digest = hashlib.sha256()
    digest.update(json.dumps(entry, sort_keys=True).encode("utf-8"))
    for variant, path in bom_sources:
        digest.update(f"bom:{variant}:{path}\n".encode("utf-8"))
        digest.update(path.read_bytes())
    for path in guide_paths:
        digest.update(f"guide:{path}\n".encode("utf-8"))
        digest.update(path.read_bytes())
    for path in guide_assets:
        digest.update(f"guide-asset:{path}\n".encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _render_guide(release_key, document, documents_by_path, source_path):
    soup = BeautifulSoup(md_to_html(document.body), "html.parser")
    source_parent = PurePosixPath(source_path).parent

    for element, attribute in [(node, "src") for node in soup.find_all(src=True)] + [
        (node, "href") for node in soup.find_all(href=True)
    ]:
        original = element.get(attribute, "")
        parsed = urlsplit(original)
        if parsed.scheme or parsed.netloc or original.startswith(("/", "#")):
            continue
        target = posixpath.normpath(str(source_parent / parsed.path))
        target_document = None
        if parsed.path.endswith(".html"):
            if PurePosixPath(target).name == "index.html":
                markdown_path = target[:-10] + "Index.md"
            else:
                markdown_path = target[:-5] + ".md"
            target_document = documents_by_path.get(markdown_path)
        if target_document is not None:
            path = reverse(
                "catalog:guide_detail",
                kwargs={"key": release_key, "doc_id": target_document.doc_id},
            )
        else:
            path = reverse(
                "catalog:release_asset", kwargs={"key": release_key, "path": target}
            )
        element[attribute] = urlunsplit(("", "", path, parsed.query, parsed.fragment))
    return str(soup)


def _import_parts(repository_root):
    database_path = repository_root / "Data" / "Parts" / "Database.json"
    numbers_path = repository_root / "Data" / "Parts" / "Numbers.json"
    database = json.loads(database_path.read_text(encoding="utf-8")) if database_path.exists() else {}
    numbers = json.loads(numbers_path.read_text(encoding="utf-8")) if numbers_path.exists() else {}
    for identity_key, entry in database.items():
        Part.objects.update_or_create(
            identity_key=identity_key,
            defaults={
                "description": entry.get("description", ""),
                "part_type": entry.get("type", ""),
                "customer_part_number": entry.get("customer_part", ""),
                "vendor_part_numbers": {
                    vendor: entry.get(field, "")
                    for vendor, field in {
                        "mouser": "mouser_part",
                        "digikey": "digikey_part",
                        "mcmaster": "mcmaster_part",
                        "sendcutsend": "sendcutsend_id",
                    }.items()
                },
                "manual_price": _decimal(entry.get("manual_price")),
                "price_currency": entry.get("price_currency", "USD"),
                "notes": entry.get("notes", ""),
            },
        )
    for registry_key, entry in numbers.items():
        PartNumber.objects.update_or_create(
            registry_key=registry_key,
            defaults={
                "part_number": entry.get("part_number", ""),
                "revision": entry.get("revision", "A"),
                "description": entry.get("description", ""),
                "category": entry.get("category", ""),
                "descriptor": entry.get("descriptor", ""),
                "chassis": entry.get("chassis", "") or "",
                "history": entry.get("history", []),
            },
        )
    return len(database), len(numbers)


@transaction.atomic
def import_release(repository_root, release_key):
    repository_root = Path(repository_root).resolve()
    manifest_path = repository_root / "Data" / "Releases" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if release_key not in manifest:
        raise ReleaseImportError(f"Unknown release {release_key!r}")
    entry = manifest[release_key]
    release_directory = repository_root / entry["dir"]

    bom_sources = []
    for variant, relative_path in _bom_sources(entry):
        path = release_directory / relative_path
        if not path.is_file():
            raise ReleaseImportError(f"Missing BOM artifact: {path}")
        bom_sources.append((variant, path))

    guide_paths = []
    guide_assets = []
    guide_root = GUIDE_ROOTS.get(entry.get("chassis"))
    if guide_root:
        absolute_guide_root = repository_root / guide_root
        guide_paths = sorted(absolute_guide_root.glob("*/Index.md"))
        guide_assets = sorted(
            path
            for path in absolute_guide_root.rglob("*")
            if path.is_file() and path.name != "Index.md"
        )
        index_path = absolute_guide_root / "Index.md"
        if index_path.is_file():
            guide_paths.insert(0, index_path)

    source_hash = _source_hash(entry, bom_sources, guide_paths, guide_assets)
    existing = Release.objects.filter(key=release_key).first()
    if existing:
        if existing.source_hash != source_hash:
            raise ReleaseImportError(
                f"{release_key} already exists with different content; "
                "publish a new source revision instead of mutating a snapshot"
            )
        if not (Path(settings.RELEASE_STORAGE_ROOT) / existing.key).is_dir():
            raise ReleaseImportError(f"Snapshot storage is missing for {release_key}")
        return existing, False

    snapshot_root = Path(settings.RELEASE_STORAGE_ROOT) / release_key
    try:
        release = Release.objects.create(
            key=release_key,
            chassis=entry.get("chassis", ""),
            revision=entry.get("rev", ""),
            source_tag=entry.get("source_tag", ""),
            source_url=entry.get("source_url", ""),
            source_hash=source_hash,
            manifest=entry,
        )
        for variant, path in bom_sources:
            with path.open(newline="", encoding="utf-8-sig") as source:
                for position, row in enumerate(csv.DictReader(source), start=1):
                    quantity = _decimal(row.get("Quantity"))
                    if quantity is None:
                        raise ReleaseImportError(
                            f"Missing Quantity in {path}, line {position + 1}"
                        )
                    BomLine.objects.create(
                        release=release,
                        variant=variant,
                        position=position,
                        quantity=quantity,
                        order_quantity=_decimal(row.get("Order Qty")),
                        pack_size=_decimal(row.get("Pack Size")),
                        internal_part_number=row.get("Internal P/N", ""),
                        description=row.get("Description", ""),
                        customer_part_number=row.get("Customer Part No.", ""),
                        manufacturer_part_number=row.get("Manufacturer Part No.", ""),
                        vendor=row.get("Vendor", ""),
                        vendor_part_number=row.get("Vendor P/N", ""),
                        unit_price=_decimal(row.get("Unit Price")),
                        line_total=_decimal(row.get("Line Total")),
                    )

        documents = [parse_document(path) for path in guide_paths]
        documents_by_path = {
            document.path.relative_to(repository_root).as_posix(): document
            for document in documents
        }
        for document in documents:
            source_path = document.path.relative_to(repository_root).as_posix()
            folder_name = document.path.parent.name
            step_order = None
            if "_" in folder_name and folder_name.split("_", 1)[0].isdigit():
                step_order = int(folder_name.split("_", 1)[0])
            GuideDocument.objects.create(
                release=release,
                doc_id=document.doc_id,
                version=str(document.frontmatter.get("version", "")),
                title=document.title or document.doc_id,
                description=document.description or "",
                source_path=source_path,
                body=document.body,
                content_html=_render_guide(
                    release.key, document, documents_by_path, source_path
                ),
                nav_order=document.nav_order,
                step_order=step_order,
                is_index=document.path.parent == repository_root / guide_root,
            )

        part_count, part_number_count = _import_parts(repository_root)
        snapshot_files = [path for _, path in bom_sources] + guide_assets
        for source in snapshot_files:
            relative_path = source.relative_to(repository_root)
            destination = snapshot_root / relative_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
    except Exception:
        shutil.rmtree(snapshot_root, ignore_errors=True)
        raise

    release.import_summary = {
        "bom_lines": release.bom_lines.count(),
        "guide_documents": len(documents),
        "parts": part_count,
        "part_numbers": part_number_count,
    }
    return release, True
