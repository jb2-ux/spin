# main.py  --  RACHEL'S FATIGUE FIGHTER v6.0 (programme menu edition)
# KEY1 opens the menu. KEY0 cycles (and cancels deeper in). KEY1 confirms:
# short press = start now, long hold = delayed start into the cheap window.

import network, ntptime, utime
from machine import Pin
from epd4in2_v2 import EPD_4in2_V2
import ha_client, ui

from secrets import WIFI_SSID, WIFI_PASSWORD
FETCH_EVERY_S = 15
FULL_EVERY    = 8       # deghost (clean full refresh) at least every N partials
MENU_TIMEOUT_S   = 20   # inactivity -> back to status
RESULT_TIMEOUT_S = 6    # result screen dwell

KEY0_GPIO = 15
KEY1_GPIO = 17
LONG_MS   = 1500        # hold KEY1 this long = delayed start


class Button:
    def __init__(self, gpio, long_ms=LONG_MS):
        self.pin = Pin(gpio, Pin.IN, Pin.PULL_UP)
        self.long_ms = long_ms
        self.down_at = None
        self.long_fired = False

    def poll(self):
        """Returns 'short', 'long', or None. Long fires while still held."""
        v = self.pin.value()
        now = utime.ticks_ms()
        ev = None
        if v == 0:                                   # pressed (active low)
            if self.down_at is None:
                self.down_at = now
                self.long_fired = False
            elif (not self.long_fired and
                  utime.ticks_diff(now, self.down_at) >= self.long_ms):
                self.long_fired = True
                ev = "long"
        else:                                        # released
            if self.down_at is not None:
                if (not self.long_fired and
                        utime.ticks_diff(now, self.down_at) >= 40):
                    ev = "short"
                self.down_at = None
                self.long_fired = False
        return ev


def _last_sunday(year, month):
    for day in range(31, 24, -1):
        if utime.localtime(utime.mktime((year, month, day, 12, 0, 0, 0, 0)))[6] == 6:
            return day
    return 25

def _is_bst(t):
    y, m, d, h = t[0], t[1], t[2], t[3]
    if m < 3 or m > 10: return False
    if 3 < m < 10:      return True
    if m == 3:
        ls = _last_sunday(y, 3);  return d > ls or (d == ls and h >= 1)
    ls = _last_sunday(y, 10);     return d < ls or (d == ls and h < 1)

def uk_now():
    t = utime.localtime()
    if _is_bst(t):
        t = utime.localtime(utime.mktime(t) + 3600)
    return t

