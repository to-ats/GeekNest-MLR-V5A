# V5A original firmware RF review

Date: 2026-12-07

## Purpose

This document records the comparison of the public GeekNest V5A firmware package and the existing MLR/TinyRadio-derived branch. It is an engineering note, not a claim that the commercial firmware has been reverse-engineered.

The current MLR review branch is based on TinyRadio. It must not be treated as a proven equivalent of the commercial GeekNest RF firmware. The new direction is to preserve the V5A receiver/front-end behavior and use MLR primarily for a restrained UI layer and optional digital/audio functions.

## Public reference repository inspected

Repository: https://github.com/LuBiBi98/User-manual-for-V5A-radio

Files present on its main branch:
- FW_0.2.9.14.3_for_V5A_240711.bin (1,854,928 bytes)
- FW_0.2.9.14.5_for_V5A_241027.bin (1,854,240 bytes)
- FW_0.2.9.14.6_for_V5A_241028.bin (1,853,664 bytes)
- FW_Yoradio_V5A_240602_FULL.bin (4,128,768 bytes)
- V5A_release_notes.txt
- English V5A user manual and assembly guide, dated 2024-10-30
- Flash Download Tool user manual

Important limitation: the three V5A firmware files are binary images, not source code. The published release-notes text currently ends at 0.2.9.14.3. It does not explain the changes in 0.2.9.14.5 or 0.2.9.14.6. Their filenames indicate later package dates, but do not establish which RF changes they contain. Do not infer undocumented fixes from version numbers.

## Confirmed release-note observations

- 0.2.9.14 (2024-06-24): NR logic optimized; RDS display can be enabled/disabled; AM/LSB/USB bands restored.
- 0.2.9.14.2 (2024-06-27): AIR NR logic adjusted; experimental AIR coverage widened from 2.3 MHz to 137 MHz. The notes explicitly warn that FM in this experimental range cannot play and image-frequency responses are present; shortwave reception was reported as possible in preliminary tests.
- 0.2.9.14.3 (2024-07-11): fixes a reboot when switching from full-band superheterodyne mode to FM; holding key 2 during power-on restores factory settings.

These notes make NR behavior and the AIR conversion path important comparison targets. They do not prove that the later 14.5/14.6 packages retained or changed those behaviors.

## Hardware facts from the V5A documentation

The published V5A hardware description identifies:
- ESP32 + flash + PSRAM platform
- SI4732 receiver
- SA602 mixer in the AIR superheterodyne path
- Si5351 local oscillator
- XL9555 I/O expander
- PCF8523 RTC
- front-end control signals named AMP to ANT_IN_SW (antenna path selection) and RADIO_LNA_SW (LNA power)
- AIR path with a low-pass filter and SA602 mixer

The same documentation states that open-source and commercial firmware are not interchangeable because the encryption-chip arrangement differs. The V5A open hardware/firmware project is a distinct target; do not flash an open BIN onto a commercial unit or vice versa.

## Comparison with the current MLR branch

The existing MLR branch README explicitly identifies TinyRadio as its receiver baseline. Its V5A RF implementation is therefore a useful source-code reference, but not proof of parity with the commercial firmware.

In the TinyRadio-derived branch:
- AM uses the SI4732 AM power-up/tune/status path.
- AIR is routed through the V5A conversion chain and fixed 10.7 MHz IF.
- The V5A board layer controls LNA/mixer/power through the I/O expander and uses the Si5351 for AIR conversion.
- The MLR patch changes the default AM soft-mute setting to OFF.

These are software facts about the TinyRadio-derived code only. They must not be presented as confirmed behavior of the commercial firmware.

## RF-first work plan

