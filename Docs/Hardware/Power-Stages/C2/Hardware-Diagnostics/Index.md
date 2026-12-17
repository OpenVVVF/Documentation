---
doctype: Tool Manual
doc_id: OV-C2-DIAG-FW
title: Gen7 C2 Hardware Diagnostic Firmware
product_line: openvvvf
applies_to:
  - chassis-size-2
version: "1.3"
date: "2026-12-10"
description: Flash and use the Gen7 C2 diagnostic image to bring up gate drivers, DESAT, sensors, and power-stage hardware.
nav_order: 239
normative_refs:
  - OV-C2-INDEX
  - OV-C2-AG-14-LVT
  - OV-CA-AG-02-GD
  - OV-CA-AG-03-CB
  - OV-SAF-HARA-CORE
---

# Gen7 C2 Hardware Diagnostic Firmware

The `gen7_c2_hw_diag` image is a bench and bring-up tool for the Gen7 control assembly in a Chassis Size 2 inverter. It provides direct, bounded control of each gate channel, raw sensor readout, fault inspection, and deliberate safety overrides for diagnosing hardware faults.

It is not a motor-control image. Its three RTE graph nodes are no-ops; normal graph actuation is intentionally absent. Return to a normal control graph before operating a motor.

> **Warning**
> Override mode 2 suppresses software safety actions and disables TIM1 break protection during pulses. Use it only for low-voltage bench diagnosis with the DC source disconnected from the power stage. Never use override mode 2 for motor operation or energized power-stage testing.

## What the image tests

- Main MCU and coprocessor communication, heartbeat, and fault clearing.
- Both series gate-power switches and their feedback signals.
- Shared gate-driver READY and FAULT lines.
- Individual U/V/W high-side and low-side gate commands.
- Directed high-side/low-side conduction pairs.
- DESAT behavior with the IGBT gate connectors removed.
- MAX22530 SPI communication, conversions, and raw voltage channels.
- Phase-current and DC-link current readout, where the associated sensors are working.
- Automated non-actuating peripheral self-tests, including fresh sensor reads and non-destructive FRAM write/read/restore.
- Bidirectional main-MCU/coprocessor traffic on both CAN interfaces.

## Required equipment

- Gen7 control assembly and a known USB connection.
- Current RTE Studio and `rte` host tools built from the same RTE checkout.
- Correct low-voltage supplies for the control and gate-driver boards.
- Multimeter and an oscilloscope suitable for the circuit being measured.
- Appropriate isolated measurement technique on `GND_B` circuitry. `GND_B` is channel-specific and is not control-board `GND_A`.
- Soldering microscope or magnifier for checking the fine-pitch IC and isolated-converter joints.

Complete the workmanship checks in `OV-C2-AG-13-REVIEW` and review `OV-SAF-HARA-CORE` before applying power. Board assembly and orientation references are in `OV-CA-AG-02-GD` and `OV-CA-AG-03-CB`.

## Firmware sources and graph

In the RTE repository:

- Graph: `Assets/Examples/gen7_c2_hw_diag.json`
- Graph target: `gen7-main`
- Main base image: `Images/Gen7FW/MainProcessor`
- Diagnostic implementation: `Images/Gen7FW/MainProcessor/Src/Inverter/Command/Commands/C2DiagnosticsCommands.cpp`
- Build artifacts: `STM32CubeMX.elf` and `STM32CubeMX.bin`

The graph name is also a safety gate: commands prefixed with `c2` are registered only when the running image identifies itself as `gen7_c2_hw_diag`.

## Flash the diagnostic image

### RTE Studio - recommended

1. Start RTE Studio from the current RTE build.
2. Open `Assets/Examples/gen7_c2_hw_diag.json`.
3. Connect to the Gen7 control board.
4. Confirm the target is `gen7-main`.
5. Press **F5** to generate, build, and flash.
6. After the board restarts, run `c2` in the device console.
7. Confirm `fw_graph` is `gen7_c2_hw_diag` and check that `c2sense` responds.

