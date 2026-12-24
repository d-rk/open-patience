#!/usr/bin/env python3
"""Unit tests for the pure parts of tools/art/build_art.py (no Blender) --
run: python3 tools/test/art_test.py"""

import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir, "art"))

# Blender's own module only exists inside Blender; nothing tested here uses it.
sys.modules.setdefault("bpy", types.ModuleType("bpy"))

import build_art as art  # noqa: E402


class CourtPictureTest(unittest.TestCase):
    def test_court_cards_use_the_picture_of_their_colour(self):
        for rank, name in (("J", "jack"), ("Q", "queen"), ("K", "king")):
            for suit, colour in (("♥", "red"), ("♦", "red"),
                                 ("♠", "black"), ("♣", "black")):
                with self.subTest(rank=rank, suit=suit):
                    self.assertEqual(
                        os.path.basename(art.court_picture(rank, suit)),
                        f"{name}_{colour}.webp")

    def test_the_pictures_are_the_ones_the_app_bundles(self):
        for rank in "JQK":
            for suit in "♥♠":
                self.assertTrue(os.path.isfile(art.court_picture(rank, suit)))

    def test_other_ranks_have_no_picture(self):
        for rank in ("A", "9", "10"):
            self.assertIsNone(art.court_picture(rank, "♥"))


if __name__ == "__main__":
    unittest.main()
