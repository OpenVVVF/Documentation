"""KiCad CLI export helpers.

Mirrors the export commands used by the hardware repo's BOMManager
(../InverterGen5/Hardware/BOMManager/bom_manager/regen.py and assembly.py).
KiCad runs via flatpak (org.kicad.KiCad) with a plain ``kicad-cli`` fallback.
"""

import contextlib
import csv
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import List, Optional

_BOM_FIELDS = "Reference,Value,Footprint,QUANTITY,DNP,EXCLUDE_FROM_BOM"
_BOM_LABELS = "Designator,Designation,Footprint,Quantity,DNP,Exclude from BOM"


def kicad(args: List[str], timeout: int = 600,
          ok_rc=(0,)) -> subprocess.CompletedProcess:
    """Run kicad-cli, preferring the KiCad flatpak."""
    cmd = ["flatpak", "run", "--command=kicad-cli", "org.kicad.KiCad"] + args
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        cmd[0:4] = ["kicad-cli"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode not in ok_rc:
        tail = (r.stderr or r.stdout).strip().splitlines()[-2:]
        print(f"  kicad-cli {' '.join(args[:3])}... failed: {' | '.join(tail)}",
              file=sys.stderr)
    return r


def export_sch_pdf(sch: Path, out_pdf: Path) -> bool:
    r = kicad(["sch", "export", "pdf", str(sch), "-o", str(out_pdf)])
    return r.returncode == 0 and out_pdf.is_file()


def export_bom(sch: Path, out_csv: Path) -> bool:
    r = kicad([
        "sch", "export", "bom", str(sch),
        "--fields", _BOM_FIELDS, "--labels", _BOM_LABELS,
        # Group by DNP too: KiCad marks an entire --group-by "Value" row as
        # DNP if ANY symbol in the group is DNP, and BOMManager's parser then
        # drops the whole row (e.g. one DNP 10uF cap erases all 10uF caps).
        "--group-by", "Value,DNP", "--ref-range-delimiter", "",
        "-o", str(out_csv),
    ])
    return r.returncode == 0 and out_csv.is_file()


def export_netlist(sch: Path, out_xml: Path) -> bool:
    """Export schematic data for iBOM fields, including native KiCad DNP."""
    r = kicad([
        "sch", "export", "netlist", str(sch),
        "--format", "kicadxml", "-o", str(out_xml),
    ])
    return r.returncode == 0 and out_xml.is_file()


def export_gerber_zip(pcb: Path, out_zip: Path) -> bool:
    """Export gerbers + drill files and pack them into one zip."""
    fab_dir = out_zip.parent / "_fab_tmp"
    if fab_dir.exists():
        shutil.rmtree(fab_dir)
    fab_dir.mkdir(parents=True)
    ok = True
    r = kicad(["pcb", "export", "gerbers", str(pcb), "-o", str(fab_dir)])
    ok = ok and r.returncode == 0
    r = kicad(["pcb", "export", "drill", str(pcb), "-o", str(fab_dir)])
    ok = ok and r.returncode == 0
    files = [f for f in fab_dir.iterdir() if f.is_file()]
    if not files:
        ok = False
    if ok:
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(files):
                zf.write(f, f.name)
    shutil.rmtree(fab_dir, ignore_errors=True)
    return ok and out_zip.is_file()


def export_pos(pcb: Path, out_csv: Path) -> bool:
    """Export pick-and-place positions as CSV in millimetres."""
    r = kicad([
        "pcb", "export", "pos", str(pcb), "-o", str(out_csv),
        "--format", "csv", "--units", "mm",
    ])
    return r.returncode == 0 and out_csv.is_file()


def _expand_refs(spec: str) -> List[str]:
    refs = []
    for token in spec.split(","):
        token = token.strip().strip('"')
        if not token:
            continue
        match = re.match(r"^([A-Za-z]+)(\d+)-([A-Za-z]*)(\d+)$", token)
        if match:
            prefix, start, end = match.group(1), int(match.group(2)), int(match.group(4))
            refs.extend(f"{prefix}{number}" for number in range(start, end + 1))
        else:
            refs.append(token)
    return refs


def _ref_sort(ref: str):
    match = re.match(r"([A-Za-z]+)(\d+)", ref)
    return (match.group(1), int(match.group(2))) if match else (ref, 0)


def _excluded(row: dict) -> bool:
    flags = {"1", "true", "yes", "y", "dnp", "exclude", "excluded"}
    return any((row.get(field) or "").strip().lower() in flags
               for field in ("DNP", "Exclude from BOM"))


def export_pcba(pcb: Path, bom_csv: Path, out_zip: Path,
                assembly_csv: Path, placement_csv: Path, db=None) -> bool:
    """Generate matched JLCPCB assembly BOM/CPL files and a combined PCBA zip."""
    raw_pos = placement_csv.with_name(placement_csv.stem + "-kicad.csv")
    if not export_pos(pcb, raw_pos):
        return False

    bom_parts = {}
    with open(bom_csv, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if _excluded(row):
                continue
            value = (row.get("Designation") or row.get("Value") or "").strip()
            footprint = (row.get("Footprint") or "").strip().split(":")[-1]
            for ref in _expand_refs(row.get("Designator") or ""):
                bom_parts[ref] = (value, footprint)

    positions = {}
    with open(raw_pos, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            ref = (row.get("Ref") or row.get("Designator") or "").strip().strip('"')
            if not ref:
                continue
            layer = (row.get("Side") or row.get("Layer") or "").strip().strip('"')
            layer = {"top": "Top", "bottom": "Bottom",
                     "front": "Top", "back": "Bottom"}.get(layer.lower(), layer)
            positions[ref] = (
                (row.get("PosX") or row.get("Mid X") or "").strip().strip('"'),
                (row.get("PosY") or row.get("Mid Y") or "").strip().strip('"'),
                layer,
                (row.get("Rot") or row.get("Rotation") or "").strip().strip('"'),
            )
    raw_pos.unlink(missing_ok=True)

    matched = sorted(set(bom_parts) & set(positions), key=_ref_sort)
    if not matched:
        return False

    groups = {}
    for ref in matched:
        value, footprint = bom_parts[ref]
        entry = db.lookup(footprint, value) if db is not None else None
        lcsc = (entry or {}).get("lcsc_part", "") or ""
        comment = (entry or {}).get("mpn", "") or value
        groups.setdefault((comment, footprint, lcsc), []).append(ref)

    assembly_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(assembly_csv, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (comment, footprint, lcsc), refs in sorted(groups.items(), key=lambda item: item[0][0].lower()):
            writer.writerow([comment, ",".join(refs), footprint, lcsc])

    with open(placement_csv, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref in matched:
            writer.writerow([ref, *positions[ref]])

    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(assembly_csv, assembly_csv.name)
        archive.write(placement_csv, placement_csv.name)
    return out_zip.is_file()


def run_drc(pcb: Path, out_txt: Path) -> Optional[int]:
    """Run DRC. Returns violation count, or None on failure."""
    r = kicad(["pcb", "drc", str(pcb), "--refill-zones", "--severity-error",
               "-o", str(out_txt)], ok_rc=(0, 5))  # 5 = violations found
    if r.returncode not in (0, 5) or not out_txt.is_file():  # 5 = violations found
        return None
    text = out_txt.read_text(errors="replace")
    for line in text.splitlines():
        if "violations" in line.lower():
            nums = [int(tok) for tok in line.split() if tok.isdigit()]
            if nums:
                return nums[0]
    return 0


def export_step(pcb: Path, out_step: Path) -> bool:
    r = kicad(["pcb", "export", "step", str(pcb), "-o", str(out_step),
               "--subst-models"], timeout=900)
    return r.returncode == 0 and out_step.is_file()


def find_ibom_generator(search_roots: List[Path]) -> Optional[Path]:
    """Locate InteractiveHtmlBom's generate_interactive_bom.py in a venv."""
    for root in search_roots:
        for sp in sorted(root.glob(
                "lib/python3*/site-packages/InteractiveHtmlBom/generate_interactive_bom.py")):
            return sp
    return None


def export_ibom(pcb: Path, out_html: Path, generator: Path) -> bool:
    """Generate the interactive assembly BOM HTML for a board."""
    schematic = pcb.with_suffix(".kicad_sch")
    site = generator.parent.parent
    out_html.parent.mkdir(parents=True, exist_ok=True)
    dest_dir = out_html.parent
    # Keep the temporary netlist beside the checked-out board so the KiCad
    # flatpak can read it. The schematic is the BOM source of truth; PCB DNP
    # attributes can be stale or intentionally different from it.
    with contextlib.ExitStack() as stack:
        extra_data = pcb
        if schematic.is_file():
            temp_dir = stack.enter_context(tempfile.TemporaryDirectory(
                prefix=f".{pcb.stem}-ibom-", dir=pcb.parent))
            extra_data = Path(temp_dir) / f"{pcb.stem}.xml"
            if not export_netlist(schematic, extra_data):
                return False
        cmd = [
            "flatpak", "run",
            f"--env=PYTHONPATH={site}",
            "--env=INTERACTIVE_HTML_BOM_NO_DISPLAY=1",
            # InteractiveHtmlBom's version.py runs `git describe` in its own
            # directory. The venv lives inside the tagged hardware repo, so that
            # returns a release tag (e.g. "C2-DCDC-A-10-g342f-*") instead of the
            # plugin version, and the iBOM page then crashes on
            # /^v\d+\.\d+/.exec(ibom_version) and renders a blank body. Stop git
            # from ascending out of the venv so the plugin falls back to its
            # built-in version string.
            f"--env=GIT_CEILING_DIRECTORIES={site.parents[2]}",
            "--command=python3", "org.kicad.KiCad",
            str(generator),
            "--no-browser",
            "--dest-dir", str(dest_dir),
            "--name-format", "%f",
            # InteractiveHtmlBom only applies native DNP when extra-field data
            # is loaded and its synthetic field is selected explicitly. Prefer
            # the schematic netlist; board-only projects fall back to the PCB.
            "--extra-data-file", str(extra_data),
            "--dnp-field", "kicad_dnp",
            str(pcb),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        except FileNotFoundError:
            print("  flatpak not found; iBOM needs KiCad (flatpak) on this machine.",
                  file=sys.stderr)
            return False
    made = dest_dir / f"{pcb.stem}.html"
    if result.returncode != 0 or not made.is_file():
        tail = (result.stderr or result.stdout).strip().splitlines()[-1:]
        print(f"  iBOM failed for {pcb.stem}: {tail}", file=sys.stderr)
        return False
    if made != out_html:
        made.replace(out_html)
    return True
