import math
import random
import types
import unittest
from unittest import mock

from caelum.gtk_ui.pacing import IDLE_PERIOD, TICK_MS, frame_due, spawn_chance


def run_ticks(seconds, animating, start=1000.37, jitter=0.02, seed=1):
    """Simulate the GLib timer (TICK_MS, with some lateness) and return the repaint times."""
    rng, t, last, frames = random.Random(seed), start, None, []
    while t < start + seconds:
        if frame_due(t, last, animating):
            frames.append(t)
            last = t
        t += TICK_MS / 1000 + rng.uniform(0, jitter)
    return frames


class FramePacingTest(unittest.TestCase):
    def test_idle_sky_repaints_once_a_second(self):
        frames = run_ticks(120, animating=False)
        self.assertAlmostEqual(len(frames) / 120, 1.0, delta=0.05)   # was 10 frames a second

    def test_idle_clock_never_skips_a_second(self):
        frames = run_ticks(300, animating=False)[1:]   # the very first frame comes at start-up
        shown = {math.floor(t) for t in frames}
        every = set(range(math.floor(frames[0]), math.floor(frames[-1]) + 1))
        self.assertEqual(shown, every)
        # each second is painted within a tick (plus timer lateness) of its start
        for t in frames:
            self.assertLess(t - math.floor(t), TICK_MS / 1000 + 0.03)

    def test_idle_frames_are_never_much_more_than_a_second_apart(self):
        frames = run_ticks(300, animating=False)
        gaps = [b - a for a, b in zip(frames, frames[1:])]
        self.assertLess(max(gaps), IDLE_PERIOD + TICK_MS / 1000 + 0.03)

    def test_animation_repaints_every_tick(self):
        frames = run_ticks(30, animating=True, jitter=0)
        self.assertAlmostEqual(len(frames) / 30, 1000 / TICK_MS, delta=0.5)

    def test_first_tick_always_paints(self):
        self.assertTrue(frame_due(5.5, None, False))


class SpawnRateTest(unittest.TestCase):
    def test_rate_is_the_same_at_any_frame_rate(self):
        for fps in (10, 1):
            expected = sum(spawn_chance(0.06, 1 / fps) for _ in range(600 * fps))
            self.assertAlmostEqual(expected, 0.06 * 600, delta=0.5, msg=fps)

    def test_matches_the_old_per_frame_chance_at_10_fps(self):
        self.assertAlmostEqual(spawn_chance(0.06, 0.1), 0.006, places=4)

    def test_long_pauses_do_not_burst(self):
        self.assertEqual(spawn_chance(0.06, 3600), spawn_chance(0.06, 2.0))
        self.assertEqual(spawn_chance(0.06, -1), 0.0)


class ShootingStarRateTest(unittest.TestCase):
    """The window's spawn code keeps about one shooting star every 17 s at 1 or 10 frames/s."""

    def count(self, fps, seconds=20000):
        from caelum.gtk_ui.window import SkyTracker
        fake = types.SimpleNamespace(_meteors=[], _meteor_t=None)
        clock = [0.0]
        random.seed(7)
        with mock.patch('caelum.gtk_ui.window.time.time', lambda: clock[0]):
            for _ in range(seconds * fps):
                SkyTracker._maybe_spawn_meteor(fake, 1920, 1080)
                clock[0] += 1 / fps
        return len(fake._meteors)

    def test_same_rate_at_1_and_10_frames_a_second(self):
        expected = 0.06 * 20000                        # 1200
        for fps in (10, 1):
            self.assertAlmostEqual(self.count(fps), expected, delta=expected * 0.1, msg=fps)


if __name__ == '__main__':
    unittest.main()