The same F5 workflow is used to flash a normal graph later. Keep the graph JSON files so they can be reopened and edited without recreating them.

### Command line

From the RTE repository root:

```bash
Images/Gen7FW/build-main-rte.sh \
  Assets/Examples/gen7_c2_hw_diag.json Release

build/bin/rte flash \
  --firmware Images/Gen7FW/.rte-gen7/build/Release/STM32CubeMX.elf
```

The flasher normally places the main MCU in its ROM bootloader through the coprocessor. Use the documented `--manual-boot`, `--serial`, or `--control-port` options only when automatic discovery is not suitable.

The coprocessor image is separate and is not changed by this graph. The diagnostic-capable companion is required for the bidirectional CAN self-test and remains compatible with normal bridge/safety operation. Reflash it when its bridge, safety, or diagnostic firmware needs updating; it must be in DFU mode first:

```bash
build/bin/rte flash --target coproc \
  --firmware Images/Gen7FW/CoProcessor/build/Release/CoProcessor.elf
```

## First checks after flashing

Run:

```text
c2
c2sense
c2max
fault status
```

For a more detailed built-in walkthrough, run `c2guide`.

## Automated peripheral self-test

Run the complete suite with:

```text
c2selftest
```

Run only the CAN exchange with:

```text
c2cantest
```

Both commands refuse to run if graph control, native FOC, open-loop control, PWM MOE, or any timer channel output is active. They do not pulse the gate driver. The full suite takes a few seconds and prints independent `PASS`/`FAIL` lines followed by a summary; one failure does not suppress later tests.

The CAN test requires the matching diagnostic-capable coprocessor image. Flash that companion once through DFU as described above. Its CAN controllers remain stopped during normal operation. A private marker from the diagnostic main image opens a three-second window in which the coprocessor checks request payloads, echoes valid requests, and emits independent beacons. CAN stops again when the window expires.

### Self-test coverage

| Result name | What passes | What it does not prove |
|-------------|-------------|------------------------|
| `CORE.TIM1_ISR` | TIM1 measurement ISR is running | Gate outputs are correct |
| `CORE.PHASE_ADC` | Phase-current ADC stream is running | Current calibration is accurate |
| `CORE.COPROCESSOR_LINK` | Fresh coprocessor safety frames are arriving | Coprocessor is fault-free |
| `CORE.MCU_SUPPLY` | VOSRDY is set and PVD/AVD are inactive | External rail voltages are correct |
| `CURREF.U/V/DCLINK` | Each current-sensor reference is within 1.4-1.9 V | Signal scaling or offset accuracy |
| `IGBT_TEMP.1/2/3` | Each analog IGBT temperature channel is enabled, not open/short, and yields a plausible temperature | Temperature accuracy or connector mapping |
| `MAX22530.SPI_PRODUCT_ID` | Product ID decodes to MAX22530 | Analog measurements are accurate |
| `MAX22530.BURST_READ` | Four-channel SPI burst completes | Conversion interrupts are working |
| `MAX22530.CONVERSION_STREAM` | IRQ and DMA counters advance without new DMA errors | Divider calibration |
| `I2C5.STS41A_TEMP` | STS41A at 0x44 returns a CRC-valid temperature within -40 to 125 °C | Temperature accuracy |
| `I2C4.TPS389006_IDENTITY` | Supervisor at 0x30 returns a matching I2CADDR register | Rail thresholds or NIRQ behavior |
| `I2C4.TPS389006_ADC` | VMON_STAT and all six MON_LVL ADC registers read successfully | External divider scaling or trip thresholds |
| `FRAM.JEDEC_ID` | CY15B102Q manufacturer ID check succeeds | Memory write/read integrity |
| `FRAM.WRITE_READ_RESTORE` | Two 64-byte patterns verify, original bytes restore, and no new SPI errors occur | Configuration-record semantics |
| `CAN.A/B.MAIN_TO_COPROC` | Coprocessor validates a main request and returns a checked reply | External CAN cabling beyond the shared board path |
| `CAN.A/B.COPROC_TO_MAIN` | Main MCU validates an independent coprocessor beacon | CAN protocol/application compatibility |

