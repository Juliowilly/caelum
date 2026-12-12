import unittest

import cairo

from caelum.gtk_ui.sun import SUN_SUBPIXEL, SunBloom, draw_sun_bloom, sun_t

W, H = 640, 360
SCALE = 0.7


def sky():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    grad = cairo.LinearGradient(0, 0, 0, H)
    grad.add_color_stop_rgba(0, 0.25, 0.45, 0.85, 0.8)
    grad.add_color_stop_rgba(1, 0.60, 0.70, 0.90, 0.4)
    cr.set_source(grad)
    cr.paint()
    return surf, cr


def diffs(a, b):
    a.flush(), b.flush()
    return [abs(x - y) for x, y in zip(bytes(a.get_data()), bytes(b.get_data()))]


class SunBloomTest(unittest.TestCase):
    def test_cached_sun_looks_like_the_drawn_one(self):
        bloom = SunBloom()
        for k, grouped in ((0, False), (1, False), (2, True), (5, True)):   # group: sun behind a veil
            x, y, el = 300.3 + k * 0.37, 150.71 + k * 0.11, 12.0 - k * 1.5
            direct, cached = sky(), sky()
            for (_, cr), draw in ((direct, lambda cr: draw_sun_bloom(cr, x, y, sun_t(el), 16 * SCALE)),
                                  (cached, lambda cr: bloom.paint(cr, x, y, el, SCALE))):
                if grouped:
                    cr.push_group()
                draw(cr)
                if grouped:
                    cr.pop_group_to_source()
                    cr.paint_with_alpha(0.6)
            self.assertLessEqual(max(diffs(direct[0], cached[0])), 2, k)
            self.assertGreater(max(diffs(cached[0], sky()[0])), 100)        # the sun is there

    def test_bloom_is_reused_while_the_sun_barely_moves(self):
        bloom, (_, cr) = SunBloom(), sky()
        bloom.paint(cr, 300.0, 150.0, 30.0, SCALE)
        for k in range(10):                                  # whole pixels: same image
            bloom.paint(cr, 300.0 + k, 150.0 - k, 30.0, SCALE)
        self.assertEqual(bloom.renders, 1)
        bloom.paint(cr, 300.0 + SUN_SUBPIXEL, 150.0, 30.0, SCALE)        # a sub-pixel step
        self.assertEqual(bloom.renders, 2)
        bloom.paint(cr, 300.0 + SUN_SUBPIXEL, 150.0, 10.0, SCALE)        # lower, warmer sun
        self.assertEqual(bloom.renders, 3)
        bloom.paint(cr, 300.0 + SUN_SUBPIXEL, 150.0, 10.0, 1.0)          # another size
        self.assertEqual(bloom.renders, 4)


if __name__ == '__main__':
    unittest.main()
