import unittest
from unittest import mock

import cairo

from caelum.core.sky import _cloud_palette, set_facing
from caelum.gtk_ui import clouds as C

W, H = 960, 540
TOP, DARK, _ = _cloud_palette(40.0)


def layer(cover, offset, sprites=None):
    """The cumulus layer as the window draws it: half resolution, user space at full size."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 2, H // 2)
    cr = cairo.Context(surf)
    cr.scale(0.5, 0.5)
    C.draw_cumulus(cr, W, H, cover, TOP, DARK, offset=offset, sprites=sprites)
    surf.flush()
    return bytes(surf.get_data())


def diffs(a, b):
    return [abs(x - y) for x, y in zip(a, b)]


class CumulusSpritesTest(unittest.TestCase):
    def setUp(self):
        set_facing(180.0)

    def test_pasted_clouds_look_like_drawn_ones(self):
        for cover in (30, 60):
            sprites = C.CumulusSprites()
            offset = (1.0, 2.0)
            cached = layer(cover, offset, sprites)          # just drawn: pasted pixel for pixel
            self.assertLessEqual(max(diffs(layer(cover, offset), cached)), 3, cover)
            self.assertGreater(max(diffs(cached, layer(0, offset))), 100)    # clouds are there
            for k in range(1, 21):                          # 20 s of wind: moved and stretched
                offset = (1.0 + k * 0.006, 2.0 + k * 0.002)
                cached = layer(cover, offset, sprites)
            d = diffs(layer(cover, offset), cached)
            # Resampled and stretched (up to CUMULUS_RESIZE) instead of redrawn: crisp edges move
            # by a fraction of a pixel, on well under 1 % of the image; nothing else changes
            self.assertLess(sum(d) / len(d), 0.5, cover)
            self.assertLess(sum(1 for x in d if x > 8) / len(d), 0.01, cover)

    def test_clouds_are_redrawn_only_when_they_change(self):
        sprites, calls = C.CumulusSprites(), []
        real = C._cumulus_body
        with mock.patch.object(C, '_cumulus_body', lambda *a, **k: calls.append(1) or real(*a, **k)):
            layer(40, (1.0, 2.0), sprites)
            first = len(calls)
            self.assertGreater(first, 10)
            layer(40, (1.0, 2.0), sprites)                   # nothing moved: all pasted
            self.assertEqual(len(calls), first)
            layer(40, (1.006, 2.002), sprites)               # a second of wind: a few redrawn
            self.assertLess(len(calls) - first, first * 0.2)
            calls.clear()
            top = tuple(c * 0.9 for c in TOP)                # the light changed: all redrawn
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 2, H // 2)
            cr = cairo.Context(surf)
            cr.scale(0.5, 0.5)
            C.draw_cumulus(cr, W, H, 40, top, DARK, offset=(1.006, 2.002), sprites=sprites)
            self.assertEqual(len(calls), first)

    def test_clouds_that_leave_are_forgotten(self):
        sprites = C.CumulusSprites()
        layer(60, (1.0, 2.0), sprites)
        many = len(sprites)
        layer(10, (1.0, 2.0), sprites)
        self.assertLess(len(sprites), many)

    def test_two_screen_sizes_are_kept(self):
        sprites = C.CumulusSprites()
        layer(40, (1.0, 2.0), sprites)
        screen = dict(sprites._sizes[W])
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 320, 180)   # e.g. the wallpaper export
        C.draw_cumulus(cairo.Context(surf), 320, 180, 40, TOP, DARK, offset=(1.0, 2.0),
                       sprites=sprites)
        self.assertEqual(set(sprites._sizes), {W, 320})
        self.assertEqual(sprites._sizes[W], screen)


if __name__ == '__main__':
    unittest.main()
