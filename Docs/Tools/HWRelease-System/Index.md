---
doctype: Design Document
doc_id: OV-TOOLS-HWRELEASE
title: HWRelease System Architecture
product_line: openvvvf
applies_to:
  - openvvvf-control-module
  - chassis-size-2
version: "0.5"
date: "2026-12-16"
description: How hardware releases flow from InverterGen5 git tags into the PCB Tool, BOM Tool, and Data/Releases, and the conventions that drive them.
nav_order: 604
normative_refs:
  - OV-TOOLS-INDEX
---

# HWRelease System Architecture

This document describes how hardware release data flows from the hardware repository into the documentation site, and the conventions that make it work. Read this before changing `Tools/HWRelease`, the release data, or the hardware-side spec files.

## Repositories and data flow

```text
InverterGen5 (hardware repo)                Documentation (this repo)
---------------------------                 -------------------------
KiCad projects ──┐
Mechanical/Fab ──┤  git tag (release)       Tools/HWRelease
fab_spec.yaml ───┼──────────────►  hwrelease update
fab_defaults.yaml┘                     │
                                       ├─ kicad-cli exports (per board):
                                       │    schematic PDF, BOM CSV, gerber zip,
                                       │    PCBA BOM + placement + ZIP, DRC,
                                       │    STEP, iBOM HTML, renders
                                       ├─ BOMManager generate (per chassis):
                                       │    vendor BOMs, variants, pricing
                                       ├─ mech-part export (Mechanical/Fab)
                                       ▼
                                 Data/Releases/<chassis>/<rev>/...
                                 Data/Releases/manifest.json
                                       │
                          hwrelease build-viewer (automatic)
                                       ▼
              Docs/Tools/PCB-Tool/pcb-tool.html  (per-board pages)
              Docs/Tools/BOM-Tool/bom-tool.html  (per-chassis ordering)
                                       │
                          docgen site (copies Data/Releases into site/)
```

## The release workflow

1. In InverterGen5: make changes (bump `(rev "X")` in a board's `.kicad_sch`/`.kicad_pcb`, edit specs; for mech-only changes, rename the FreeCAD part labels and `Mechanical/Fab/<part>` folders to the new rev suffix), commit, push, and create a GitHub release (which creates a tag, e.g. `C2-A`). A tag named `<chassis-short>-<rev>` (e.g. `C2-B`) pins that chassis' release rev and scopes the export to that chassis, so a mechanical-only change set can move the chassis revision without any board rev bump.
2. Here: run `make hw-update` (= `hwrelease update`). It fetches tags, and for each tag not yet in the manifest:
   - Exports the tag's `Hardware/` tree via `git archive` into a temp dir (the hardware repo's working tree is never touched).
   - Reads each board's revision from `(rev "X")` in its KiCad files.
   - Exports board BOM CSVs (`<Board>.csv` beside each project, boards *and* wiring harnesses): BOMManager discovers BOMs from these files, so this step must happen before generation.
   - Regenerates the chassis vendor BOMs with this repo's BOMManager (`generate --variants`), so BOMs and prices are always built from the tag's sources, never copied stale. BOMManager also writes a `Subassembly_Pricing.json` next to every `Consolidated_BOM.csv` (base build, spares tiers, build variants); the export copies each one next to its CSV in the release tree, records them under `subassembly_pricing`, and reads the manifest's per-variant price totals from them.
   - Extracts fabricated parts from the FreeCAD model (`Mechanical/*.FCStd`): per part (Body/Group labeled with the exact part number; `...001` instance suffixes deduplicated) a fresh STEP, STL, Blender renders, and a `holes.json` diameter histogram, followed by a spec-vs-model hole check. It also harvests McMaster hardware (labels like `91292A134_...Screw001` are counted per part number, **merged into `MechanicalBOM.txt`**; model count wins for modeled parts, unmodeled lines like consumables are kept, model-only parts are appended, then cross-checked with warnings) and counts instances per fabricated part (`model_parts.json`), cross-checked against each part's `info.txt` quantity. A chassis with no boards (mechanical concept only, e.g. Chassis3) is exported too whenever it has a `Mechanical/*.FCStd` or `Mechanical/Fab/`; its `CHASSIS-<short>-<rev>` entry falls back to the tag name as rev. A chassis with no vendor BOMs and no mech parts is skipped.
   - Exports per-board artifacts (named `<part-number>-<kind>.<ext>`) and mechanical parts. For PCBA, KiCad placement data and the schematic BOM are matched by designator, DNP/excluded parts are removed, and JLCPCB-compatible assembly BOM and placement CSVs are packaged together in a PCBA ZIP. LCSC part numbers come from the tagged hardware BOM database when available.
   - Updates `Data/Releases/manifest.json` and regenerates both tool pages.
