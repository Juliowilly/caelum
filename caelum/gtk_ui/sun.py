"""
The sun as the naked eye sees it: no visible disc, a blinding bloom of light, drawn as three
nested radial gradients blended with SCREEN.

Filling those gradients on every frame took ~8–38 ms. SCREEN is associative on premultiplied
colours (c = a + b - a·b), so the three layers are merged once into one image and that image is
laid down with SCREEN: the same result, up to 8-bit rounding. The image is pasted on whole device
pixels (the fast path) and redrawn with the sun's sub-pixel offset when that offset moves by
SUN_SUBPIXEL, or when the sun's colour (its elevation) or size changes.
"""

import math

import cairo

from ..core.sky import _clamp

SUN_SUBPIXEL = 0.25     # device px: how far the bloom may sit from its exact position
SUN_T_STEPS = 400       # colour levels over the 0–20° elevation range (< 1/255 a step)


def draw_sun_bloom(cr, x, y, t, r):
    """The three bloom layers around (x, y), with SCREEN. t: 0 at the horizon, 1 above 20°."""
    cr.save()
    cr.set_operator(cairo.Operator.SCREEN)

    # Layer 1 — wide atmospheric diffusion (brightens a large sky area)
    wr = r * 16
    w = cairo.RadialGradient(x, y, 0, x, y, wr)
    w.add_color_stop_rgba(0.00, 1.0, 0.80 + 0.18*t, 0.30 + 0.55*t, 0.50)
    w.add_color_stop_rgba(0.18, 1.0, 0.65 + 0.15*t, 0.18 + 0.25*t, 0.18)
    w.add_color_stop_rgba(0.45, 1.0, 0.50,           0.10,           0.05)
    w.add_color_stop_rgba(1.00, 0.0, 0.0,            0.0,            0.00)
    cr.arc(x, y, wr, 0, 2 * math.pi)
    cr.set_source(w)
    cr.fill()

    # Layer 2 — bright bloom (main visible glare)
    br = r * 5
    b = cairo.RadialGradient(x, y, 0, x, y, br)
    b.add_color_stop_rgba(0.00, 1.0, 1.0,            0.88 + 0.12*t, 0.92)
    b.add_color_stop_rgba(0.25, 1.0, 0.90 + 0.10*t, 0.55 + 0.35*t, 0.75)
    b.add_color_stop_rgba(0.65, 1.0, 0.70,           0.28,           0.28)
    b.add_color_stop_rgba(1.00, 0.0, 0.0,            0.0,            0.00)
    cr.arc(x, y, br, 0, 2 * math.pi)
    cr.set_source(b)
    cr.fill()

    # Layer 3 — overexposed white-hot core (pure white, fully blown out)
    cr_r = r * 1.2
    c = cairo.RadialGradient(x, y, 0, x, y, cr_r)
    c.add_color_stop_rgba(0.00, 1.0, 1.0, 1.0, 1.00)
    c.add_color_stop_rgba(0.50, 1.0, 1.0, 0.95, 0.90)
    c.add_color_stop_rgba(1.00, 1.0, 0.90, 0.60, 0.00)
    cr.arc(x, y, cr_r, 0, 2 * math.pi)
    cr.set_source(c)
    cr.fill()

    cr.restore()


def sun_t(el):
    """The bloom's colour parameter for a sun elevation, 0 at the horizon, 1 from 20° up."""
    return _clamp(el / 20.0, 0.0, 1.0)


class SunBloom:
    """The merged bloom image, reused while the sun stays within a step of colour and position."""

    def __init__(self):
        self._key = None
        self._surf = None
        self.renders = 0

    def paint(self, cr, x, y, el, scale):
        r = 16 * scale
        t = round(sun_t(el) * SUN_T_STEPS) / SUN_T_STEPS
        res = math.hypot(*cr.user_to_device_distance(1.0, 0.0))     # device px per user unit
        dx, dy = cr.user_to_device(x, y)
        fx = round((dx - math.floor(dx)) / SUN_SUBPIXEL) * SUN_SUBPIXEL
        fy = round((dy - math.floor(dy)) / SUN_SUBPIXEL) * SUN_SUBPIXEL
        half = math.ceil(r * 16 * res) + 1                           # widest layer, device px
        key = (round(r * res, 3), t, fx, fy)
        if key != self._key:
            self._surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 2 * half + 1, 2 * half + 1)
            ctx = cairo.Context(self._surf)
            ctx.translate(half + fx, half + fy)
            ctx.scale(res, res)
            draw_sun_bloom(ctx, 0, 0, t, r)
            self._key = key
            self.renders += 1
        # Lay it down on whole device pixels, with SCREEN (an offset rounded up to 1.0 is already
        # drawn one pixel further inside the image)
        ox, oy = math.floor(dx) - half, math.floor(dy) - half
        cr.save()
        cr.identity_matrix()
        cr.set_operator(cairo.Operator.SCREEN)
        cr.set_source_surface(self._surf, ox, oy)
        cr.rectangle(ox, oy, self._surf.get_width(), self._surf.get_height())
        cr.fill()
        cr.restore()
