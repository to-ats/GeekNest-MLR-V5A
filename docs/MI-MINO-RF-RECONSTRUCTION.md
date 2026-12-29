# MI-MINO RF reconstruction — engineering baseline

Status: source audit / implementation gate  
Branch: `dev/mi-mino-rf-reconstruction`

## Non-negotiable project constraints

- MI-MINO remains the project firmware. Phoenix is unrelated and must not be used.
- Do not use TinyRadio as the firmware base. It may be consulted only as an independent technical reference.
- Preserve FM and RDS behavior.
- Preserve the original GeekNest V5A AIR RF chain: original route switching, SA602 mixer, Si5351 LO plan, 10.7 MHz IF and XL9555 sequencing. No high-side conversion, no new settling delays and no AIR gain overrides.
- Prioritize the silent/deaf LW/MW/SW/HF reception problem.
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
- Installer smoke test passes.
- Hardware acceptance is recorded separately: LW/MW/SW/HF receive known signals, FM/RDS unchanged, AIR unchanged and usable, encoder/menu controls verified.
- No firmware is called hardware-validated until the physical radio tests are actually completed.

## Current outcome

The audit confirms that the existing candidate branches are overlays over TinyRadio, not a standalone MI-MINO source. This commit records that finding and prevents further speculative RF changes. It does not claim to fix reception, compile a firmware, or produce an installer. The next code change must target a verified MI-MINO-owned SI4732/board implementation rather than adding another overlay to TinyRadio.


## Newly discovered MI-MINO source archives

A Library inventory found these user-owned archives:

- `TO-ATS-mi-mino-V5A-Installer-AGGIORNATO-SORGENTI.zip` (about 1.50 MB)
- `TO-ATS-mi-mino-V5A-PACCHETTO-VERIFICATO-PER-COMPILAZIONE.zip` (about 1.50 MB)
- `TO-ATS-mi-mino-V5A-DIAGNOSTICA-SORGENTI-CORRETTO.zip` (about 744 KB)
- `TO-ATS-mi-mino-V5A-DIAGNOSTICA-SORGENTI.zip` (about 58.9 MB)

These are now the first sources to inspect before any clean-room rewrite. The Library inventory exposes their names and sizes, but the available materialization path denied raw-byte access in this session; their contents have not been inspected. No claims are made about their source tree or buildability.

Next required input: make the exact archive `TO-ATS-mi-mino-V5A-Installer-AGGIORNATO-SORGENTI.zip` available as a conversation attachment (or provide an accessible repository URL). Audit it for source ownership, target board, dependencies, AIR/FM code paths, build instructions and tests. If it is incomplete or still patches TinyRadio, compare it with the other source archive before selecting a base.
