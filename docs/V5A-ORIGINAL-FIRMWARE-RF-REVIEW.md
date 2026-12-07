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
