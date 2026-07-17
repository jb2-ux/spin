# Build log: how this ended up on MicroPython

Written up in case anyone else hits the same wall with this exact panel.

## Round 1: ESPHome + `epaper_spi`

Started on ESPHome (Pico W, `epaper_spi` platform, `model: SSD1683`). It
rendered the layout perfectly on first boot - fonts, icons, everything -
but **only ever refreshed once**. Every subsequent update, from a timer or
from an entity change, logged:

```
[E][epaper_spi:119]: Display already in state POWER_OFF
```

Investigation ruled out, in order: our config (a clean, trigger-free timer
config hit the same wall), the board (moved the whole thing to an ESP32-S3-
Zero, identical symptom), and the wiring/reset-pulse timing (matched
Waveshare's own reference values). That left the component itself: this is a
known, open bug where `epaper_spi`'s SSD1683 support doesn't correctly wake
the panel from its post-refresh sleep state.

## Round 2: ESPHome's other e-paper component

ESPHome's older, more mature `waveshare_epaper` component doesn't have this
wake bug - but it doesn't support this exact panel revision in monochrome
either. A model string exists for this panel's tricolour sibling, but not for
the plain black/white V2 board, and multiple other people with the identical
panel report a blank screen trying it.

## Round 3: MicroPython

Waveshare ships an official MicroPython demo (`epd4in2_V2.py`) for this exact
panel, and it works flawlessly out of the box - full, fast, and partial
refresh, no wake issues. That's the proof the hardware was never the
problem; both ESPHome components just have gaps for this specific SSD1683
panel revision.

So: ported the demo driver, then rebuilt everything ESPHome had given us for
free (entity polling, layout, energy logic, control) by hand:

- `ha_client.py` replaces ESPHome's automatic entity sync with a single
  combined `/api/template` REST request per poll (cheap, avoids issuing nine
  separate HTTP calls from a microcontroller)
- `ui.py` ports the layout, redrawn with `font_to_py`-generated fonts instead
  of ESPHome's built-in font handling
- Two-button control (menu, programme select, remote-start) became possible
  as a side effect - not achievable under ESPHome without a lot more custom
  component work, since the buttons needed direct GPIO polling logic anyway

## Ghosting, twice

Once running, e-paper ghosting (old text visibly surviving redraws) showed up
in two distinct forms, at two different points in development - worth noting
because the second one masqueraded as a hardware problem for a while:

1. **Ghosting building up over many partial refreshes.** A plain full
   refresh (write the same image into both the "old" and "new" RAM buffers,
   trigger update) didn't clear it - because the controller reads that as
   "nothing changed" and doesn't force a genuine pixel-level reset. Fixed by
   making a "clean" full-refresh mode that flashes to solid white *first*,
   then draws - a real physical reset rather than a RAM-pointer trick.

2. **Menu text surviving the return to the status screen, even with the
   fix above.** Traced to `display_partial()` flipping an internal register
   into "diff old vs new" mode to do its fast update - and never flipping it
   back. Every subsequent "full" refresh was silently still running in diff
   mode, so it only redrew pixels whose RAM value had changed; text whose RAM
   already matched the new (blank) image was left completely undriven, so it
   just sat there on the glass through repeated full refreshes. Fixed by
   explicitly restoring the full-drive register state at the top of every
   full-mode refresh, regardless of what partial refreshes came before it.