The populated onboard I2C devices are U14 STS41A at `0x44` and IC1 TPS389006A at `0x30`. The older generic TMP102/PCT2075 and INA226/228/3221 shell drivers do not match these parts; `c2selftest` uses the actual STS41A and TPS389006 protocols directly. STS41A data must pass Sensirion CRC-8. TPS389006 testing is read-only: it checks I2CADDR, VMON_STAT, and MON_LVL1-6 without changing thresholds, protection, sleep, or NIRQ configuration.

CAN A pairs main FDCAN1 with coprocessor FDCAN3. CAN B pairs main FDCAN2 with coprocessor FDCAN2. Both use classic CAN at 500 kbit/s and dedicated diagnostic IDs `0x6D0-0x6F1`. The main image restores its normal CAN driver configuration after the test.

FRAM testing uses the final 64 bytes of the 256 KB device, not a configuration slot. It reads the original contents first, verifies two patterns, writes the original bytes back, and verifies restoration. A failed test must not be treated as permission to erase or reformat FRAM.

Zero-volt current-reference failures usually mean the sensor or gate isolated supply is off. Use the bench power-hold sequence before rerunning if appropriate. CAN failures with all other tests passing may mean the coprocessor companion has not been reflashed; check that before inspecting the transceivers. On the coprocessor control port, `CANTEST` manually opens the same bounded window and `CANSTATUS` reports trigger, received-frame, reply, and beacon counters. `requests=0` means the private main-to-coprocessor trigger was not seen; nonzero request counters with no replies point toward CAN timing, power, or transceiver wiring.

These are communication, liveness, and plausibility tests. They do not replace known-input calibration, external-loop CAN tests, gate waveform measurements, or DESAT validation.

Before any pulse command, confirm:

```text
control_outputs_enabled = 0
MOE = 0
CCER = 0x0000
```

`MOE=0` means the timer main output is disabled. `CCER=0` means all capture/compare outputs are disabled. Both should remain zero between diagnostic pulses.

## Understand the gate-power and reset state

### Two series power switches

The gate rail has two series switches:

- The main MCU controls PWR1.
- The safety coprocessor controls PWR2.

Both must close to power the gate board. Consequently, `c2sense` reporting `power=1` only shows the main MCU's PWR1 enable-pin state. It does **not** prove that PWR2 is closed or that the physical rail and LEDs are powered.

Check `fault status` and the live coprocessor state:

- `ARMED`: the coprocessor has passed its power-feedback checks and enables PWR2.
- `INHIBITED`: PWR2 is off.
- `POWERING`: the coprocessor is waiting for power feedback.
- `FAULT_LATCHED`: PWR2 is held off until a successful clear.

`gatepwr 1` and `gatepwr 0` directly control only the main MCU's switch. They bypass the fault manager and are not substitutes for the guarded recovery sequence below.

### Reset is active-low

The NCV57100 reset input is active-low:

- `reset=0`: reset asserted; gate outputs forced inactive.
- `reset=1`: reset released.

Every `c2fire`, `c2scan`, and `c2pair` sequence resets the driver before its pulse and asserts reset again afterward. Therefore, seeing reset low **after** a test is normal. It does not mean reset stayed low during the pulse.

For static probing with PWM off:

```text
gaterst 0    # release reset and leave it released
gaterst 1    # assert reset again
```

Check the actual pin with a meter or scope rather than relying only on the printed state.

### Coprocessor digital pin readback

Send `PINS` to the coprocessor control USB port at 115200 baud. It returns an independent view of all six phase-drive pins plus READY, FAULT, power feedback, reset, boot/sync, comparator inputs, user inputs, and raw GPIO IDR registers.

Phase-drive mapping:

