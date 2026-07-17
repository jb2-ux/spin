# SPIN — Smart Pricing Indicator/Notifier 🧺⚡

A wall-mounted e-paper status panel for a tumble dryer: live dryer state and
countdown, current/upcoming electricity price (Octopus Agile/Intelligent Go),
weather, and a two-button menu to remote-start a drying programme into the
next cheap-rate window.

Built for a Waveshare 4.2" e-paper panel (V2, SSD1683, 400x300, B/W) driven by
a Raspberry Pi Pico W running MicroPython, pulling data from Home Assistant
over its REST API (a hOn integration for the dryer, Octopus Energy for
tariff/dispatch data).

> The panel shown in the screenshots is named "Rachel's Fatigue Fighter" after
> the dryer it's mounted on - a personal touch, not the project's name. Feel
> free to rename yours to whatever you like; it's just a string in `ui.py`.

![status screen](docs/preview_running.png)

## Why MicroPython instead of ESPHome?

The original build ran on ESPHome, which is a much easier path for most
projects like this. It hit a hard wall here: **the current ESPHome
`epaper_spi` component has a known bug where the SSD1683 controller doesn't
wake from sleep between refreshes** (draws once at boot, then silently stops
updating). The mature `waveshare_epaper` component doesn't support this panel
revision at all in monochrome.

Waveshare's own MicroPython demo code drives the same panel perfectly, so the
fix was moving to MicroPython and porting the good parts of ESPHome's design
(the layout, the energy logic, the entity polling) by hand. See
[`docs/BUILD_LOG.md`](docs/BUILD_LOG.md) for the full story if you're curious
or hit the same wall.

## Features

- Live dryer status (idle / drying / paused / done / error) with countdown
- Programme name, and a "finished N minutes ago" timer once done
- Current electricity price, CHEAP/PEAK verdict, time to next cheap window
- Estimated cycle cost now vs. off-peak, for the "is it worth waiting" call
- Weather icon (sun/moon/cloud/rain/fog/snow, drawn in code, no image assets)
  and temperature, pulled from any HA `weather.*` entity
- Two-button (KEY0/KEY1) on-panel menu: pick a programme, see its max
  load/duration, and either start it now or queue a delayed start timed to
  land in the next cheap-rate window
- A safety gate that refuses to send a start command unless the dryer's own
  remote-control-enabled flag is on (these appliances require arming
  remote-start at the machine for safety - this respects that, it doesn't try
  to bypass it)
- Mixed refresh strategy: silent partial refreshes for routine ticks, full
  "flash to white then draw" refreshes on real state changes and periodically,
  to prevent e-paper ghosting from building up

## Hardware

- Raspberry Pi Pico W
- Waveshare Pico-ePaper-4.2 (V2, SSD1683 controller, 400x300, monochrome)
- Panel slotted directly onto the Pico's header, OR wired via the panel's
  SPI breakout socket if running the Pico off-board (pin map below)

| Signal | Pico GPIO |
|---|---|
| BUSY | GPIO13 |
| RST  | GPIO12 |
| DC   | GPIO8  |
| CS   | GPIO9  |
| SCK  | GPIO10 |
| DIN  | GPIO11 |
| KEY0 | GPIO15 |
| KEY1 | GPIO17 |

> KEY0/KEY1 GPIOs are specific to this physical unit and were found by GPIO
> scanning, not documented by Waveshare for this model - verify yours if the
> buttons don't respond (see `docs/BUTTON_SCAN.py`).

## Home Assistant prerequisites