def cheap_delay_min(t):
    """Minutes until the 23:30 window, rounded UP to hOn's 30-min steps.
    0 if we're already inside the window."""
    mins_now = t[3]*60 + t[4]
    if mins_now >= 23*60+30 or mins_now < 5*60+30:
        return 0
    delta = (23*60+30) - mins_now
    delta = ((delta + 29) // 30) * 30
    return min(delta, 1410)

def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        for _ in range(30):
            if wlan.isconnected(): break
            utime.sleep(1)
    return wlan.isconnected()


def main():
    epd = EPD_4in2_V2()
    fb = epd.image
    key0 = Button(KEY0_GPIO)
    key1 = Button(KEY1_GPIO)

    print("Connecting to WiFi...")
    if connect_wifi():
        print("WiFi connected, syncing time...")
        ntptime.host = "pool.ntp.org"
        for attempt in range(5):
            try:
                ntptime.settime(); print("Time synced"); break
            except Exception as e:
                print("NTP try %d failed: %s" % (attempt + 1, e))
                utime.sleep(2)
    else:
        print("WiFi failed")

    data, ha_ok = None, False
    last_fetch = utime.ticks_ms() - FETCH_EVERY_S*1000
    last_sig   = None
    partials   = 0
    last_state = None
    done_at    = None

    screen     = "status"          # status | menu | confirm | result
    menu_idx   = 0
    confirm_idx = 0
    last_press = utime.ticks_ms()
    result_at  = 0
    n_progs    = len(ui.PROGRAMS)

    def show_status(clean=True):
        nonlocal screen, last_sig, partials, done_at
        screen = "status"
        # Draw the status screen RIGHT NOW with a clean full refresh, rather
        # than waiting for the next data/minute tick to trigger it lazily.
        tt = uk_now()
        mode = ui.to_int(data.get("mode")) if data else -1
        dm = utime.ticks_diff(utime.ticks_ms(), done_at)//60000 if (done_at and mode == 5) else 0
        ui.draw_screen(fb, tt, data, ha_ok, dm)
        epd.display_clean(epd.buffer)
        partials = 0
        # keep the lazy path consistent so it doesn't instantly redraw again
        last_sig = (tt[3], tt[4], ha_ok, dm) + (tuple(sorted(data.items())) if data else ())

    def send_start(idx, delay_min):
        name, code, cap, dur = ui.PROGRAMS[idx]
        try:
            status, body = ha_client.start_program(code, delay_min)
            ok = (status == 200)
            l1 = "%s%s" % (name, (" in %dh %02dm" % (delay_min//60, delay_min%60))
                           if delay_min else " - starting now")
            l2 = "" if ok else ("HA said HTTP %d" % status)
            return ok, l1, l2
        except Exception as e:
            return False, "Could not reach HA", str(e)[:38]

    while True:
        now_ms = utime.ticks_ms()

        # background HA polling (all screens)
        if utime.ticks_diff(now_ms, last_fetch) >= FETCH_EVERY_S*1000:
            last_fetch = now_ms
            d = ha_client.fetch()
            if d: data, ha_ok = d, True
            else: ha_ok = False

        t = uk_now()
        ev0 = key0.poll()
        ev1 = key1.poll()
        if ev0 or ev1:
            last_press = now_ms

        remote_ok = (data.get("remote") == "on") if data else False
        door_open = (data.get("door") == "on") if data else False

        # ---------- screen state machine ----------
        if screen == "status":
            if ev1 == "short":
                screen = "menu"; menu_idx = 0
                ui.draw_menu(fb, menu_idx)
                epd.display_clean(epd.buffer)

        elif screen == "menu":
            if utime.ticks_diff(now_ms, last_press) > MENU_TIMEOUT_S*1000:
                show_status()
            elif ev0 == "short":
                menu_idx = (menu_idx + 1) % (n_progs + 1)
                ui.draw_menu(fb, menu_idx)
                epd.display_partial(epd.buffer)
            elif ev1 == "short":
                if menu_idx == n_progs:              # Back
                    show_status()
                else:
                    confirm_idx = menu_idx
                    screen = "confirm"
                    ui.draw_confirm(fb, confirm_idx, cheap_delay_min(t),
                                    remote_ok, door_open)
                    epd.display_partial(epd.buffer)

        elif screen == "confirm":
            if utime.ticks_diff(now_ms, last_press) > MENU_TIMEOUT_S*1000:
                show_status()
            elif ev0 == "short":                     # back to list
                screen = "menu"
                ui.draw_menu(fb, menu_idx)
                epd.display_partial(epd.buffer)
            elif ev1 in ("short", "long") and remote_ok:
                delay = cheap_delay_min(t) if ev1 == "long" else 0
                ok, l1, l2 = send_start(confirm_idx, delay)
                ui.draw_result(fb, ok, l1, l2)
                epd.display_clean(epd.buffer)
                screen = "result"; result_at = now_ms
                last_fetch = now_ms - FETCH_EVERY_S*1000 + 3000  # refetch soon
            elif ev1 in ("short", "long") and not remote_ok:
                # gate: redraw confirm (shows the NOT ARMED banner)
                ui.draw_confirm(fb, confirm_idx, cheap_delay_min(t),
                                remote_ok, door_open)
                epd.display_partial(epd.buffer)

        elif screen == "result":
            if (ev0 or ev1 or
                    utime.ticks_diff(now_ms, result_at) > RESULT_TIMEOUT_S*1000):
                show_status()

        # ---------- status rendering (only on status screen) ----------
        if screen == "status":
            mode = ui.to_int(data.get("mode")) if data else -1
            if mode == 5 and done_at is None: done_at = utime.ticks_ms()
            if mode != 5: done_at = None
            done_min = utime.ticks_diff(utime.ticks_ms(), done_at)//60000 if done_at else 0

            sig = (t[3], t[4], ha_ok, done_min) + (tuple(sorted(data.items())) if data else ())
            if sig != last_sig:
                last_sig = sig
                ui.draw_screen(fb, t, data, ha_ok, done_min)
                state = (mode, ha_ok, done_min > 0,
                         (data.get("program") if data else None),
                         (data.get("remote") if data else None),
                         (data.get("door") if data else None),
                         (data.get("dispatch") if data else None))
                full = (state != last_state) or (partials >= FULL_EVERY)
                last_state = state
                if full:
                    epd.display_clean(epd.buffer); partials = 0
                else:
                    epd.display_partial(epd.buffer); partials += 1

        utime.sleep_ms(50)


try:
    main()
except Exception as e:
    print("ERROR:", e)
