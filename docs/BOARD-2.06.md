# Waveshare ESP32-S3-Touch-AMOLED-2.06 (the watch): experimental

Tamanimals also builds for Waveshare's 2.06" watch board. The support comes from the TamaPoke fork,
where the pins and parts below were checked on a real board. **Tamanimals itself has not been run
on a watch yet.**

| Item | Value |
|---|---|
| Chip | ESP32-S3, 32 MB flash, 8 MB OPI PSRAM. The firmware uses the same partition scheme as the round board, so the save sits at the same place |
| Panel | CO5300 QSPI, 410 x 502, column offset 22. Pins SCLK 11, CS 12, RST 8, SDIO 4-7 |
| Touch | FT3168 at I2C 0x38, INT 38, RST 9. It needs a reset pulse on GPIO9 before the first I2C access. Read with Waveshare's `Arduino_FT3x68` (the Arduino_DriveBus library) |
| I2C (SDA 15, SCL 14) | ES8311 audio 0x18, AXP2101 power 0x34, FT3168 0x38, ES7210 0x40, PCF85063 clock 0x51, QMI8658 motion 0x6B |
| Audio | I2S MCLK 16, BCLK 41, WS 45, DOUT 40, DIN 42, amplifier enable 46 |
| Battery | 3.7 V 1S LiPo with an MX1.25 2-pin plug. Check the polarity before connecting it |

## How the screen is used
- The game still draws a 466 x 466 design. The frame buffer is 466 x 502: the design sits in the
  middle with an 18-row band above and below, and the central 410 columns go to the glass.
- The main screen uses the extra rows: the clock row, steps and streak move up, the bars and buttons
  move down, the menu icon sits top right, all clear of the rounded corners.
- The other screens keep the round layout. Items at the very edge are moved inward, and the region
  chooser shows 4 rows per page.

## Battery settings (from TamaPoke v1.58-1.60)
- **Screen off after** (Care page): Never, 10 s, 20 s, 30 s, 1 min or 2 min. The watch starts at 20 s, the round board at Never (its 3-minute auto-off still applies).
- **Standby clock** (Care page): on by default on both boards. It only shows while plugged in, never on battery; switch it off and the screen goes fully dark when plugged in too.
- While the screen is off the watch always powers the panel down and reads touch more slowly. In
  TamaPoke's short runs on a 400 mAh watch this halved the screen-off drain, from about 12 % to 6 % an hour.
- `POWER` over USB serial prints the drain per screen state and an estimate of the hours left.

## Building
Build with `-DTP_BOARD_206` and 32 MB of flash. Waveshare's Arduino_DriveBus library (from the
board's example package) must be in your Arduino libraries folder, or passed with `--libs206`:

```bash
python tools/build_web.py --libs206 path/to/folder/with/Arduino_DriveBus
```

Only set `compiler.cpp.extra_flags` and `compiler.c.extra_flags`. Overriding `build.extra_flags`
drops the board's USB settings and the build fails.

The emulator's watch layout is `-DTP_LAYOUT_206`. `python tools/gen/watch_shots.py` captures every
screen as the full 410 x 502 glass into `build/watch-shots/`.