| Logical signal | Main MCU pin | Coprocessor input |
|----------------|--------------|-------------------|
| U high / low | PE8 / PE9, TIM1_CH1N / CH1 | PA9 / PA8 |
| V high / low | PE10 / PE11, TIM1_CH2N / CH2 | PB13 / PB12 |
| W high / low | PE12 / PE13, TIM1_CH3N / CH3 | PB15 / PB14 |

For a static high-side hold, expect `x_H=1 x_L=0`; for a low-side hold, expect `x_H=0 x_L=1`. Both high indicates an interlock/inhibit condition and can identify a short between the phase logic lines.

## Restore gate power after a fault

Use the guarded recovery first:

```text
c2off
fault clear all
```

If the response says to wait for ARMED, wait for the coprocessor status and then run:

```text
fault clear all
c2sense
```

The first clear restores the main heartbeat and PWR1, requests a coprocessor clear, and allows PWR2 to power. The second clear rechecks gate READY and rearms the timer break interrupt. A persistent critical fault can turn power off again; read the fault messages instead of repeatedly clearing in a loop.

### Hold power on for bench probing

With the gate-output connectors removed from the IGBTs and no DC source connected to the power stage:

```text
c2override 2
fault clear all
c2sense
```

If the coprocessor was latched, wait for `ARMED`. Override 2 prevents an invalid READY or ADC condition from immediately removing gate power while measurements are taken. PWM remains off between commands.

Leave the board in this state only while actively probing it. Restore guarded mode with `c2override 0` or `c2off` when finished.

## Read and troubleshoot gate READY

Six NCV57100 READY outputs are tied together on the gate board, with the shared net available at TP2. READY is active-low at each driver: the controller sees `ready=Y` only when no channel holds the net low.

A single channel in undervoltage lockout can therefore cause:

```text
ready=N
fault=N
```

FAULT and READY are different signals. An inactive FAULT line does not prove all driver supplies are healthy.

### Isolation check

1. Remove power and separate the control board from the gate board at the board-to-board connector.
2. Power the control board alone and run `c2sense`.
3. If READY becomes high with the gate board disconnected, the gate board or its harness was pulling the shared net low.
4. Reconnect and compare the result with both gate-power switches enabled.

This test isolates the source of the low READY signal; it does not identify an individual channel.

### Measure every gate channel

For each of the six channels, measure:

- `+15V_B` relative to that channel's local `GND_B`.
- `-9V_B` relative to that channel's local `GND_B`.
- NCV57100 logic supply pin 15 relative to `GND_A`.
- Solder joints on the MGJ2 isolated converter and NCV57100 supply pins.

The gate-board LEDs indicate common input/logic power. They do not prove that each isolated converter is producing its `+15 V` and `-9 V` outputs.

If all supplies are correct, inspect the shared READY net, TP2, the connector, and the main MCU READY input for a wiring or solder fault.

## MAX22530 voltage-sensor checks

Run:

```text
c2max
```

A healthy product read is:

```text
prod=ok:0x0001
```

or `0x0081` when the power-on-reset flag is still set. The lower seven bits must decode to the MAX22530 device ID.

Example of a healthy running readout:

```text
[C2] MAX prod=ok:0x0001 control=ok:0x0000 inten=ok:0x1088 burst=ok
[C2] MAX raw U=0 V=0 W=0 DC=0 irq=286960 dma=286227 err=0 crc=0
```

Zero ADC counts can be valid with zero applied input. The product ID and increasing IRQ/DMA counters distinguish a running ADC from a dead SPI connection.

To reinitialize the device:

```text
c2max 1
```

A successful result includes `MAX reinit=ok` and a valid product ID.

### What `ok:0x0000` means

In `prod=ok:0x0000`, `ok` means only that the STM32 HAL completed its SPI transfer. It does not mean the MAX22530 replied. A disconnected or unclocked device with MISO held low produces exactly this result. MISO stuck high typically produces `0xFFFF` instead.