- [hOn integration](https://github.com/Andre0512/hon) (HACS) for the Hoover/
  Haier dryer
- [Octopus Energy integration](https://github.com/BottlecapDave/HomeAssistant-OctopusEnergy)
  (HACS), if you want tariff/dispatch data
- A weather integration providing a `weather.*` entity
- A **long-lived access token** (HA profile -> Security tab)

## Setup

1. Flash MicroPython (the **Pico W** build, not plain Pico) onto the board
   via the usual BOOTSEL + drag-the-.uf2 method.
2. Copy every `.py` file in this repo onto the Pico (Thonny's Files panel,
   or `mpremote cp *.py :`).
3. Copy `secrets_example.py` to `secrets.py`, fill in your WiFi credentials,
   HA host/token, and your actual entity IDs (Developer Tools -> States in
   HA will show you the real names for your dryer/tariff/weather entities).
   **`secrets.py` is gitignored - never commit your real one.**
4. Edit the `PROGRAMS` table at the top of `ui.py` with your dryer's actual
   programme names/codes and their max load/duration (see
   [`docs/FINDING_PROGRAMS.md`](docs/FINDING_PROGRAMS.md) for how to get the
   authoritative list from your own hOn account).
5. Run `main.py`. First run needs a data cable; after that it's fully
   standalone on any USB power (see the power note below).
6. Confirm on the Pico's own header board (`BS` jumper on the `0`/4-line SPI
   side, `VCC` on `3V3`) if driving the panel directly rather than off the
   header socket.

### A note on USB power

Every test during development used a PC's USB port. The **first** time it ran
on a plain wall charger, on a shared two-port USB wall socket with another
device also charging, it failed to join WiFi (panel drew fine, network join
silently failed). This looks like a WiFi-join current-spike brownout on
underpowered/shared USB supplies, common on Pico W boards specifically. Use a
dedicated, decent-quality 5V/2A(+) USB charger and cable if the panel boots
but won't get online.

## Architecture

```
main.py        - boot, WiFi/NTP, button polling, screen state machine,
                  refresh-strategy decisions
ui.py          - all drawing: status screen, programme menu, confirm/result
                  screens, weather icons (drawn, no image files), PROGRAMS
                  table
ha_client.py   - talks to Home Assistant: one combined /api/template request
                  per poll (cheap on a microcontroller), plus
                  /api/services/hon/start_program for control
epd4in2_v2.py  - low-level SSD1683 driver, ported from Waveshare's official
                  demo, with two refresh modes:
                    display()       - full refresh
                    display_clean() - full refresh that FIRST flashes to
                                      solid white, guaranteeing a genuine
                                      physical pixel reset (see ghosting
                                      note below)
                    display_partial() - fast, flash-free refresh for routine
                                        ticks (clock, countdown)
efont.py       - tiny renderer for font_to_py-generated font modules
bebas*.py,
rob*.py        - generated font data (Bebas Neue, Roboto/Roboto Condensed,
                  via font_to_py) at the sizes the UI actually uses
```

### The ghosting fix, if you hit the same thing

Two separate SSD1683 quirks bit this build, both fixed in `epd4in2_v2.py`:

1. A plain full refresh (write same image to both RAM buffers, trigger
   update) doesn't force a genuine physical pixel reset - it just tells the
   controller "old = new", so accumulated ghosting from many partial
   refreshes survives it. `display_clean()` flashes to solid white first,
   which does force a real reset.
2. `display_partial()` has to flip an internal register into "diff old vs
   new" mode to do fast partial updates - and it never got flipped back.
   Every subsequent "full" refresh was silently still running in diff mode,
   only redrawing pixels whose RAM value changed - so old text whose RAM
   already matched the new (blank) image never got physically cleared. Fixed
   by restoring full-drive register state at the top of every full-mode
   refresh.

## Known limitations / ideas for later

- Programme list is hand-maintained in `ui.py`, not pulled live from hOn (the
  integration doesn't expose the full list as an HA entity; see
  `docs/FINDING_PROGRAMS.md` for how to get it once, via `pyhOn`)
- No OTA update mechanism yet - updates are copy-the-file-over-USB
- HA polling is a plain REST request every ~15s rather than a push
  subscription (WebSocket/MQTT would give instant updates and lower latency,
  at the cost of more plumbing)

## License

MIT - see [LICENSE](LICENSE).
