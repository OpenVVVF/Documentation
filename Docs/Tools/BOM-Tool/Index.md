---
doctype: Tool Manual
doc_id: OV-TOOLS-BOM-TOOL
title: BOM Tool
product_line: openvvvf
applies_to:
  - openvvvf-control-module
  - chassis-size-2
version: "0.6"
date: "2026-12-17"
description: Order full inverters or standalone control modules, with automotive or industrial IO, and download vendor BOMs, Gerbers, and PCBA packages.
nav_order: 603
normative_refs:
  - OV-TOOLS-INDEX
---

# BOM Tool

The BOM Tool serves the per-chassis vendor order BOMs exported from the hardware repository's release tags. Select a chassis, revision, and build variant, then preview or download the vendor BOM you need.

![BOM Tool showing the Mouser order BOM with the ordering walkthrough](bom-tool-mouser-view.jpg)

![BOM Tool showing fabricated parts with 3D previews and SendCutSend ordering](bom-tool-sendcutsend-view.jpg)

## Using the tool

1. Open the [BOM Tool](bom-tool.html).
2. On the configuration home, choose the **chassis** and **revision**, then follow the numbered configurator: assembly, IO board, optional add-ons, power-stage pairing, capacitors, and spares. IO choices identify Automotive (`HW-C2-PCB-IOA-A`) and Industrial (`HW-C2-PCB-IOI-A`). The DC/DC module is an optional `+DCDC` add-on for a full inverter. Control-module builds omit power-stage selectors and renumber the visible steps sequentially. Undefined power pairings remain disabled until their IGBT and Tamura sensor substitutions are defined. **Add spare parts** independently selects None, Standard, or Generous.
3. Click **View parts & pricing** to open results. The results view has the board/subassembly and vendor controls; the configuration home, including its chassis and revision selectors, is hidden. The compact results header shows the configuration code and estimate, with **Copy code** and **Change configuration** controls. Returning to configuration preserves the selections, and browser Back works between the two views. Shared result links encode `?view=results&variant=...&spares=...`.
4. Click a vendor button (**Mouser**, **McMaster-Carr**, **SendCutSend**, **PCBs** (JLCPCB fab), **3D Printed** (printed parts); a **DigiKey** button appears only when DigiKey data exists for that release) to preview the BOM inline. Vendor buttons show their share of the cost estimate. The consolidated and assembly (in-house harnesses) BOMs have no buttons; download their CSVs from the release's `BOMs/` directory.
5. Order with as few clicks as vendors allow. For the selected chassis+revision the actions row may show **ready-made shared carts** ("Open ready-made Mouser/SendCutSend cart", "Open shared DigiKey list" — buy as-is). For Mouser, **Copy order list** copies `Mouser PN<tab>qty` lines and opens the BOM import; paste there (Account & Orders → Import). For McMaster-Carr, **Copy order paste** copies `PN,qty` lines for the order pad, and **Open McMaster-Carr order page** jumps straight to it. A board-specific Mouser view has equivalent copy buttons limited to that board's lines; entries without a vendor part number are skipped.
6. In Mouser mode, use **Board / subassembly** to choose **All together** or one board. All together shows the consolidated Mouser BOM and full order controls. A board selection survives clicking Mouser and filters the table, subtotal, and copy/import controls to that board. Other vendor selections return to their whole-BOM views. Per-subassembly totals assume you order *only* that subassembly: pack sizes are rounded up separately, so the subassemblies can add up to more than the whole-BOM estimate. Releases without per-subassembly data show a disabled **All together (no per-board data yet)** entry.
7. Use **Download CSV** to save the combined vendor BOM. On the **PCBs** view, each board has a Gerber ZIP plus **PCBA zip**, **Assembly BOM**, and **Placement CPL** downloads. The PCBA ZIP contains the matched assembly BOM and placement file for a JLCPCB assembly order. **View boards in PCB Tool** opens the full board details, and **Order PCBs at JLCPCB** opens the fab.

### Configuration codes

The configuration code is a stable, pasteable description of the selected build. For example, `OVV7C2-CTL-IOI-SPRN` is a Gen7 C2 control module with industrial IO and no spares; `OVV7C2-INV-IOI-P600-450V.150U.35MM-SPRS` is a full industrial-IO inverter with the 600 A IGBT/sensor pairing, 450 V / 150 µF / 35 mm capacitors, and standard spares. Add-ons use sorted `+CODE` suffixes; `BIPCS` is reserved for the bipolar-current-sensor board.

BIPCS is compatible with the standalone control module and mutually exclusive with native C2 inverter/DC/DC power-stage configurations. Codes use uppercase ASCII tokens. Capacitor voltage, capacitance, and nominal body height are explicit; vendor names are not encoded. Control-module codes omit power-stage fields. Paste a code into **Save or restore a configuration** on the home view and click **Apply** to restore the build and open results. Invalid, unknown, or unavailable combinations are rejected rather than corrected silently. Spares identify an ordering policy, not a hardware revision.

### Ordering walkthrough screenshots

When a vendor is selected, the tool shows a step-by-step walkthrough of that vendor's upload/ordering flow below the buttons (for McMaster-Carr there's also a button that copies the order paste to the clipboard). The walkthrough is hand-maintained: drop files next to this document named `ordering-<vendor>-<n>.png` (screenshot) and `ordering-<vendor>-<n>.txt` (one-line caption), numbered in order (`n` = 1, 2, …; vendors: `mouser`, `digikey`, `mcmaster`, `sendcutsend`, `jlc`). Either file may exist alone: steps without a screenshot show as text only. No regeneration is needed; they are picked up on the next site build.

The estimate and per-vendor subtotals in the header reflect the selected build package or spares tier. Control-module totals exclude the power stage, chassis mechanics, and wiring harnesses.

### Registering ready-made shared carts (maintainer)

None of the vendors offer anonymous cart URLs, so shared carts are created once by the maintainer in their vendor account and registered in `shared-carts.json`, a hand-edited file next to this page (it is not generated; `hwrelease build-viewer` never touches it):

```json
{ "C2": { "C": { "mouser": "https://...", "sendcutsend": "https://...", "digikey": "https://..." } } }
```

Keys are `"<chassis-short>"` → `"<rev>"` → vendor → URL; vendors without an entry simply show no button, and a missing `shared-carts.json` is fine.

- **Mouser**: build the BOM in a My Mouser project (Project Manager), use Share, and copy the `ProjectDetail.aspx?AccessID=…` link. Visitors open it and click "Order Project" — this keeps project ownership/annotations with the maintainer.
- **SendCutSend**: load a saved cart, use the cart's share link (`https://cart.sendcutsend.com/<id>`). Caveats: links expire after ~30 days (or on cart/account changes), and CNC-machined parts can't be shared.
- **DigiKey**: share a list from the DigiKey lists page. (Not currently used — this project's BOMs carry almost no DigiKey part numbers.)

## Where the data comes from

The CSVs are regenerated from the tag's KiCad sources on every export: HWRelease (`make hw-update`) runs BOMManager's `generate` (with pricing) against the exported tag tree, so they can never go stale. The default build lives in `Data/Releases/<chassis>/<rev>/BOMs/`; other build packages live under `Builds/<variant>/BOMs/`, and spares tiers under `BOMs/Variants/`. All are indexed in `Data/Releases/manifest.json` under `CHASSIS-<chassis>-<rev>` entries. The page itself is regenerated with `hwrelease build-viewer` (runs automatically after `update`).