3. Commit `Data/Releases/` and the generated pages.

Already-exported revisions are skipped; `hwrelease update --tag <T> --force` regenerates (e.g. after moving a tag).

## Manifest (`Data/Releases/manifest.json`)

Single source of truth for the tools. Three entry kinds:

- **Boards**: key `HW-<chassis>-PCB-<desc>-<rev>` (e.g. `HW-C2-PCB-CTRL-A`): artifacts map (`ibom`, `schematic_pdf`, `bom_csv`, `gerber_zip`, `pcba_zip`, `assembly_bom`, `placement_csv`, `drc`, `step`, `renders`, `fab_spec`), plus `source_tag`/`source_url`.
- **Chassis releases**: key `CHASSIS-<chassis>-<rev>`: `vendor_boms` (default-build CSV paths per vendor), `builds` (build-package CSV paths), `variants` (spares tiers), `price_estimate` (vendor subtotals, grand total, per-variant totals and per-variant vendor subtotals), `subassembly_pricing` (`Subassembly_Pricing.json` paths per output: `base` plus `tiers` and `builds` maps when those exist), `pricing_report`. Chassis with a `variants.yaml` also record `build_variants` (names), `variant_comparison` (`Variant_Comparison.md`), and `variants_manifest` (`variants.json`). Entries exist whenever the chassis has vendor BOMs or mech parts, so mechanical-only chassis (no boards) appear too; their artifacts may be empty, with the parts carried by the mech entries.
- **Mechanical parts**: key = part number (e.g. `HW-C2-DCLBB-A`), with `mech: true`: `step`, `image`, `info`/`info_fields` (from SendCutSend cart imports), `fab_spec`. A part exported by several releases is keyed per release (bare `<pn>` while unique, else `<pn>--<chassis>-<rev>`, e.g. `HW-C2-CHSP-B--C2-C`), since each release dir has its own on-disk copy; `hwrelease migrate-mech` rebuilds these entries from the exported trees without the hardware repo.

## Conventions (hardware repo)

These files in InverterGen5 drive the tools; keep them current:

- `Boards/fab_defaults.yaml`: chassis-wide ordering notes merged into every board (e.g. serial-number barcode rule).
- `Boards/<Board>/fab_spec.yaml`: per-board fab options and notes:
  ```yaml
  options:            # JLCPCB quote-form settings
    outer_copper: 2 oz
  notes:
    - "2 oz outer copper required (high-current DC bus)."
  ```
- `Mechanical/Fab/<part>/fab_spec.yaml`: per-part ordering spec:
  ```yaml
  process: laser_cut        # or 3d_print
  material: "Copper C110"
  thickness_mm: 4.75
  services:
    bending: true
    tapping:
      - thread: "M6x1.0"
        holes: "all ⌀5.0 mm through-holes (4x)"   # reference holes by drill diameter
    countersink:
      - for: "M5 flathead"
        holes: "⌀5.5 mm holes on top face (2x)"
  notes:
    - "Deburr both sides"
  ```
  For `3d_print`, use `material`/print notes instead (layer height, infill, orientation). Holes are referenced by drill diameter so a future FreeCAD extractor can verify specs against the model.
- `Mechanical/Fab/<part>/info.txt`: auto-imported SendCutSend cart record (price, dims); do not hand-edit.

## Conventions (this repo)

- Ordering walkthroughs live next to `Docs/Tools/BOM-Tool/Index.md` as `ordering-<vendor>-<n>.png` + optional `ordering-<vendor>-<n>.txt` caption (vendors: `mouser`, `digikey`, `mcmaster`, `sendcutsend`, `jlc`). Steps stop at the first missing `n`. The PCBs vendor uses the `jlc` files.
- `Data/Releases/` is committed generated data: never hand-edit; regenerate with `--force`.
- Tool pages are generated (`hwrelease build-viewer`); edit `Tools/HWRelease/hwrelease/viewer.py`, not the HTML.

## The tools

