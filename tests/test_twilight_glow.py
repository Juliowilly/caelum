import unittest

import cairo

from caelum.gtk_ui.clouds import (
    TWILIGHT_EL_STEP, TwilightGlowLayer, draw_twilight_glows, twilight_glows,
)

W, H = 480, 270
AZ, FACING = 95.0, 180.0   # sun in the east, the screen facing south: both glows on screen


def dusk():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    cr.set_source_rgb(0.10, 0.12, 0.25)
    cr.paint()
    return surf, cr


def diffs(a, b):
    a.flush(), b.flush()
    return [abs(x - y) for x, y in zip(bytes(a.get_data()), bytes(b.get_data()))]


class TwilightGlowLayerTest(unittest.TestCase):
    def test_cached_layer_looks_like_the_direct_drawing(self):
        for el in (-0.3, -2.0, -4.97, -8.0, -11.0):
            direct, cr = dusk()
            draw_twilight_glows(cr, twilight_glows(W, H, el, AZ, FACING))
            cached, cr = dusk()
            TwilightGlowLayer().paint(cr, W, H, el, AZ, FACING)
            d = diffs(direct, cached)
            self.assertLessEqual(max(d), 2, el)               # rounding only: invisible
            self.assertGreater(max(diffs(cached, dusk()[0])), 0, el)   # and the glow is there

    def test_layer_is_reused_while_the_sun_barely_moves(self):
        layer, (_, cr) = TwilightGlowLayer(), dusk()
        layer.paint(cr, W, H, -4.0, AZ, FACING)
        first = layer._layers[(W, H)][1]
        layer.paint(cr, W, H, -4.0 + TWILIGHT_EL_STEP / 4, AZ + 0.01, FACING)
        self.assertIs(layer._layers[(W, H)][1], first)
        layer.paint(cr, W, H, -4.0 + TWILIGHT_EL_STEP * 2, AZ, FACING)    # the sun rose a step
        self.assertIsNot(layer._layers[(W, H)][1], first)
        second = layer._layers[(W, H)][1]
        layer.paint(cr, W, H, -4.0 + TWILIGHT_EL_STEP * 2, AZ, FACING + 30)   # the user turned
        self.assertIsNot(layer._layers[(W, H)][1], second)

    def test_two_sizes_are_kept(self):
        layer, (_, cr) = TwilightGlowLayer(), dusk()
        layer.paint(cr, W, H, -4.0, AZ, FACING)
        screen = layer._layers[(W, H)][1]
        layer.paint(cr, 200, 100, -4.0, AZ, FACING)    # e.g. the wallpaper export
        layer.paint(cr, W, H, -4.0, AZ, FACING)
        self.assertIs(layer._layers[(W, H)][1], screen)
        layer.paint(cr, 300, 150, -4.0, AZ, FACING)    # a third size evicts the oldest
        self.assertEqual(len(layer._layers), 2)

    def test_nothing_is_drawn_or_kept_outside_twilight(self):
        for el in (5.0, 0.0, -12.0, -20.0):
            layer, (surf, cr) = TwilightGlowLayer(), dusk()
            layer.paint(cr, W, H, el, AZ, FACING)
            self.assertEqual(max(diffs(surf, dusk()[0])), 0, el)
            self.assertEqual(layer._layers, {}, el)


if __name__ == '__main__':
    unittest.main()
