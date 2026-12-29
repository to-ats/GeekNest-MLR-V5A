# MI-MINO RF reconstruction — engineering baseline

Status: source audit / implementation gate  
Branch: `dev/mi-mino-rf-reconstruction`

## Non-negotiable project constraints

- MI-MINO remains the project firmware. Phoenix is unrelated and must not be used.
- Do not use TinyRadio as the firmware base. It may be consulted only as an independent technical reference.
- Preserve FM and RDS behavior.
- Preserve the original GeekNest V5A AIR RF chain: original route switching, SA602 mixer, Si5351 LO plan, 10.7 MHz IF and XL9555 sequencing. No high-side conversion, no new settling delays and no AIR gain overrides.
- Prioritize the silent/deaf LW/MW/SW/HF reception problem.
- The user confirms the existing Windows installer works and explicitly requests that it not be changed. Treat its GUI, flashing procedure, backup flow, partition handling, dependencies and packaging as frozen. Firmware work must be kept separate; do not rebuild or replace the installer unless the user later explicitly asks.
- Do not publish or describe a firmware as installable until an actual build artifact and its layout/checksums are verified. A physical radio test remains a separate requirement.

## Repository audit finding

The current default-branch workflow `.github/workflows/build-v5a.yml` checks out `lsongdev/tinyradio` at pinned revision `21f9b52bfa57de85717beb8728c41059d63e1d4c` into `upstream`, then applies `tools/apply_mlr.py`. The current `tools/apply_mlr.py` explicitly describes its target as pinned TinyRadio. Therefore the default branch is not an independent MI-MINO firmware source tree and is not an original commercial GeekNest source tree.

A second audit of the existing MI-MINO-labelled branches (`dev/mi-mino-foundation`, `fix/mi-mino-hf-original-profile`, `fix/mi-mino-preserve-air-rf`, and `fix/mi-mino-rf-encoder-splash`) found the same architectural issue: these branches contain MLR modules, tests and scripts that patch an `upstream` tree; the foundation branch's build workflow explicitly checks out TinyRadio before applying the overlay. They do not contain a standalone board/receiver firmware implementation that can be built independently. The presence of MI-MINO helper modules is not equivalent to an MI-MINO-owned SI4732 driver or V5A board implementation.

The public GeekNest commercial firmware packages found in the V5A manual repository are binary images, not source. Public hardware documentation and the separate open-hardware firmware package are not interchangeable with the commercial firmware. Consequently, the commercial firmware's exact SI4732 initialization and RF control flow cannot be claimed as source-verified from those BINs alone.

This is a real implementation blocker: changing SI4732 commands in the TinyRadio-derived overlay would continue the prohibited base dependency and would not establish original GeekNest behavior.

## AIR regression quarantine

The following existing experiments must not enter the reconstruction branch:

- `tools/apply_mlr_air_image_fix.py`: changes AIR from low-side to high-side injection.
- `tools/apply_mlr_air_frontend.py`: adds a settling delay and AIR telemetry around the experimental path.
- Any patch that changes the AIR LO, IF, SA602 control, XL9555 switching order or RF route thresholds without a verified original-source comparison.

Keep FM/RDS and AIR untouched while diagnosing AM/HF.

## AM/HF investigation sequence

The first implementation should be read-only diagnostics and a source-level audit. It must not change RF behavior.

1. Establish the exact supported hardware/firmware target and identify which source tree is legally and technically usable for this board.
2. Trace the MI-MINO SI4732 lifecycle: reset, power-up, external reference-clock selection, reference-clock properties, mode selection, patch loading if any, tune command and tune-complete/status handling.
3. Verify that every reset and AM/SSB transition reapplies the required reference clock configuration. The public V5A hardware investigation reports Si5351 CLK1 at 32,768 Hz and an external SI4732 reference; this is a reference to verify against the exact board revision, not permission to change the live clock path.
4. Trace AM tune frequency units and flags; record requested frequency, command result, confirmed frequency and tune status.
5. Read SI4732 GET_REV and status/RSSI/SNR/VALID after tune. Keep raw values and error codes; do not convert RSSI to calibrated dBm.
6. Read back XL9555 direction and output registers without writing them. Compare expected and actual state separately for direct LW/MW and LNA/SW routes. Do not disturb AIR outputs.
7. Record audio-path mute/volume state and distinguish a correctly tuned but quiet receiver from a failed tune or RF route.
8. Only after a specific fault is evidenced, change one AM/HF variable at a time and add a regression test.