1. Preserve the existing radio as-is. No firmware flashing and no erase/factory reset during investigation.
2. Identify the installed firmware family from the actual device information if possible. The screen's PCB marking is hardware revision information, not a firmware version.
3. Keep the three published V5A BINs as archival comparison artifacts. Do not flash them as a diagnostic shortcut.
4. Obtain a full, verified 4 MiB flash backup before any future write operation, if the installed hardware/firmware permits a reliable readback.
5. Establish a controlled baseline on the user's radio: same antenna, supply, location, frequency, mode, bandwidth, AGC, soft mute and volume. Record AM/HF and AIR audio plus RSSI/SNR; compare with a known signal or a second receiver where possible.
6. In source code, keep the current TinyRadio RF path isolated while investigating the V5A hardware documentation and any legally available open-source V5A source. Do not transplant RF settings blindly.
7. For AM/HF, investigate AGC mode, gain index, bandwidth, soft mute, antenna-path selection and LNA power. Change one variable at a time; distinguish audio noise, RSSI calibration and actual sensitivity.
8. For AIR, verify the full chain: antenna routing, LNA power, SA602 mixer supply/operation, Si5351 LO frequency and output, filter path, 10.7 MHz IF tuning on the SI4732, and image responses. Do not claim AIR receive performance solely because the frequency tunes.
9. Keep FM/RDS unchanged unless a regression is demonstrated.
10. Only after RF parity is understood, port the small MLR UI changes. Move brightness into the dropdown menu and keep the original screen layout largely intact. A new audio spectrum is a later, isolated UI/DSP task.

## Immediate conclusions

- The public repository gives us valuable release history and firmware packages, but not the commercial firmware source.
- 0.2.9.14.2 is a documented experimental AIR/NR milestone; 0.2.9.14.3 contains a superheterodyne-to-FM reboot fix.
- There is insufficient public release-note evidence to claim what 0.2.9.14.5 and 0.2.9.14.6 changed.
- The current TinyRadio-derived MLR branch is not yet the requested original-firmware-based implementation.
- No firmware has been changed or flashed as part of this review.


## User A/B observations and revised direction (2026-12-08)

The following are user-reported listening observations, not laboratory measurements:

- The commercial V5A firmware identified by the user as **1.10d** received across the bands and is the best known working RF baseline on this particular radio. It still needed improvements, but the user reports that reception was present.
- TinyRadio also received MW stations, but with low audio level; the user wanted better reception and AIR support.
- The current MLR test firmware has stronger HF hiss and very few audible HF stations. With the antenna removed the hiss decreases but remains. The radio was running from its internal battery, not USB.
- On MW the current firmware audio level drops and hiss is less noticeable; with the earlier TinyRadio firmware some stations could still be heard, weakly.
- The user reports that later MLR iterations improved audio in some operating modes and that the AIR conversion work substantially reduced FM-related interference. Preserve those improvements unless A/B tests show a regression.

These observations do not establish whether the HF noise is caused by RF gain, the SI4732 demodulator/AGC, audio gain, front-end switching, or switching-supply coupling. Do not compensate by globally increasing audio volume or disabling/bypassing the external LNA.

### Revised engineering decision

Treat 1.10d as the **user-observed functional reference**, not as a source-code baseline: its exact binary/source and a verified dump have not yet been supplied or matched. The public open-source V5A binaries are a different firmware family and must not be substituted or flashed onto the user's commercial radio.

The current branch is explicitly TinyRadio-derived. Its current RF routing thresholds and AM defaults therefore cannot be assumed to reproduce 1.10d. In particular, the branch's AM AUTO profile resolves to a 3 kHz filter on SW and 6 kHz on LW/MW/AIR; this is a software default, not evidence that the commercial firmware used those settings or that they are optimal for this receiver.

### Next implementation sequence

