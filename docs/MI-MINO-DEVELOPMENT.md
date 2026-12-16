# MI-MINO — development baseline

## Project identity

MI-MINO is the primary firmware for the GeekNest V5A. Phoenix is a comparison
reference only. Phoenix code may be considered only after its dependencies,
hardware assumptions, memory use, GPIO use, display driver and RF/audio path
have been checked against the V5A.

Do not rename the firmware to Phoenix or replace the V5A/TinyRadio architecture
with an ATS Mini architecture.

## Hardware baseline

- Target: GeekNest V5A, classic ESP32, 4 MiB flash.
- Receiver: SI4732-A10 with the V5A RF/front-end path.
- HF tuning range: 2.3–26.1 MHz, subject to the receiver and board limits.
- FM broadcast: preserve existing V5A path and RDS.
- Air AM: 118–137 MHz through the V5A SA602/Si5351 path; hardware verification
  remains mandatory.
- Audio sampling path described by the V5A source: analog SI4732 audio to
  GPIO34 / ADC1_CH6, I2S0 DMA at 16 kHz. Verify on the physical PCB revision.
- Do not enable PSRAM or change GPIO12 strap behaviour without a separate
  electrical and boot validation.

## Development order

1. **Baseline and controls** — make the build reproducible; verify encoder,
   short/long press, volume keys, tuning step selection, band changes and
   settings persistence. Preserve the existing RF path.
2. **Receiver/UI** — implement the MI-MINO menu and display refinements without
   changing receiver control semantics unexpectedly. Keep FM RDS visible and
   preserve the selectable RF controls.
3. **Audio diagnostics** — verify sample continuity, clipping, CPU/RAM headroom
   and FIFO overrun counters before any decoder is added.
4. **UTC and QTH** — add Wi-Fi/NTP and manual Maidenhead locator configuration
   as optional services that never block analogue reception.
5. **Digital proof of concept** — test FT8/FT4 against known audio captures and
   a reference decoder. If local decoding exceeds the ESP32 resource budget,
   provide a real external audio/data path instead of simulated decodes.
6. **DX and information pages** — only display real decoded stations, valid
   distance/bearing calculations, and sourced propagation/weather data.
7. **Additional decoders** — CW, RTTY, PSK31, WSPR and NAVTEX one at a time,
   each with reproducible test vectors.

A branch-only GitHub Actions workflow validates both overlay stages, native tests, the
V5A package and its flash layout. Its artifact is a candidate for analysis, not a
radio-ready release.

## Non-negotiable acceptance gates

- No Phoenix binary is ever flashed to the V5A.
- No RF front-end changes in the first software phase.
- Every imported component must compile for the classic ESP32 V5A target and
  be checked for pin, peripheral, memory and timing conflicts.
- Native tests and firmware/package validation must pass before publishing a
  candidate binary.
- A successful build is not proof of hardware operation.
- Never recommend installation until the user has a verified full 4 MiB backup
  and the candidate application image and flash offset have been checked.
- Do not claim NFM 70–80 MHz, 30 MHz HF coverage, or any decoder is supported
  until the V5A hardware path and implementation have been verified.
