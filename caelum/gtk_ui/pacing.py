"""
Frame pacing: how often the sky is repainted.

Most of the time nothing on screen changes faster than once a second: the sun, moon and stars
are recomputed once a second, the clouds drift at most once a second (their cached layer), and
the clock shows seconds. Repainting 10 times a second then only costs CPU (~30 % of a core on a
2016 laptop at 1920×1080: ~11 ms of painting plus ~18 ms of compositing a frame). So the sky is
repainted once per clock second when idle, just after the second changes so no second is
skipped, and 10 times a second only while something really animates (rain or snow, lightning,
a shooting star, the explore mode).
"""

import math

TICK_MS = 100            # the timer period: the fastest frame rate (10 frames/s)
IDLE_PERIOD = 1.0        # seconds between frames when nothing animates


def frame_due(now, last_frame, animating):
    """
    Should the tick at wall-clock time `now` repaint, given the last frame's time?
    Animating: every tick. Idle: once per wall-clock second (on the first tick after the second
    changes, so the clock never skips a second), and at least every IDLE_PERIOD.
    """
    if animating or last_frame is None:
        return True
    if math.floor(now) != math.floor(last_frame):
        return True
    return now - last_frame >= IDLE_PERIOD


def spawn_chance(rate_per_s, dt):
    """
    Chance to start a random event (at most one) in a frame that covers dt seconds, so events
    keep the same mean rate whatever the frame rate. dt is capped (no burst after a pause), which
    keeps the chance small, so rate × dt is the exact expected count.
    """
    dt = min(max(dt, 0.0), 2.0)
    return min(1.0, rate_per_s * dt)
