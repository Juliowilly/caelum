import unittest

import cairo

from caelum.core.sky import _cloud_palette
from caelum.gtk_ui import clouds as C

W, H = 960, 540
TOP, _, CIR = _cloud_palette(40.0)
CIR = tuple(round(c * 255) / 255 for c in CIR)   # on the 1/255 grid the strip is keyed on
BODY = (350.0, 150.0, 12.0)   # the sun, inside the altocumulus band


def layer(draw):
    """A layer as the window draws its clouds: half resolution, user space at full size."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 2, H // 2)
    cr = cairo.Context(surf)
    cr.scale(0.5, 0.5)
    draw(cr)
    surf.flush()
    return bytes(surf.get_data())


def diffs(a, b):
    return [abs(x - y) for x, y in zip(a, b)]


def snapped(drift):
    """The window snaps each layer's drift to the half-res pixels (see _draw_clouds)."""
    return round(drift * W / 2) * 2 / W


def cirrus(drift, strip=None, alpha=1.0, cover=60, col=CIR):
    return layer(lambda cr: C.draw_cirrus(cr, W, H, cover, col, drift, strip=strip, alpha=alpha))


def altocumulus(drift, strip=None, alpha=1.0, cover=50, col=TOP):
    return layer(lambda cr: C.draw_altocumulus(cr, W, H, cover, col, drift, body=BODY,
                                               strip=strip, alpha=alpha))


class CloudStripTest(unittest.TestCase):
    def test_pasted_strip_looks_like_the_direct_drawing(self):
        for draw in (cirrus, altocumulus):
            strip = C.CloudStrip()
            # around the strip, and across its seam (the strip's end on screen, then wrapping)
            for drift in (0.0, 0.37, 1.5, 3.8, 3.97, 3.999, 4.6):
                for alpha in (1.0, 0.55):
                    d = snapped(drift)
                    direct, pasted = draw(d, alpha=alpha), draw(d, strip, alpha)
                    self.assertLessEqual(max(diffs(direct, pasted)), 2, (draw, drift, alpha))
                    self.assertGreater(max(diffs(pasted, layer(lambda cr: None))), 15)   # clouds there
            self.assertEqual(strip.renders, 1, draw)        # one strip for all of that wind

    def test_strip_has_no_seam(self):
        # A cloud straddling the strip's end shows whole, from both of its pastes
        strip = C.CloudStrip()
        for k in range(40):
            d = snapped(3.9 + k * 0.004)
            self.assertLessEqual(max(diffs(cirrus(d), cirrus(d, strip))), 2, d)

    def test_strip_is_redrawn_only_when_it_changes(self):
        strip = C.CloudStrip()
        cirrus(0.0, strip)
        cirrus(0.5, strip, alpha=0.4)                       # wind and fading: pasted
        cirrus(0.5, strip, col=tuple(c - 0.4 / 255 for c in CIR))   # under 1/255: pasted
        self.assertEqual(strip.renders, 1)
        cirrus(0.5, strip, col=tuple(c - 3 / 255 for c in CIR))     # the light changed
        self.assertEqual(strip.renders, 2)
        cirrus(0.5, strip, cover=70, col=tuple(c - 3 / 255 for c in CIR))   # the cover changed
        self.assertEqual(strip.renders, 3)

    def test_no_cover_draws_nothing(self):
        strip = C.CloudStrip()
        empty = layer(lambda cr: None)
        self.assertEqual(cirrus(0.3, strip, cover=3), empty)
        self.assertEqual(altocumulus(0.3, strip, alpha=0.01), empty)
        self.assertEqual(len(strip), 0)

    def test_two_sizes_are_kept(self):
        strip = C.CloudStrip()
        cirrus(0.0, strip)
        screen = strip._sizes[(W, H, 0.5)][1]
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 320, 180)   # e.g. the wallpaper export
        C.draw_cirrus(cairo.Context(surf), 320, 180, 60, CIR, 0.0, strip=strip)
        cirrus(0.2, strip)
        self.assertIs(strip._sizes[(W, H, 0.5)][1], screen)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 400, 200)   # a third size evicts the oldest
        C.draw_cirrus(cairo.Context(surf), 400, 200, 60, CIR, 0.0, strip=strip)
        self.assertEqual(len(strip), 2)


class BodyGlowTest(unittest.TestCase):
    def test_sprite_looks_like_the_direct_gradient(self):
        glow = C.BodyGlow()
        for sun_el in (40.0, 3.0, -10.0):
            for pos in ((350, 150), (351, 149), (3, 535), (959, 0), (-40, 300), (480, 700)):
                direct = layer(lambda cr: C.draw_body_glow(cr, W, H, pos, sun_el))
                pasted = layer(lambda cr: glow.paint(cr, W, H, pos, sun_el))
                self.assertLessEqual(max(diffs(direct, pasted)), 1, (pos, sun_el))
        self.assertEqual(glow.renders, 3)                   # one per light, wherever it is

    def test_sprite_is_redrawn_only_when_the_light_changes(self):
        glow = C.BodyGlow()
        for k in range(30):                                 # the sun moves; still day light
            layer(lambda cr: glow.paint(cr, W, H, (300 + k, 150 - k / 3), 30.0 + k * 0.1))
        self.assertEqual(glow.renders, 1)
        layer(lambda cr: glow.paint(cr, W, H, (300, 150), 7.0))     # golden hour
        self.assertEqual(glow.renders, 2)


if __name__ == '__main__':
    unittest.main()
