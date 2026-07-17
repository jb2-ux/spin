# efont.py
# Tiny renderer for font_to_py-generated fonts. Portable (pixel loop),
# works on any framebuf-like object exposing .pixel(x, y, c).

def draw(fb, font, s, x, y, ink):
    """Draw string s at (x, y) top-left in colour ink. Returns end x."""
    for ch in s:
        glyph, h, w = font.get_ch(ch)
        bpr = (w + 7) // 8
        for r in range(h):
            base = r * bpr
            for c in range(w):
                if glyph[base + (c >> 3)] & (0x80 >> (c & 7)):
                    fb.pixel(x + c, y + r, ink)
        x += w + 1
    return x


def width(font, s):
    """Pixel width of string s in font."""
    tot = 0
    for ch in s:
        _, _, w = font.get_ch(ch)
        tot += w + 1
    return tot - 1 if tot else 0
