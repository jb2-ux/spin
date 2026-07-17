# epd4in2_v2.py
# Waveshare Pico-ePaper-4.2 V2 (SSD1683, 400x300) MicroPython driver.
# Trimmed from Waveshare's official epd4in2_V2.py demo (the proven working code).
# Exposes: display(buf) = clean full refresh, display_partial(buf) = fast no-flash refresh.

from machine import Pin, SPI
import framebuf
import utime

EPD_WIDTH  = 400
EPD_HEIGHT = 300

RST_PIN  = 12
DC_PIN   = 8
CS_PIN   = 9
BUSY_PIN = 13


class EPD_4in2_V2:
    def __init__(self):
        self.reset_pin = Pin(RST_PIN, Pin.OUT)
        self.busy_pin  = Pin(BUSY_PIN, Pin.IN, Pin.PULL_UP)
        self.cs_pin    = Pin(CS_PIN, Pin.OUT)
        self.width  = EPD_WIDTH
        self.height = EPD_HEIGHT

        # SPI FIRST. Force MISO onto GP28 (unused) so it can't grab GP8 - GP8 is
        # both the default SPI1 MISO pin AND our DC line. That clash is what
        # garbles the panel and hangs BUSY.
        self.spi = SPI(1, baudrate=4_000_000, polarity=0, phase=0,
                       sck=Pin(10), mosi=Pin(11), miso=Pin(28))

        # DC claimed AFTER SPI so it definitively owns GP8.
        self.dc_pin = Pin(DC_PIN, Pin.OUT)

        # 1bpp framebuffer: bit 1 = white, bit 0 = black (matches this panel's RAM)
        self.buffer = bytearray(self.height * self.width // 8)
        self.image  = framebuf.FrameBuffer(self.buffer, self.width, self.height,
                                           framebuf.MONO_HLSB)

        self.init()
        self.clear()
        utime.sleep_ms(500)

    # --- low level ---
    def _delay(self, ms):
        utime.sleep_ms(ms)

    def _reset(self):
        for _ in range(4):
            self.reset_pin.value(1); self._delay(20)
            self.reset_pin.value(0); self._delay(2)
        self.reset_pin.value(1); self._delay(20)

    def _cmd(self, c):
        self.dc_pin.value(0); self.cs_pin.value(0)
        self.spi.write(bytearray([c]))
        self.cs_pin.value(1)

    def _data(self, d):
        self.dc_pin.value(1); self.cs_pin.value(0)
        self.spi.write(bytearray([d]))
        self.cs_pin.value(1)

    def _data_buf(self, buf):
        self.dc_pin.value(1); self.cs_pin.value(0)
        self.spi.write(bytearray(buf))
        self.cs_pin.value(1)

    def _wait_busy(self):
        t0 = utime.ticks_ms()
        while self.busy_pin.value() == 1:          # HIGH = busy, LOW = idle
            self._delay(10)
            if utime.ticks_diff(utime.ticks_ms(), t0) > 30000:
                print("EPD: busy timeout")
                break

    def _turn_on(self):
        self._cmd(0x22); self._data(0xF7)          # full update sequence
        self._cmd(0x20)
        self._wait_busy()

    def _turn_on_partial(self):
        self._cmd(0x22); self._data(0xFF)          # partial update sequence
        self._cmd(0x20)
        self._wait_busy()

    # --- public API ---
    def init(self):
        self._reset()
        self._wait_busy()
        self._cmd(0x12)                             # SWRESET
        self._wait_busy()
        self._cmd(0x21); self._data(0x40); self._data(0x00)
        self._cmd(0x3C); self._data(0x05)
        self._cmd(0x11); self._data(0x03)
        self._cmd(0x44); self._data(0x00); self._data(0x31)
        self._cmd(0x45); self._data(0x00); self._data(0x00); self._data(0x2B); self._data(0x01)
        self._cmd(0x4E); self._data(0x00)
        self._cmd(0x4F); self._data(0x00); self._data(0x00)
        self._wait_busy()

    def clear(self):
        n = self.width * self.height // 8
        self._cmd(0x24); self._data_buf(b'\xff' * n)
        self._cmd(0x26); self._data_buf(b'\xff' * n)
        self._turn_on()

    def _full_mode(self):
        # display_partial() flips reg 0x21 into old/new DIFF mode and changes
        # the border setting - and they STAY that way. A "full" refresh run in
        # diff mode only drives pixels whose RAM value changed, so physically-
        # black leftovers whose RAM is already white never get cleared (the
        # "menu text survives going back to status" bug). Restore full-drive
        # register state before every full-mode update.
        self._cmd(0x3C); self._data(0x05)                  # border
        self._cmd(0x21); self._data(0x40); self._data(0x00)  # bypass old RAM

    def display(self, buf):
        # Full refresh (the clean, flashy one). Also writes the "old" RAM so the
        # next partial refresh has a correct base image to diff against.
        self._full_mode()
        self._cmd(0x24); self._data_buf(buf)
        self._cmd(0x26); self._data_buf(buf)
        self._turn_on()

    def display_clean(self, buf):
        # HARD reset: flash to solid white first, then draw the real image.
        # A normal full refresh only tells the controller "old = new" - it
        # doesn't force a genuine physical reset of every pixel, so ghosting
        # built up over many partial refreshes can survive it. Flashing to
        # white first physically clears every cell before the new content
        # lands, which reliably kills accumulated ghosting. Costs one extra
        # ~2s flash, so use it for state changes / periodic deghosts, not
        # every tick.
        self._full_mode()
        n = self.width * self.height // 8
        self._cmd(0x24); self._data_buf(b'\xff' * n)
        self._cmd(0x26); self._data_buf(b'\xff' * n)
        self._turn_on()
        self._cmd(0x24); self._data_buf(buf)
        self._cmd(0x26); self._data_buf(buf)
        self._turn_on()

    def display_partial(self, buf):
        # Fast, no-flash refresh. Diffs against the base written by display().
        self._cmd(0x3C); self._data(0x80)
        self._cmd(0x21); self._data(0x00); self._data(0x00)
        self._cmd(0x3C); self._data(0x80)
        self._cmd(0x44); self._data(0x00); self._data(0x31)
        self._cmd(0x45); self._data(0x00); self._data(0x00); self._data(0x2B); self._data(0x01)
        self._cmd(0x4E); self._data(0x00)
        self._cmd(0x4F); self._data(0x00); self._data(0x00)
        self._cmd(0x24); self._data_buf(buf)
        self._turn_on_partial()

    def sleep(self):
        self._cmd(0x10); self._data(0x01)          # deep sleep