## Required diagnostic record

Every test snapshot should include:

- hardware/firmware identity and board revision if available;
- requested band, mode and frequency;
- SI4732 GET_REV response;
- power-up mode and reference-clock settings last applied;
- tune command arguments, response and confirmed frequency;
- tune-complete and valid flags;
- RSSI, SNR, AGC enabled/disabled and gain index;
- bandwidth and soft-mute setting;
- XL9555 input/output/configuration register readbacks;
- RF route label and LNA state;
- audio sample level / clipping / mute state where measurable;
- explicit error code and timestamp.

No diagnostic function should write to RF switch registers or retune the Si5351.

## Acceptance gates

- Source audit proves that the edited files belong to MI-MINO and do not depend on TinyRadio as the build's firmware source.
- Static/native tests cover SI4732 initialization order, frequency units/range checks and diagnostic formatting.
- FM/RDS and AIR paths have zero unintended source changes.
- Build succeeds from a clean checkout and produces checksummed application/full-flash packages.
- Installer smoke test passes, without changing the existing installer.
- Hardware acceptance is recorded separately: LW/MW/SW/HF receive known signals, FM/RDS unchanged, AIR unchanged and usable, encoder/menu controls verified.
- No firmware is called hardware-validated until the physical radio tests are actually completed.

## Current outcome

The audit confirms that the existing candidate branches are overlays over TinyRadio, not a standalone MI-MINO source. This commit records that finding and prevents further speculative RF changes. It does not claim to fix reception, compile a firmware, or produce an installer. The next code change must target a verified MI-MINO-owned SI4732/board implementation rather than adding another overlay to TinyRadio.

## Uploaded archive audit — 2026-12-29

The user attached `TO-ATS-mi-mino-V5A-Installer-AGGIORNATO-SORGENTI.zip`. The ZIP opens successfully and its included `test_payloads.py` passes. It contains 13 files:

- Windows installer sources: `installer_gui.py`, `build_windows.py`, `requirements.txt`;
- payload binaries: ESP32 application, bootloader, boot_app0, two partition tables and a 4 MiB full-flash image;
- build metadata, SHA-256 manifest and readme.

It does **not** contain the MI-MINO firmware source tree: no C/C++ application source, board driver, SI4732 driver, PlatformIO project or firmware build workflow. The word “sorgenti” in this ZIP refers to installer source, not radio firmware source.

The included `geeknest-v5a-build-info.json` identifies the payload as project `tinyradio`, board `GeekNest V5A`, environment `v5a`, commit `21f9b52bfa57de85717beb8728c41059d63e1d4c`, and `dirty: true`. The firmware binary is therefore not evidence of an independently built MI-MINO firmware. The ZIP's payload checksums and layout assertions pass, but these tests prove file integrity and partition offsets only; they do not prove radio behavior or source provenance.

The installer build script runs PyInstaller around the existing BINs; it does not compile the radio firmware. The installer writes the application at `0x10000` and the new partition table at `0x8000`, verifies those writes, and deliberately leaves the bootloader unchanged. It requires a verified 4 MiB flash backup, checks for either the exact legacy or target partition table, and warns that the old SPIFFS contents may become inaccessible. This partition migration is not suitable to use as an MI-MINO delivery path until its necessity and recovery behavior are independently justified. Do not flash this package as an MI-MINO build.

## Hardware-documentation cross-check

The original author's OSHWHub V5A project description states that the front-end is controlled by `ANT_IN_SW` (path selection) and `RADIO_LNA_SW` (LNA power), both active high; it identifies SA602 as the AIR mixer and explicitly warns against arbitrary XL9555 changes. The same source describes the open-hardware project and commercial firmware as incompatible. This is the strongest public author-originated evidence used here; the page's design preview/BOM is incomplete in the accessible web capture, so it is not a full net-by-net schematic audit.

A separate community hardware note for one V5A board revision documents the following map: XL9555 at I2C 0x20; P0.0 SI4732 reset; P0.5 AIR mixer-route switch; P0.6 LNA-route switch; P1.2 SA602 supply; P1.4 LNA supply; P1.5 amplifier shutdown (active high); P1.6 analog audio route (high selects SI4732 analog audio). It records LW/MW on the direct path, SW through the LNA path, SI4732 at I2C 0x11, Si5351 at 0x60, CLK1 as 32.768 kHz SI4732 RCLK and CLK0 as the AIR LO, with SA602 conversion to 10.7 MHz IF. These are secondary, revision-specific investigation notes from an independent firmware project, not the vendor's authoritative pin assignment; use them as a read-only comparison checklist, not as permission to transplant that firmware or change outputs.

