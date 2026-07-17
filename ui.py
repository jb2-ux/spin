# ui.py
# RACHEL'S FATIGUE FIGHTER - panel layout (v5.1).
# Portable: draws onto any framebuf-like object. Shared by the Pico and
# the desktop preview, so layout tweaks can be tested without flashing.

import efont
import bebas54, bebas36, bebas22, robc24, rob15, rob15b, rob20b

W = 1   # white
B = 0   # black

MONTHS = ("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec")

CYCLE_KWH = 1.7
NIGHT_P   = 8.0

# ---------------- programme menu ----------------
# (display name, hOn code, max load, duration) - edit/reorder freely.
PROGRAMS = (
    ("100% Custom", "iot_dry_100_custom", "10kg",  "3:18"),
    ("Eco",         "hqd_eco",            "10kg",  "3:27"),
    ("Genius",      "hqd_genius",         "0.5kg", "0:59"),
    ("Save & Dry",  "hqd_save_and_dry",   "1kg",   "0:17"),
    ("Special 45'", "hqd_special_45",     "0.5kg", "0:40"),
    ("Quick 30'",   "hqd_quick_30",       "0.5kg", "0:30"),
    ("Delicates",   "hqd_delicate",       "2.5kg", "0:57"),
)

# ---------------- weather icons (24px box) ----------------
def icon_sun(fb, x, y, fg):
    cx, cy = x+12, y+12
    fb.ellipse(cx, cy, 5, 5, fg, True)
    fb.line(cx-9, cy, cx+9, cy, fg); fb.line(cx, cy-9, cx, cy+9, fg)
    fb.line(cx-7, cy-7, cx+7, cy+7, fg); fb.line(cx-7, cy+7, cx+7, cy-7, fg)

def icon_moon(fb, x, y, fg, bg):
    cx, cy = x+11, y+12
    fb.ellipse(cx, cy, 8, 8, fg, True)
    fb.ellipse(cx+5, cy-3, 7, 7, bg, True)

def icon_cloud(fb, x, y, fg, dy=0):
    fb.ellipse(x+7,  y+13+dy, 6, 5, fg, True)
    fb.ellipse(x+13, y+9+dy,  6, 6, fg, True)
    fb.ellipse(x+18, y+13+dy, 5, 4, fg, True)
    fb.fill_rect(x+5, y+13+dy, 18, 5, fg)

def icon_suncloud(fb, x, y, fg):
    cx, cy = x+7, y+7
    fb.ellipse(cx, cy, 4, 4, fg, True)
    fb.line(cx-7, cy, cx+7, cy, fg); fb.line(cx, cy-7, cx, cy+7, fg)
    icon_cloud(fb, x+2, y+3, fg)

def icon_rain(fb, x, y, fg, heavy):
    icon_cloud(fb, x, y, fg, dy=-4)
    n = 5 if heavy else 3
    for i in range(n):
        sx = x + 5 + i * (4 if heavy else 6)
        fb.line(sx, y+16, sx-2, y+21, fg)
        if heavy:
            fb.line(sx+1, y+16, sx-1, y+21, fg)

def icon_fog(fb, x, y, fg):
    offs = (0, 1, 2, 2, 1, 0)
    for row in range(4):
        yb = y + 4 + row * 6
        for px in range(22):
            yy = yb + offs[px % 6]
            fb.pixel(x+px, yy, fg)
            fb.pixel(x+px, yy+1, fg)

def icon_snow(fb, x, y, fg):
    icon_cloud(fb, x, y, fg, dy=-4)
    for i in range(3):
        fb.fill_rect(x + 6 + i*6, y + 19, 2, 2, fg)

def draw_weather(fb, cond, x, y, fg, bg):
    c = (cond or "").strip()
    if c in ("sunny", "clear"):                 icon_sun(fb, x, y, fg)
    elif c == "clear-night":                    icon_moon(fb, x, y, fg, bg)
    elif c == "partlycloudy":                   icon_suncloud(fb, x, y, fg)
    elif c == "fog":                            icon_fog(fb, x, y, fg)
    elif c in ("rainy", "snowy-rainy"):         icon_rain(fb, x, y, fg, False)
    elif c in ("pouring", "lightning-rainy",
               "lightning", "hail"):            icon_rain(fb, x, y, fg, True)
    elif c == "snowy":                          icon_snow(fb, x, y, fg)
    else:                                       icon_cloud(fb, x, y, fg)

# ---------------- helpers ----------------
def to_int(s, default=-1):
    try:    return int(float(s))
    except: return default

def to_float(s, default=None):
    try:    return float(s)
    except: return default

def chip(fb, x, y, w, label, filled):
    lw = efont.width(rob15, label)
    tx = x + (w - lw)//2
    if filled:
        fb.fill_rect(x, y, w, 20, B)
        efont.draw(fb, rob15, label, tx, y+3, W)
    else:
        fb.rect(x, y, w, 20, B)
        efont.draw(fb, rob15, label, tx, y+3, B)

