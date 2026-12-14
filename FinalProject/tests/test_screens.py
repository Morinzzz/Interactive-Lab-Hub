"""Tests for the screens."""

import unittest

from mimo.screens import HCT_SIZE, PITFT_SIZE, edid_is_hct, screen_kind, status_image, status_lines


def edid_named(name: str) -> bytes:
    blob = bytearray(128)
    block = bytearray(18)
    block[3] = 0xFC
    raw = name.encode("ascii")[:13]
    block[5:5 + len(raw)] = raw
    blob[54:72] = block
    return bytes(blob)


class WhichScreen(unittest.TestCase):
    def test_hct_name_in_the_edid(self):
        self.assertTrue(edid_is_hct(edid_named("HCTG070V.P01")))
        connectors = [("connected", edid_named("HCTG070V.P01"), ["1920x1080"])]
        self.assertEqual(screen_kind(connectors), "hct")

    def test_800x480_hdmi_is_the_hct_panel(self):
        connectors = [("connected", b"", ["800x480"])]
        self.assertEqual(screen_kind(connectors), "hct")

    def test_a_disconnected_panel_is_ignored(self):
        connectors = [("disconnected", edid_named("HCTG070V.P01"), ["800x480"])]
        self.assertEqual(screen_kind(connectors), "pitft")

    def test_another_hdmi_monitor_stays_on_the_pitft_face(self):
        connectors = [("connected", edid_named("DEL1234"), ["1920x1080", "800x480"])]
        self.assertEqual(screen_kind(connectors), "pitft")

    def test_no_hdmi_is_the_pi_screen(self):
        self.assertEqual(screen_kind([]), "pitft")


class TwoFaces(unittest.TestCase):
    def test_each_scheme_has_its_own_size(self):
        from mimo.expression import EYES, draw_face

        for emotion in EYES:
            small = draw_face(emotion, blink=False, scheme="pitft")
            big = draw_face(emotion, blink=False, scheme="hct")
            self.assertEqual(small.size, PITFT_SIZE)
            self.assertEqual(big.size, HCT_SIZE)

    def test_the_hct_face_is_not_a_stretched_pitft(self):
        from mimo.expression import draw_face

        small = draw_face("happy", blink=False, scheme="pitft").resize(HCT_SIZE)
        big = draw_face("happy", blink=False, scheme="hct")
        self.assertNotEqual(big.getpixel((250, 90)), small.getpixel((250, 90)))

    def test_display_kind_picks_the_scheme(self):
        from mimo.expression import Face

        class Panel:
            def __init__(self, kind):
                self.mimo_kind = kind
                self.mimo_rotation = 0
                self.seen = None

            def image(self, image, rotation):
                self.seen = (image.size, rotation)

        pitft = Panel("pitft")
        Face(pitft).show("happy")
        self.assertEqual(pitft.seen[0], PITFT_SIZE)

        hct = Panel("hct")
        Face(hct).show("happy")
        self.assertEqual(hct.seen, (HCT_SIZE, 0))

    def test_the_status_lines_fit_the_small_screen(self):
        lines = status_lines("morinz", ["100.110.184.186"], "friendly", 2, 90)
        self.assertEqual(lines[0], "morinz")
        self.assertIn("100.110.184.186", lines)
        self.assertIn("head 90", lines[-1])
        image = status_image(lines)
        self.assertEqual(image.size, PITFT_SIZE)
