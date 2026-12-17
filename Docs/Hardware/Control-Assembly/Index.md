---
doctype: Index
doc_id: OV-CA-INDEX
title: Control Assembly
product_line: openvvvf
applies_to:
  - openvvvf-control-module
version: "0.2"
date: "2026-12-16"
description: The reusable OpenVVVF control module - ordering, hardware manual, software manual, and assembly.
nav_order: 100
---

# Control Assembly

The control assembly is the reusable inverter brain of OpenVVVF. It combines a dual-MCU ControlBoard, isolated GateDriver, and either an automotive or industrial IO board, and can be paired with any compatible power stage.

## Ordering

Open the [BOM Tool](../../Tools/BOM-Tool/bom-tool.html), choose the latest C2 release, then select **control-automotive** or **control-industrial**. These packages contain only the three control-module boards and their components. The **PCBs** vendor view provides the Gerber ZIP, assembly BOM, placement CPL, and combined PCBA ZIP for each board.

- **[User Hardware Manual](User-Hardware-Manual/Index.md)** - Board layout, connectors, pinout, mounting, thermal, electrical interface, HVIL, and safe-state behavior. *(Under development - placeholder.)*
- **[Software Manual](Software-Manual/Index.md)** - Base firmware image overview, flashing procedure, RTE host setup, and how to build and load custom code. *(Under development - placeholder.)*
- **[Assembly Guide](Assembly-Guide/Index.md)** - Step-by-step assembly procedures for the control module.