### Cross-correlated fault hypothesis

The reported symptom is that FM/RDS works, AIR previously worked, but LW/MW/SW/HF AM reception is silent/deaf. The circuit documentation indicates that LW/MW use the direct SI4732 RF path while SW uses an LNA route; both still depend on the same SI4732 AM operating path, its external reference clock, AM power-up/configuration, tune command/status and analog audio routing. Because both the direct LW/MW path and the LNA/SW path are reported dead while FM remains functional, the highest-value first investigation is the **common AM/SI4732 control and clock lifecycle**, not an immediate LNA gain change and not any AIR mixer/LO modification.

This is a ranked diagnostic hypothesis, not a proven hardware fault. The first read-only snapshot should capture: SI4732 GET_REV; I2C ACKs; Si5351 CLK1 configuration/readback and cold-start behavior; XL9555 direction/output/input registers; SI4732 AM POWER_UP arguments; REFCLK_FREQ/PRESCALE writes and ordering; AM tune command arguments and status; RSSI/SNR/VALID; AGC/bandwidth/soft-mute properties; amplifier shutdown and analog-route bits. Compare the direct LW/MW route and SW LNA route without toggling AIR-owned bits. Only after the snapshot identifies a mismatch should a minimal AM-only correction be attempted.

### Source references and confidence

- Author-originated V5A project: https://oshwhub.com/alec_cy/geek-nest-full-band-radio-v5a-op — high confidence for the author's stated front-end control concepts, AIR mixer type and XL9555 caution; accessible capture does not expose a complete schematic.
- V5A component/hardware mirror: https://xtronic.org/circuit/rf/radio-receiver/geeknest-v5a-multiband-radio-esp32-si4732/ — useful component inventory and design summary, secondary source.
- Independent V5A board notes: https://github.com/lsongdev/tinyradio/blob/master/docs/hardware-v5a.md — detailed board observations for a particular unit; technical reference only, not a firmware base or universal board-revision guarantee.
- SI4732 datasheet and Skyworks AN332, plus Si5351 datasheet/AN619, must be consulted against the actual board revision before changing command sequencing or clock properties.

## Second archive check

The Library's `GeekNest-V5A-MLR-latest.zip` was also materialized and inspected. It contains only five files: build metadata, firmware BIN, full-flash BIN, installer ZIP and checksum manifest. It contains no source tree. Its build metadata repeats project `tinyradio`, commit `21f9b52bfa57de85717beb8728c41059d63e1d4c`, `dirty: true`. Its binary hash differs from the smaller uploaded archive, so it is a separate build artifact from the same declared TinyRadio revision/dirty build state, not independent evidence of MI-MINO source provenance. Two larger diagnostic-source archives in the Library still have no authorized raw-byte materialization path in this session; their contents remain unverified.

## SI4732 specification cross-check (Skyworks AN332)

The official programming guide provides several concrete acceptance checks for the AM path:

- AM, SW and LW use the same AM/SW/LW receiver component and the same AM-prefixed commands; the mode distinction is not a separate receiver chip path.
- `REFCLK_FREQ` property 0x0201 must describe the actual prescaled clock. Its specified range is 31,130–34,406 Hz (or zero to disable AFC); the default is 32,768 Hz.
- `REFCLK_PRESCALE` property 0x0202 divides the external RCLK. The documented 32.768 kHz RCLK with prescale 1 is internally consistent, but software must ensure that the physical RCLK is actually present and remains valid while the AM carrier/AGC is active.
- AN332 says these clock properties are set/read only while the receiver is powered up. A power-down/reset or mode transition therefore needs a deliberate lifecycle check; do not assume an old property survives a fresh power-up.
- AM tune frequency is expressed in kHz, and tune completion is not proven by CTS alone. The driver must poll GET_INT_STATUS until STC is set, then read AM_TUNE_STATUS (0x42) and inspect VALID, returned frequency, RSSI and SNR.
- AN332 explicitly states that AM_TUNE_STATUS returns current frequency, RSSI, SNR and antenna-capacitor setting. These values are much more useful diagnostically than a display-only frequency or an S-meter bar.
- For SW mode, AN332's AM_TUNE_FREQ command description specifies the antenna tuning capacitor low byte as 1 (high byte 0); the automatic capacitor setting used for ordinary AM is not interchangeable with the documented SW setting.
- The guide lists standard SI4732 AM/SW/LW operating ranges; do not promise continuous 0–30 MHz reception from the SI4732 alone. Check the exact A10 device datasheet and the board's advertised band limits before finalizing UI presets.

