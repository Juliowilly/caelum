import unittest

import cairo

from caelum.gtk_ui.clouds import MILKY_WAY_STEPS, MilkyWayLayer, draw_milky_way

W, H = 480, 270
_MAX = 0.07


def night():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    cr.set_source_rgb(0.02, 0.03, 0.08)
    cr.paint()
    return surf, cr


def diffs(a, b):
    a.flush(), b.flush()
    return [abs(x - y) for x, y in zip(bytes(a.get_data()), bytes(b.get_data()))]


def max_diff(a, b):
    return max(diffs(a, b))


def exact(alpha):
    """The band drawn in float precision, then rounded once: what the 8-bit drawings approximate."""
    surf = cairo.ImageSurface(cairo.Format.RGBA128F, W, H)
    cr = cairo.Context(surf)
    cr.set_source_rgb(0.02, 0.03, 0.08)
    cr.paint()
    draw_milky_way(cr, W, H, alpha)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(out)
    cr.set_source_surface(surf)
    cr.paint()
    return out


class MilkyWayLayerTest(unittest.TestCase):
    def test_cached_layer_is_as_faithful_as_drawing_it_directly(self):
        for level in (10, 40, MILKY_WAY_STEPS):
            alpha = level * _MAX / MILKY_WAY_STEPS          # exactly one strength level
            truth = exact(alpha)
            direct, cr = night()
            draw_milky_way(cr, W, H, alpha)
            cached, cr = night()
            MilkyWayLayer().paint(cr, W, H, alpha)
            # Both round to 8 bits (the direct drawing after each of its 180 puffs): the cached
            # layer must be no further from the exact image than the old direct drawing was.
            d_direct, d_cached = diffs(direct, truth), diffs(cached, truth)
            self.assertLessEqual(max(d_cached), max(d_direct) + 1, level)
            self.assertLessEqual(sum(d_cached), sum(d_direct) * 1.1, level)
            self.assertGreater(max_diff(cached, night()[0]), 0)   # and the band is really there

    def test_layer_is_reused_until_size_or_strength_changes(self):
        layer, (_, cr) = MilkyWayLayer(), night()
        layer.paint(cr, W, H, 0.050)
        first = layer._layers[(W, H)][1]
        layer.paint(cr, W, H, 0.050001)                     # same level: same surface
        self.assertIs(layer._layers[(W, H)][1], first)
        layer.paint(cr, W, H, 0.060)                        # new level: redrawn
        self.assertIsNot(layer._layers[(W, H)][1], first)

    def test_keeps_two_sizes(self):
        layer, (_, cr) = MilkyWayLayer(), night()
        for size in ((W, H), (W // 2, H // 2), (W, H), (W // 3, H // 3)):
            layer.paint(cr, *size, 0.05)
        self.assertEqual(len(layer._layers), 2)
        self.assertIn((W // 3, H // 3), layer._layers)

    def test_nothing_drawn_when_too_faint(self):
        layer, (surf, cr) = MilkyWayLayer(), night()
        layer.paint(cr, W, H, 0.0)
        self.assertEqual(layer._layers, {})
        self.assertEqual(max_diff(surf, night()[0]), 0)


if __name__ == '__main__':
    unittest.main()