- **PCB Tool** (`/Tools/PCB-Tool/pcb-tool.html`): every released board by part number; renders, embedded interactive assembly (iBOM), part-number-named artifacts, "Open Source" link to the tag, and the board's `fab_spec` as an Ordering specifications table.
- **BOM Tool** (`/Tools/BOM-Tool/bom-tool.html`): chassis / revision / build-package / spares-tier selection, a per-subassembly price selector (order just one board/harness group, pack rounding applied per subassembly), vendor list with price subtotals and a total estimate, CSV preview, per-vendor order links, ordering walkthroughs, Gerber + PCBA downloads and per-board notes on the PCBs view, and per-part spec cards on the SendCutSend view. Board downloads are matched to the chassis release by source tag, allowing a chassis revision such as `C2-D` to contain boards still at revision `A`.

## Build variants (implemented)

Each chassis declares builds in `Hardware/<Chassis>/variants.yaml` in the hardware repo. A `matrix` section can expand enabled option choices into valid builds, with stable `option_names` and `name_overrides` and choice-specific `option_rules`. BOMManager supports `exclude`, `add`, `setqty`, and `only.sources` rules; `only.sources` defines standalone assemblies without duplicating their BOM data. `generate --variant <name>` builds a subset, while HWRelease runs every declared variant. The default variant's outputs land at `FabricationData/` root; the others go under `FabricationData/Builds/<variant>/`, with `Variant_Comparison.md` and `variants.json` at the root. HWRelease copies these into the release directory and indexes their BOMs and pricing under `builds`. A top-level `options` mapping defines independent human-readable choices, with each build's selections under `options`; HWRelease publishes these as `build_options`, `build_variant_options`, and `default_build_variant`, and the BOM Tool renders the corresponding Assembly, IO-board, and capacitor selectors.

C2 uses the matrix to generate full-inverter builds, derived `-dcdc` add-on builds, and two control-module builds. Control packages contain ControlBoard, GateDriver, and exactly one IO board. Capacitor options cover 200 V / 35 mm, 450 V / 30 mm / 68 µF Nichicon, and 450 V / 35 mm / 150 µF Rubycon banks. Spares tiers are independent quantity-only adjustments generated for every build and indexed as `build:tier` combinations. Nested build spares are indexed under `build_spares`, with matching `subassembly_pricing.build_tiers` entries.

Optional add-ons live in `Config/Products.yaml` under `optional_extras`, with chassis, status, and an optional configuration code. Unavailable add-ons are disabled and excluded from ordering. Released add-ons can be selected and serialized into configuration codes, with explicit compatibility scopes and optional build mapping. The `+DCDC` module currently adds only two Hammond 195C100 chokes to its initial BOM rule.

## Configuration codes

The BOM Tool emits canonical `OVV7C2` codes using uppercase registry tokens: scope, IO, applicable power/capacitor fields, spares, then sorted `+ADDON` suffixes. Control-module codes omit power-stage fields. Capacitor tokens encode voltage, capacitance, and nominal body height. Vendor names, prices, serial numbers, and dates are excluded. The parser validates complete fields, known tokens, available builds, spares, and add-on availability; it never applies fuzzy corrections. `?config=...` accepts a code alias, while normal sharing uses the normalized `variant` and `spares` parameters.

## Planned (roadmap)

- **FreeCAD spec auto-fill**: extend the implemented model extraction to fill `fab_spec.yaml` fields from model properties.
- **Mechanical parts explorer**: a dedicated tool page for mech parts (the manifest entries and spec cards are the seed).

## Maintenance cheatsheet

| Task | Where |
|---|---|
| New board revision | bump `(rev ...)` in KiCad files, tag release, `make hw-update` |
| New mech-only chassis revision | rename the FreeCAD part labels (and `Mechanical/Fab/<part>` folders) to the new rev suffix, tag `<short>-<rev>` (e.g. `C2-B`), `make hw-update`. A chassis-named tag pins the chassis rev and scopes the export to that chassis, so no board rev bump is needed |
| Board ordering spec (2 oz copper, finish) | `Boards/<Board>/fab_spec.yaml` in InverterGen5 |
| Chassis-wide fab note | `Boards/fab_defaults.yaml` |
| Mech part spec (tap/countersink/bend/print) | `Mechanical/Fab/<part>/fab_spec.yaml` |
| Vendor ordering walkthrough | `Docs/Tools/BOM-Tool/ordering-<vendor>-<n>.{png,txt}` |
| Part prices | BOMManager (`Data/Parts/PriceCache.json` / vendor APIs): regenerate via `hwrelease update` |