1. Freeze the current AIR high-side conversion as a separately testable improvement. Keep its 10.7 MHz IF and Si5351 range checks; do not mix AIR changes into HF/MW diagnosis.
2. Compare the exact current branch against the known TinyRadio revision and inspect all MLR patches that touch SI4732 mode, AM bandwidth, AGC/gain, soft mute, volume/audio routing, XL9555 pins, and band routing.
3. Re-establish a conservative analog baseline: SI4732 AGC automatic; no unnecessary attenuation; AM soft mute off; no global audio-volume boost; preserve the external LNA and its control path.
4. Add diagnostics before changing RF behavior: log band/frequency/mode, selected route, XL9555 output/readback where supported, SI4732 AGC/gain/RSSI/SNR, bandwidth, soft mute, and audio level. Verify the actual expander pin states in each band.
5. A/B test LW/MW/HF/AIR at fixed frequency, antenna, volume and location. Separate receiver noise from audio-amplifier noise and from external interference. Investigate boost-converter coupling only if measurements support it.
6. Retain the successful MLR audio changes and AIR high-side conversion after isolated regression tests. Do not claim improved sensitivity until the physical V5A is tested.

### Evidence still needed for a true 1.10d comparison

A copy of the exact 1.10d firmware file or a full verified flash backup would allow identification and comparison of the installed image. Until then, 1.10d behavior remains a user-observed benchmark; no claim of reverse-engineering or parity is justified.

## Source-level audit of the current MLR build pipeline (2026-12-08)

The GitHub Actions workflow pins the TinyRadio upstream baseline to commit `21f9b52bfa57de85717beb8728c41059d63e1d4c`. This makes the current build reproducible, but it does not make it equivalent to commercial 1.10d.

### Confirmed code observations

- The receiver's existing serial report already exposes SI4732 RSSI, SNR, validity, AGC enabled state, gain index, soft-mute state, bandwidth, selected mode, and battery ADC/voltage. This is useful diagnostic telemetry and should be retained.
- The V5A board layer selects DIRECT below 2 MHz, LNA from 2 MHz to below 110 MHz, and AIR mixer at/above 110 MHz. Since the model's SW band begins at 1.711 MHz, the 1.711–1.999 MHz portion currently follows DIRECT, not LNA. This is an explicit threshold mismatch with the broad label "SW/HF uses LNA"; it is not proof that changing the threshold improves reception. Compare it against the physical board behavior before altering it.
- The route change writes the XL9555 output through a read-modify-write helper that verifies the output register. However, the current user-facing/serial report does not expose the selected route or the XL9555 output/configuration readback. Add this to diagnostics before changing route thresholds.
- The receiver already logs AGC/gain/BW/soft-mute and audio volume separately. Do not increase global volume to compensate for low RF signal.
- The MLR RF-key patch inserts an AM AUTO option and maps it to 3 kHz on SW and 6 kHz on LW/MW/AIR. This is an MLR-selected default, not a recovered 1.10d profile. Keep the existing manual bandwidth choices available.
- The AIR high-side patch is isolated in the build pipeline and changes the AIR LO to RF + 10.7 MHz; its image is RF + 21.4 MHz. Do not mix this change into HF/MW experiments.

### Build status and limits

GitHub Actions run 515 for commit `ee35d0d79e8f1d7d029d46fae2b1703a479bbf0a` completed successfully. That confirms the pinned-source patching, native tests, V5A build/package and installer verification in CI. It does **not** validate RF sensitivity, audio quality, AIR reception, or compatibility with the user's commercial V5A on physical hardware.

### Next safe code change

Add a diagnostic-only RF snapshot that reports, on band transitions and on demand:
- requested RF and SI4732 receiver/IF frequency;
- selected DIRECT/LNA/AIR route;
- XL9555 output and configuration register readback for both ports;
- SI4732 mode, RSSI, SNR, AGC state, gain index, bandwidth and soft mute;
- audio volume and battery voltage.

No RF threshold, LNA enable, AGC profile, audio gain, or AIR conversion behavior is to be changed in that diagnostic commit. Once the actual register states are visible, investigate the 1.711–1.999 MHz route and HF noise with controlled A/B tests. A route change must be a separate commit and must preserve the existing LNA hardware path.