### IC2 probe points

Probe the MAX22530 directly at IC2:

| Pin | Function | Expected check |
|-----|----------|----------------|
| 9 | `GNDL` | Logic-side ground reference |
| 10 | `VDDPL` | +3.3 V relative to pin 9 |
| 11 | `VDDL` | +3.3 V relative to pin 9 |
| 12 | `SDO` | MISO response during a read |
| 13 | `SDI` | MOSI command data |
| 14 | `SCLK` | SPI clocks during `c2max` |
| 15 | `/CS` | Active-low chip select around each transfer |
| 16 | `/INT` | Interrupt output after conversion is enabled |

Pins 10 and 11 are both assigned to `+3.3V_A` in the control-board PCB netlist. With the board unpowered, continuity between them checks the copper and solder path. With it powered, measure both pins directly rather than inferring power from another 3.3 V test point.

Decision path:

1. Missing 3.3 V on either supply pin: trace the rail and inspect its solder joints.
2. No CS or SCLK activity: inspect the SPI routing and MCU pin mapping.
3. CS/SCLK active but SDO always low or high: inspect IC2 soldering, orientation, supply, and the device itself.
4. Valid product ID but IRQ does not increase: inspect pin 16, its solder joint, and the MCU interrupt input.
5. Valid communications but implausible scaled voltage: check the analog divider and scale only after the raw counts respond to a known input.

Firmware mapping for reference:

- SCLK: PA9 / SPI2_SCK
- MISO: PB14 / SPI2_MISO
- MOSI: PB15 / SPI2_MOSI
- CS: PD2
- INT: PD1 / EXTI1

## Bench-test DESAT and gate channels

This procedure tests the driver board without energizing the IGBTs. Remove all six gate-output connectors from the IGBT modules.

### Expected DESAT behavior

At a channel's gate-output connector:

- **Collector-emitter open:** when that channel turns on, its DESAT input should charge to the trip threshold and assert FAULT.
- **Collector-emitter shorted:** the short emulates a saturated IGBT, clamps DESAT, and should prevent a fault.

Use individual commands while probing:

```text
c2override 2
fault clear all
c2fire 2 0 100 20    # W low, 20 ms burst
c2fire 2 1 100 20    # W high, 20 ms burst
```

Or scan all six:

```text
c2scan 100 20
```

The command prints one result block per channel. Record both `ready` and `fault`.

Phase and side numbers are:

- Phase: `0=U`, `1=V`, `2=W`
- Side: `0=low`, `1=high`

A 20 ms command is a bounded burst, not a static output left on indefinitely. At 100% selected on-time it provides a long capture window; a lower duty provides repeated shorter pulses at the selected PWM frequency.

### Interpretation cautions

- Measure DESAT **during** the on-pulse. A near-zero DESAT voltage at idle or in reset is not evidence of a reversed diode.
- In the usual DESAT circuit, the diode cathode/stripe faces the collector. Check the actual PCB Tool placement and schematic before rework.
- No FAULT on one open channel can indicate a driver, DESAT network, gate input, or shared FAULT-path problem.
- No FAULT on every channel usually calls for checking common supply, reset, input, and FAULT wiring before condemning six separate drivers.
- A successful command printout proves the MCU ran the sequence. It does not prove a gate waveform reached the driver output; scope the output directly.
- Do not claim DESAT protection is validated until an open-collector test produces a real fault response and the fault path is observed.

## Static phase hold for probing

`c2hold` drives the phase pins directly as push-pull GPIO rather than relying on TIM1 static PWM endpoints:

```text
c2hold 0 1    # U high until c2off
c2hold 1 1    # V high
c2hold 2 1    # W high
c2hold 1 0    # V low
c2off         # all off, restore TIM1 pin functions and guarded mode
```

Only one phase logic output is asserted; all others are driven inactive. This command is useful with coprocessor `PINS` and MAX22530 phase-voltage readout. It refuses override mode 2 and does not disable the normal FAULT/BKIN path.