# ---------------- the screen ----------------
def draw_screen(fb, t, data, ha_ok, done_min):
    fb.fill(W)
    fb.rect(0, 0, 400, 300, B)
    fb.rect(1, 1, 398, 298, B)

    # ---------- header band ----------
    # Title top-left, larger, its top edge level with the date/time text.
    # Right side: [date  time] on top row, [icon temp] beneath.
    fb.fill_rect(3, 3, 394, 58, B)

    efont.draw(fb, rob20b, "RACHEL'S FATIGUE FIGHTER", 12, 12, W)   # title: large, top-aligned

    # row 1 (right): date + time  (top edge at y=12, same as title top)
    tstr = "%02d:%02d" % (t[3], t[4])
    dstr = "%s %02d" % (MONTHS[t[1]-1], t[2])
    tx = 384 - efont.width(rob15, tstr)
    efont.draw(fb, rob15, tstr, tx, 12, W)
    dx = tx - 12 - efont.width(rob15, dstr)
    efont.draw(fb, rob15, dstr, dx, 12, W)

    # row 2 (right): weather icon + temp
    if data:
        temp = to_float(data.get("temp"))
        if temp is not None:
            ts = "%d°C" % round(temp)
            px = 384 - efont.width(rob15, ts)
            efont.draw(fb, rob15, ts, px, 36, W)
            draw_weather(fb, data.get("weather"), px - 28, 32, W, B)

    # ---------- state ----------
    mode   = to_int(data.get("mode"))      if data else -1
    remain = to_int(data.get("remaining")) if data else -1
    rate   = to_float(data.get("rate"))    if data else None
    paused   = data.get("paused")   == "on" if data else False
    door     = data.get("door")     == "on" if data else False
    remote   = data.get("remote")   == "on" if data else False
    dispatch = data.get("dispatch") == "on" if data else False
    program  = (data.get("program") or "")  if data else ""
    nolink = (data is None) or not ha_ok

    if   nolink:    st = 5
    elif mode == 6: st = 4
    elif mode == 2: st = 1                 # CONFIRMED running
    elif mode == 5: st = 3
    elif mode == 1: st = 0                 # CONFIRMED idle
    elif mode == 3 or paused: st = 2
    else:           st = 0

    mins_now  = t[3]*60 + t[4]
    in_window = mins_now >= 23*60+30 or mins_now < 5*60+30
    cheap = dispatch or in_window or (rate is not None and rate <= 0.10)

    # ---------- left: dryer ----------
    efont.draw(fb, rob15, "DRYER", 14, 70, B)
    hero = ("IDLE","DRYING","PAUSED","DONE","ERROR","NO DATA")[st]
    efont.draw(fb, bebas54, hero, 12, 88, B)

    if st == 5:
        efont.draw(fb, rob15, "Waiting for Home Assistant.", 14, 152, B)
        efont.draw(fb, rob15, "Check HA link / token.", 14, 172, B)
    elif st in (1, 2):
        if remain >= 0:
            efont.draw(fb, robc24, "%d min left" % remain, 14, 150, B)
        efont.draw(fb, rob15, program[:26], 14, 184, B)
    elif st == 3:
        if done_min > 0:
            efont.draw(fb, robc24, "Finished %dm ago" % done_min, 14, 150, B)
        else:
            efont.draw(fb, robc24, "Just finished", 14, 150, B)
        efont.draw(fb, rob15, "Ready to unload", 14, 184, B)
    else:
        efont.draw(fb, robc24, "Ready when you are", 14, 150, B)

    # ---------- right: energy ----------
    fb.vline(250, 68, 182, B)
    efont.draw(fb, rob15, "ENERGY", 262, 70, B)
    efont.draw(fb, bebas36, "CHEAP" if cheap else "PEAK", 262, 86, B)
    if rate is not None:
        efont.draw(fb, rob15, "%.1fp/kWh" % (rate*100.0), 262, 120, B)

    fb.hline(262, 142, 126, B)
    if in_window:
        efont.draw(fb, rob15, "CHEAP UNTIL", 262, 148, B)
        efont.draw(fb, robc24, "05:30", 262, 164, B)
    elif dispatch:
        efont.draw(fb, rob15, "SMART DISPATCH", 262, 148, B)
        efont.draw(fb, robc24, "LIVE NOW", 262, 164, B)
    else:
        efont.draw(fb, rob15, "NEXT CHEAP", 262, 148, B)
        dm = (23*60+30) - mins_now
        if dm < 0: dm += 24*60
        if dm >= 90:
            efont.draw(fb, robc24, "23:30 (~%dh)" % ((dm+30)//60), 262, 164, B)
        else:
            efont.draw(fb, robc24, "23:30 (%dm)" % dm, 262, 164, B)

    fb.hline(262, 196, 126, B)
    efont.draw(fb, rob15, "CYCLE ~%.1f kWh" % CYCLE_KWH, 262, 202, B)
    # "Night" is an estimate of the off-peak rate for planning - EXCEPT when
    # we're actually inside the cheap window right now, in which case the
    # live rate IS the night rate, so show that instead of the fixed guess
    # (otherwise Now/Night can show two different numbers for the same
    # window, which reads as a bug rather than "now" vs "typical night").
    night_p = (rate * 100.0) if (in_window and rate is not None) else NIGHT_P
    night_is_estimate = not (in_window and rate is not None)
    if rate is not None:
        efont.draw(fb, rob15, "Now %dp" % round(CYCLE_KWH*rate*100.0), 262, 220, B)
        efont.draw(fb, rob15, "%sNight %dp" % ("~" if night_is_estimate else "",
                   round(CYCLE_KWH*night_p)), 262, 236, B)
    else:
        efont.draw(fb, rob15, "Night ~%dp" % round(CYCLE_KWH*NIGHT_P), 262, 220, B)

    # ---------- footer chips ----------
    fb.hline(3, 254, 394, B)
    chip(fb, 12, 262, 84, "NO LINK" if nolink else "LINK OK", nolink)
    if door:
        chip(fb, 104, 262, 96, "DOOR OPEN", True)
    chip(fb, 208, 262, 96, "REMOTE OK" if remote else "REM OFF",
         (not remote) and (not nolink))

    # debug + version
    efont.draw(fb, rob15, "m%d r%d" % (mode, remain), 316, 262, B)
    efont.draw(fb, rob15, "RFF v6.0", 316, 278, B)


# ---------------- menu screens ----------------
def draw_menu(fb, idx):
    """Programme select list. idx 0..len(PROGRAMS) - last index is Back."""
    fb.fill(W)
    fb.rect(0, 0, 400, 300, B)
    fb.rect(1, 1, 398, 298, B)
    fb.fill_rect(3, 3, 394, 34, B)
    efont.draw(fb, rob15b, "SELECT PROGRAM", 12, 12, W)
    efont.draw(fb, rob15, "KEY0 next   KEY1 select", 200, 12, W)

    y = 46
    n = len(PROGRAMS)
    for i, (name, code, cap, dur) in enumerate(PROGRAMS):
        label = "%s (max %s/%s)" % (name, cap, dur)
        if i == idx:
            fb.fill_rect(6, y - 3, 388, 25, B)
            efont.draw(fb, rob15, label, 14, y, W)
        else:
            efont.draw(fb, rob15, label, 14, y, B)
        y += 27
    # Back entry
    if idx == n:
        fb.fill_rect(6, y - 3, 388, 25, B)
        efont.draw(fb, rob15, "< Back", 14, y, W)
    else:
        efont.draw(fb, rob15, "< Back", 14, y, B)


def draw_confirm(fb, prog_idx, delay_min, remote_ok, door_open):
    """Confirm screen for PROGRAMS[prog_idx]."""
    name, code, cap, dur = PROGRAMS[prog_idx]
    fb.fill(W)
    fb.rect(0, 0, 400, 300, B)
    fb.rect(1, 1, 398, 298, B)
    fb.fill_rect(3, 3, 394, 34, B)
    efont.draw(fb, rob15b, "CONFIRM START", 12, 12, W)

    efont.draw(fb, robc24, name, 14, 52, B)
    efont.draw(fb, rob15, "max %s / %s   (%s)" % (cap, dur, code), 14, 84, B)
    fb.hline(10, 108, 380, B)

    y = 120
    if not remote_ok:
        fb.fill_rect(10, y, 380, 26, B)
        efont.draw(fb, rob15b, "REMOTE NOT ARMED", 20, y + 5, W)
        y += 36
        efont.draw(fb, rob15, "Arm remote start on the dryer,", 14, y, B); y += 20
        efont.draw(fb, rob15, "then come back and try again.", 14, y, B); y += 30
    else:
        efont.draw(fb, rob15b, "KEY1 press:  START NOW", 14, y, B); y += 24
        if delay_min > 0:
            efont.draw(fb, rob15b, "KEY1 hold:   START AT ~23:30", 14, y, B); y += 20
            efont.draw(fb, rob15, "(delayed %dh %02dm, cheap window)"
                       % (delay_min // 60, delay_min % 60), 14, y, B); y += 26
        else:
            efont.draw(fb, rob15, "(cheap window now - no delay needed)", 14, y, B); y += 26
        if door_open:
            efont.draw(fb, rob15b, "! Door is open - close it first", 14, y, B); y += 24

    efont.draw(fb, rob15, "KEY0: back", 14, 268, B)


def draw_result(fb, ok, line1, line2):
    fb.fill(W)
    fb.rect(0, 0, 400, 300, B)
    fb.rect(1, 1, 398, 298, B)
    fb.fill_rect(3, 3, 394, 34, B)
    efont.draw(fb, rob15b, "PROGRAM START", 12, 12, W)
    efont.draw(fb, bebas54, "SENT" if ok else "FAILED", 14, 70, B)
    efont.draw(fb, rob15, line1, 14, 150, B)
    if line2:
        efont.draw(fb, rob15, line2, 14, 172, B)
    efont.draw(fb, rob15, "Returning to status...", 14, 268, B)
