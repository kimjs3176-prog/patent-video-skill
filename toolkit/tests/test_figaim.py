"""The magnifier goes to the part, not to the number written beside it (figaim.py)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import figaim
import figtrace


def sheet():
    """A block diagram: a box in a frame, its number outside the frame at the left, and a number with a leader to a round part."""
    g = np.full((600, 800), 255, np.uint8)

    def box(x0, y0, x1, y1):
        g[y0:y0 + 2, x0:x1 + 1] = g[y1 - 1:y1 + 1, x0:x1 + 1] = g[y0:y1 + 1, x0:x0 + 2] = g[y0:y1 + 1, x1 - 1:x1 + 1] = 0

    def number(x, y):
        for k in range(3):
            box(x + 13 * k, y, x + 13 * k + 8, y + 17)
    box(120, 60, 360, 300)      # the frame
    box(160, 100, 320, 140)     # the part
    number(40, 112)
    g[119:121, 84:161] = 0      # its leader, across the frame
    number(600, 400)
    yy, xx = np.mgrid[:600, :800]
    r = np.hypot(yy - 480, xx - 500)
    g[abs(r - 40) < 1.3] = 0    # a round part
    for k in range(70):         # its leader
        g[425 + k // 2:427 + k // 2, 604 - k] = 0
    return g


class AimTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".png")
        os.close(fd)
        self.addCleanup(os.remove, self.path)
        figaim._mask.cache_clear()
        p = mock.patch.object(figtrace, "load_gray", lambda path: sheet())
        p.start()
        self.addCleanup(p.stop)

    def aim(self, x, y):
        ax, ay, box, moved = figaim.aim(self.path, x / 800, y / 600)
        return ax * 800, ay * 600, box, moved

    def test_number_to_its_box_across_a_frame(self):
        x, y, box, moved = self.aim(60, 120)
        self.assertTrue(moved)
        self.assertAlmostEqual(x, 240, delta=3)
        self.assertAlmostEqual(y, 120, delta=3)
        self.assertAlmostEqual(box[0] * 800, 160, delta=3)

    def test_number_to_a_part_without_a_box(self):
        x, y, box, moved = self.aim(618, 408)
        self.assertTrue(moved)
        self.assertIsNone(box)
        self.assertLess(((x - 500) ** 2 + (y - 480) ** 2) ** .5, 46)

    def test_a_point_on_the_part_stays(self):
        self.assertEqual(self.aim(500, 480)[2:], (None, False))
        self.assertAlmostEqual(self.aim(500, 480)[0], 500)
        x, _, box, moved = self.aim(310, 106)  # inside the box: its middle, not a correction
        self.assertAlmostEqual(x, 240, delta=3)
        self.assertTrue(box)
        self.assertFalse(moved)

    def test_letters_in_the_box_are_not_a_number(self):
        self.assertFalse(self.aim(240, 120)[3])


if __name__ == "__main__":
    unittest.main()
