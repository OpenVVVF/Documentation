---
doctype: Index
doc_id: OV-TEST-HW-INDUCTION-CAL-INDEX
title: Induction Motor Calibration Validation
product_line: openvvvf
applies_to:
  - openvvvf-control-module
  - chassis-size-2
version: "0.2"
date: "2026-09-10"
description: Validation of the inverter motor self-commissioning routines on a TECO MAX-IE3 induction motor.
nav_order: 350
normative_refs:
  - OV-TEST-HW-INDEX
---

# Induction Motor Calibration Validation

This section validates the inverter's motor self-commissioning routines on a TECO MAX-IE3 7.5 kW induction motor. This is a separate machine class from the PMSM used in the main motor calibration report, so it gets its own test report.

The TECO MAX-IE3 induction motor used throughout this section was provided by [John's Electric Motor Service](https://johnselectricmotorservice.com/).

- [Induction Motor Testbed](Testbed/Index.md) - hardware setup and reference information
- [Induction Motor Resistance Calibration Validation](Resistance/Index.md) - completed, compared against LCR reference
- [Inductance Calibration Validation](Inductance/Index.md) - completed at 40/80/120 V bus, compared against LCR reference (~18.3 mH estimated vs 17.86 mH reference)
