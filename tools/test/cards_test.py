#!/usr/bin/env python3
"""Unit tests for the pure parts of tools/cards/build_cards.py (no Inkscape,
no cwebp) — run: python3 tools/test/cards_test.py"""

import os
import re
import sys
import unittest
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir, "cards"))

import build_cards as cards  # noqa: E402


class CourtSvgTest(unittest.TestCase):
    def each(self):
        for rank in cards.RANKS:
            for colour in cards.COLOURS:
                yield rank, colour, cards.court_svg(rank, colour)

    def test_there_are_six_outputs(self):
        self.assertEqual(
            sorted(cards.outputs()),
            ["jack_black", "jack_red", "king_black", "king_red",
             "queen_black", "queen_red"])

    def test_every_svg_is_well_formed_with_card_proportions(self):
        for rank, colour, svg in self.each():
            with self.subTest(rank=rank, colour=colour):
                root = ElementTree.fromstring(svg)
                self.assertEqual(root.get("viewBox"), "0 0 100 140")

    def test_lower_half_is_the_upper_half_turned_180_degrees(self):
        for rank, colour, svg in self.each():
            with self.subTest(rank=rank, colour=colour):
                root = ElementTree.fromstring(svg)
                halves = [e for e in root.iter() if e.get("id") == "half"]
                uses = [e for e in root.iter() if e.tag.endswith("}use")]
                self.assertEqual(len(halves), 1)
                self.assertEqual(len(uses), 1)
                self.assertEqual(
                    uses[0].get("{http://www.w3.org/1999/xlink}href"), "#half")
                self.assertEqual(
                    uses[0].get("transform"), "rotate(180 50 70)")

    def test_belt_is_symmetric_about_the_centre_line(self):
        self.assertEqual(
            sorted(100 - x for x in cards.BAND_LOZENGES),
            sorted(cards.BAND_LOZENGES))

    def test_ids_are_unique(self):
        for rank, colour, svg in self.each():
            ids = re.findall(r'\bid="([^"]+)"', svg)
            self.assertEqual(len(ids), len(set(ids)), (rank, colour))

    def test_the_two_colours_differ(self):
        for rank in cards.RANKS:
            self.assertNotEqual(
                cards.court_svg(rank, "black"), cards.court_svg(rank, "red"))

    def test_gap_colour_matches_the_app_card_face(self):
        path = os.path.join(
            HERE, os.pardir, os.pardir, "lib", "ui", "theme",
            "game_palette.dart")
        with open(path, encoding="utf-8") as f:
            face = re.search(r"cardFace = Color\(0xFF([0-9A-F]{6})\)", f.read())
        self.assertEqual(cards.CREAM, "#" + face.group(1))

    def test_committed_drawings_match_the_script(self):
        # Catches a forgotten re-run: the script writes SVG and WebP together.
        for name in cards.outputs():
            path = os.path.join(cards.HERE, f"{name}.svg")
            with open(path, encoding="utf-8") as f:
                self.assertEqual(
                    f.read(), cards.court_svg(*name.split("_")),
                    f"{name}.svg is stale: re-run tools/cards/build_cards.py")


if __name__ == "__main__":
    unittest.main()
