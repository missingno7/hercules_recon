"""Gameplay differential helpers; no game, original module process or capture is started."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import gameplay_differential as gd  # noqa: E402


class HelperTests(unittest.TestCase):
    def test_undecorate(self):
        self.assertEqual(gd.undecorate("_dispatch_local_258e0"), "dispatch_local_258e0")
        self.assertEqual(gd.undecorate("_f@8"), "f")
        self.assertEqual(gd.undecorate("@g@4"), "g")
        self.assertEqual(gd.undecorate("?h@@YAXXZ"), "h")

    def test_spread_keeps_ends_and_plus(self):
        self.assertEqual(gd.spread("0,1,2,3,4", 2), "0,4")
        self.assertEqual(gd.spread("0,1,2", 5), "0,1,2")
        self.assertEqual(gd.spread("0,1,+", 1), "0,1,+")

    def test_routes(self):
        self.assertNotIn("password4", gd.ROUTES)
        self.assertEqual(gd.route_engine("password8"), "eng3")
        command = gd.route_command(gd.ROOT / "x.exe", gd.ROOT, gd.ROOT, "password3", 10, "mixed")
        self.assertIn("--eng1-password-idle", command)
        self.assertTrue(command[-1].endswith("mixed.tape"))


class RelocationTests(unittest.TestCase):
    def test_text_immediates_bind_like_the_section_image(self):
        original = gd.Original.__new__(gd.Original)
        original.base = 0x10000000
        original.text = (0x1000, 0x2000)
        image = bytearray(0x3000)
        struct.pack_into("<I", image, 0x1010, 0x10002400)   # data reference
        struct.pack_into("<I", image, 0x1020, 0x10001800)   # function entry with a port provider
        struct.pack_into("<I", image, 0x1030, 0x10001900)   # code without a provider
        struct.pack_into("<I", image, 0x2400, 0x10001800)   # data cell: live bytes come from the capture
        original.image = image
        original.fixups = [0x1010, 0x1020, 0x1030, 0x2400]
        relocated, redirected = original.relocated(0x50000000, {0x1800: 0x60001234})
        self.assertEqual(struct.unpack_from("<I", relocated, 0x1010)[0], 0x50002400)
        self.assertEqual(struct.unpack_from("<I", relocated, 0x1020)[0], 0x60001234)
        self.assertEqual(struct.unpack_from("<I", relocated, 0x1030)[0], 0x50001900)
        self.assertEqual(struct.unpack_from("<I", relocated, 0x2400)[0], 0x10001800)
        self.assertEqual(redirected, 1)


if __name__ == "__main__":
    unittest.main()