This is the most actionable cross-check found so far: the first firmware audit should verify the SW-specific ANTCAP argument, AM tune-complete polling and RCLK/property order before changing gain, bandwidth or RF routing. These are source-level checks only; no register was written to the user's radio.

References:
- Skyworks AN332, REFCLK_FREQ/REFCLK_PRESCALE and AM tune sequence: https://www.skyworksinc.com/-/media/SkyWorks/SL/documents/public/application-notes/AN332.pdf
- AM_TUNE_STATUS response definition and AM tune sequence: AN332, command 0x42 and AM receiver programming example.

## Next implementation gate

Do not write a speculative RF patch from these documents. First locate an actual MI-MINO C/C++ source tree or a user-authorized repository commit. If none exists, the project must be reconstructed as a separately owned MI-MINO implementation with an explicit hardware abstraction and a read-only diagnostics stage; it must not be represented as a source patch to the commercial vendor firmware or as a TinyRadio-derived MI-MINO build.


## Expanded repository branch audit — 2026-12-29

A recursive Git tree inspection was performed on the following candidate branches/heads:

- `dev/mi-mino-foundation` — `08f994b8505b30ee658a3b21fc999bdc9e2e4e9b`
- `develop-lw-mw-sw-encoder-digital` — `a6c77010cbd806dc490ffd3c20d5e5c5d777ab3e`
- `fix/mi-mino-clean-mainline` — `d367d69db4376ed0063d5100b5cc2a6f3153f215`
- `fix/mi-mino-hf-original-profile` — `d15eed4401595302df61521fe48ee63c4e5978d8`
- `fix/mi-mino-rf-encoder-splash` — `9d3052b4efd1520b6a68613189b6b4ef5fd06eef`
- `backup-before-lw-mw-sw-encoder-digital` — `290d5ed9b9d6e999f237e83faf1b23e601de39ea`
- `review/digital-tools-foundation` — `e2c5c4aedde02bb90def0324a5cb535dbff57a6a`

The inspected trees contain project documentation, portable MLR helper modules, native tests and Python patch scripts. They do not contain a complete firmware source tree with the V5A board implementation, SI4732 driver, receiver application and independent build configuration. In particular, the `dev/mi-mino-foundation` workflow explicitly checks out the pinned TinyRadio repository into `upstream` before applying `tools/apply_mlr.py`. The latter script's docstring and file operations confirm that it copies MLR helper modules into that upstream tree and edits upstream board/audio/model files. The `fix/mi-mino-clean-mainline` workflow likewise checks out TinyRadio and invokes a sequence of scripts that patch its board and receiver files.

The existing RF diagnostics script is therefore not a standalone MI-MINO diagnostic implementation: it inserts readback/reporting code into `upstream/src/boards/v5a/board.c` and `upstream/src/app/receiver.c`. It must not be copied into a new MI-MINO firmware until an independently owned board/receiver layer exists and its register ownership is verified. Similarly, the existing HF profile script edits the TinyRadio model source and is not an independent implementation of the original GeekNest HF behavior.

### Development decision

No RF source patch was applied as part of this audit. That is deliberate: there is currently no verified MI-MINO-owned SI4732/board source target in the inspected repository branches. Writing a new patch against the TinyRadio overlay would violate the project's explicit source-base constraint; guessing an entirely new board implementation from secondary pin notes would risk breaking the working AIR and FM paths.

The next engineering stage is to create a clean, separately owned MI-MINO firmware source tree only after establishing its actual hardware contract and a known-good reference for the board revision. The first code in that tree must be a read-only hardware/receiver diagnostic layer with explicit ownership of SI4732, Si5351 and XL9555 interfaces. Until that exists, the only safe repository work is documentation, source provenance auditing and independent host-side tests. The Windows installer remains frozen and is not part of this stage.


## Public upstream source hunt — 2026-12-29