## Individual switch and conduction-pair tests

For an installed power-stage test, restore guarded mode first:

```text
c2override 0
fault clear all
c2sense
```

Proceed only when READY is high, FAULT is inactive, and the sensor readings needed for the test are valid. Use the lowest practical current limit, duty, and duration.

Examples:

```text
c2freq 1000
c2fire 0 1 5 10       # U high, 5% selected on-time, 10 ms
c2fire 0 0 5 10       # U low
c2scan 5 10           # all six, stopping on a guarded refusal
c2pair 0 1 5 10       # U high to V low conduction pair
c2pairscan 5 10       # six directed phase pairs
```

`c2pair` requires two different phases. A pair creates a conduction path through the power stage and is not equivalent to a disconnected-driver bench pulse.

If MAX22530 product ID or raw telemetry is invalid, do not use bus/phase voltage signatures to condemn an IGBT. Similarly, current-sensor reference faults invalidate current-based conclusions until the sensor supply and references are corrected.

## Command reference

| Command | Purpose |
|---------|---------|
| `c2` | Short command summary and current state |
| `c2guide` | Built-in step-by-step usage and measurement reminders |
| `c2selftest` | Run non-actuating core, sensor, I2C, FRAM, and bidirectional CAN tests |
| `c2cantest` | Repeat only the main/coprocessor CAN A/B exchange |
| `c2sense` | Current, voltage, READY/FAULT, power, reset, timer, override, and frequency state |
| `c2max` | MAX22530 product/control/interrupt registers, four raw channels, and DMA counters |
| `c2max 1` | Reinitialize MAX22530, then print its state |
| `c2freq [hz]` | Read or set diagnostic PWM frequency, 100-16000 Hz |
| `c2fire <phase> <side> <on_pct> [ms]` | Pulse one selected switch |
| `c2hold <phase> <side>` | Hold one switch statically on through direct GPIO until `c2off`; guarded modes only |
| `c2scan [on_pct] [ms]` | Pulse all six switches individually |
| `c2pair <high> <low> <on_pct> [ms]` | Pulse a directed high-side/low-side pair on different phases |
| `c2pairscan [on_pct] [ms]` | Test all six directed phase pairs |
| `c2override <0|1|2>` | Select guarded, READY/latched-fault override, or full bench override |
| `c2off` | Stop outputs, assert reset, and restore override 0 |
| `fault status` | Show main and coprocessor faults and safety state |
| `fault clear all` | Run guarded main/coprocessor recovery |
| `gatepwr <0|1>` | Directly control main PWR1 only; bypasses fault manager |
| `gaterst <0|1>` | Release (`0`) or assert (`1`) active-low gate reset |

### Override modes

| Mode | Behavior | Intended use |
|------|----------|--------------|
| 0 | Refuses pulses on blocking faults, requires READY, retains FAULT/BKIN and software safety | Normal installed-hardware testing |
| 1 | Ignores latched faults and READY for pulse admission; retains FAULT/BKIN and software safety | Narrow fault isolation with appropriate external protection |
| 2 | Also suppresses software safety and disables TIM1 BKIN during pulses | Bench-only diagnosis with disconnected power stage |

`c2off` deliberately leaves the gate-power request unchanged so that returning to guarded mode does not itself remove sensor and gate power. A still-active critical fault may subsequently turn power off. To remove the main power request explicitly, use `gatepwr 0`; expect the coprocessor to latch a feedback fault that must be cleared before the next power-up.

## Field findings from the first Gen7 C2 bring-up

These observations are retained because they distinguish several faults that initially looked like one failure.

### Gate READY held low

- With the control board disconnected from the gate board, READY was high.
- With the gate board attached but not genuinely powered, READY was low as expected.
- `power=1` initially gave a misleading impression of physical power because PWR2 was still open.
- After the coprocessor reached ARMED and the LEDs were confirmed on, READY still read low until gate-board solder defects were repaired.
- Unsoldered/cold MGJ2 isolated-converter joints caused channel UVLO and held the shared READY net low.
- After the supply-joint repairs, READY remained high through all six channel commands.

