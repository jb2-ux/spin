# BUTTON_SCAN.py
# Not part of the main firmware - a throwaway diagnostic used once to find
# which GPIOs KEY0/KEY1 actually land on for this physical unit. Waveshare's
# published pinout for the smaller Pico-ePaper boards (GP2/GP3) does NOT
# match the 4.2" board - its docs don't list button GPIOs at all.
#
# Run this standalone, press each button, and note which GPIO number appears
# in the LOW list. Safe to run repeatedly; doesn't touch the display.

from machine import Pin
import utime

# All plausible GPIOs (skip 8-13 = display SPI pins, 23-25/29 = WiFi chip)
candidates = [0, 1, 2, 3, 4, 5, 6, 7, 14, 15, 16, 17, 18, 19, 20, 21, 22, 26, 27]
pins = {g: Pin(g, Pin.IN, Pin.PULL_UP) for g in candidates}

print("Resting values (note any that are already 0 - that's just noise):")
utime.sleep_ms(300)
print("LOW at rest:", [g for g, p in pins.items() if p.value() == 0])
print("--- now press and HOLD each button in turn ---")

while True:
    low = [g for g, p in pins.items() if p.value() == 0]
    print("LOW:", low)
    utime.sleep_ms(200)