The public V5A firmware/manual repository `LuBiBi98/User-manual-for-V5A-radio` was inspected through its complete root contents. It publishes:
- commercial firmware images `FW_0.2.9.14.3`, `FW_0.2.9.14.5`, and `FW_0.2.9.14.6`;
- `FW_Yoradio_V5A_240602_FULL.bin`;
- user/assembly manuals, release notes, CH340 driver and Espressif flash utility.

It does **not** publish the commercial V5A C/C++ firmware source, SI4732 driver source, board-control source or a reproducible source build project.

The original author's OSHWHub V5A project page was also checked. It identifies an open-source hardware release and lists the open firmware attachment `FW_0.2.9.15.0_V5A_open.bin`; the accessible attachment list contains the binary and hardware/mechanical documents, not a firmware source tree. The author explicitly warns that open-source and production firmware images are not interchangeable. The hardware page describes the open hardware revision 0.2.11 and warns that commercial and open firmware use different encryption-chip arrangements. Therefore the open BIN is useful only as a separate reference target; it is not a safe replacement image for this commercial V5A and is not source code.

The complete candidate branch inventory of `to-ats/GeekNest-MLR-V5A` was checked at the Git tree level. All non-Phoenix candidate branches contain project documentation, MLR helper modules, tests and/or scripts, but no top-level independent `src/`, `include/`, `lib/`, `platformio.ini`, or equivalent complete MI-MINO firmware source/build tree. The only diagnostic Phoenix branch was deliberately excluded from this project work. This confirms that the missing radio source is not merely hidden on one of the known development branches.

### What can safely be reused

- Public hardware design information and component documentation, after matching the physical board revision.
- SI4732 programming documentation and independently licensed SI4732 driver/library code, after checking each component's license and adapting it to the V5A electrical design.
- The existing MLR portable helper modules and their host-side tests, where they do not depend on TinyRadio internals.
- The existing Windows installer as-is, with no GUI, backup, flash, partition or packaging changes.

### What cannot safely be treated as available

- The commercial GeekNest V5A firmware source: not found in the public repositories inspected.
- A source-equivalent of commercial firmware reconstructed from the commercial BIN: not established.
- The open-source V5A BIN as a drop-in firmware for the commercial radio: explicitly incompatible according to the hardware author.
- Existing MI-MINO-labelled overlay scripts as an independent MI-MINO receiver implementation: they patch TinyRadio upstream files.

### Implementation path

The project can proceed as an independent MI-MINO firmware reconstruction, not as a patch to the closed commercial firmware. Before any RF code is merged, obtain or establish a board-revision-specific hardware contract: exact ESP32 module/flash/PSRAM, SI4732 wiring and RCLK source, XL9555 pin map and polarity, audio routing/amplifier control, display/encoder wiring, and the original AIR mixer/LO switching truth table. Then create a separately owned ESP32 firmware target with:
1. a read-only board identity and I2C diagnostic layer;
2. a SI4732 AM lifecycle implementation with explicit reset, RCLK/reference properties, tune command, STC/VALID polling and raw RSSI/SNR readback;
3. a no-write XL9555 state snapshot;
4. independent host tests and a clean reproducible build;
5. FM/RDS and AIR implementation only after their exact original electrical sequences are verified.

Until the hardware contract is verified, no code should write XL9555 route bits, change Si5351 outputs, or alter the FM/AIR signal paths. This is the safe boundary between making progress and risking another radio regression.


## Private source archives: access result — 2026-12-29

The Library entries most likely to contain firmware/diagnostic sources were also retried through the authorized file-materialization path:
- `TO-ATS-mi-mino-V5A-DIAGNOSTICA-SORGENTI-CORRETTO.zip`
- `TO-ATS-mi-mino-V5A-DIAGNOSTICA-SORGENTI.zip`
- `GeekNest-V5A-MLR-build.zip`

The file service denied raw-byte materialization for all three entries because no authorized raw-byte path is available. Their contents therefore remain unverified in this session. The previously inspected `TO-ATS-mi-mino-V5A-Installer-AGGIORNATO-SORGENTI.zip` was accessible and contains installer sources plus prebuilt binaries, not the radio firmware source.

If one of the denied archives contains the original MI-MINO firmware source, it must be made available as a direct conversation upload (not only as a Library reference) before its contents can be audited and used. The exact most promising candidate is `TO-ATS-mi-mino-V5A-DIAGNOSTICA-SORGENTI-CORRETTO.zip`. Do not infer its contents from its filename.