### MAX22530 read all zeros

- Initial product ID, control registers, and all raw ADC channels read zero with no SPI or CRC error.
- Valid 3.3 V rail assignments and MCU pin mapping in the design did not catch the assembly fault.
- The actual failure was soldering: SCK and INT were not properly connected.
- After rework, `PROD_ID=0x0001`, IRQ/DMA counters were active, and there were no DMA or CRC errors.

### Example issue: V phase did not switch because its logic inputs were shorted

Observed symptoms:

- U-high and W-high produced the expected phase voltage, but V-high did not.
- The MAX22530 mapping initially looked suspect because the V channel stayed at zero.
- Coprocessor `PINS` showed `V_H=1 V_L=1` whenever V was selected.

How it was isolated:

1. U-high and W-high produced correct high/low input combinations, ruling out a common TIM1 configuration error.
2. Direct push-pull GPIO holds bypassed TIM1 and `phase_swap` entirely.
3. Driving either V input low while the other was high still left both reading high, identifying a control-board short rather than a software mapping problem.
4. Reworking the PE10/PE11 short cleared the fault.

Confirmed result after repair:

- V-high: `V_H=1 V_L=0`, MAX V channel rises to bus voltage while U/W stay near zero.
- V-low: `V_H=0 V_L=1`, MAX V channel returns near zero.
- Repeated U/V/W high-side holds confirmed U-to-U, V-to-V, and W-to-W voltage sensing.

### Example issue: bus voltage read low because the divider bottom resistor was wrong

Observed symptoms:

- A roughly 60 V bus read approximately 42.67 V.
- MAX22530 communications, conversion interrupts, and channel mapping were already proven good.

How it was isolated:

1. The intended divider is 1 MΩ on top (four 250 kΩ resistors) and 1 kΩ on the bottom, giving a 1001:1 ratio.
2. The measured low reading implied an effective bottom resistance near 711 Ω.
3. Inspection found approximately 700 Ω fitted instead of 1 kΩ. The separate 2 kΩ parallel position is DNP.

Confirmed result after fitting the correct bottom resistor:

- Bus telemetry read approximately 62 V on the same test setup, consistent with the expected 60 V-class source and 1001:1 firmware scaling.

### DESAT remains unverified on that unit

Before the supply repairs, every channel failed to assert FAULT with open collector-emitter connections. After READY was repaired, the available W open-circuit checks still printed `fault=N`. This is not a passing DESAT result. Scope the gate output, DESAT pin, and local FAULT pin during a pulse before relying on DESAT protection.

### Main lesson

Separate the following questions instead of treating a failed `control start` as one bad power stage:

1. Is the main MCU requesting PWR1?
2. Is the coprocessor ARMED and enabling PWR2?
3. Is the physical gate rail present?
4. Is every isolated channel supply present?
5. Is shared READY high?
6. Do actual gate outputs switch?
7. Does DESAT assert locally and reach the controller?
8. Is the MAX22530 genuinely replying, not merely returning HAL success?

## Return to normal motor-control firmware

1. Finish probing and restore guarded mode with `c2off`.
2. Open the intended normal graph, such as `Assets/Examples/induction_vhz.json`.
3. Press **F5** in RTE Studio to build and flash it.
4. Confirm `fw_graph` changed to the normal graph name.
5. Recheck READY, FAULT, MAX22530 product ID, raw channels, and scaled voltage before enabling outputs.

For the scalar induction example, the console sequence after healthy hardware checks is:

```text
swfreq 1000
control start
var set TargetHz 1
```

`control start` resets generated graph variables, so set `TargetHz` **after** starting. Use `control stop` to stop. A 1 Hz target is a low-speed electrical output request, not a guarantee of useful loaded-motor torque. Increase frequency and modulation only through controlled testing with valid sensors.
