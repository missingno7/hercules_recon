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

class FakeUnicorn:
    def __init__(self, mem, regs):
        self.mem, self.regs = mem, regs

    def reg_read(self, r):
        return self.regs[r]

    def reg_write(self, r, v):
        self.regs[r] = v

    def mem_read(self, a, n):
        return bytes(self.mem.get(a + i, 0xAA) for i in range(n))

    def mem_write(self, a, data):
        for i, b in enumerate(data):
            self.mem[a + i] = b


class OutParameterTests(unittest.TestCase):
    """A callee's out-parameter is replayed by its evidenced write extent, not by changed bytes."""

    def replay(self, symbol, port_before, port_after):
        # original frame: return address at ESP, argument at ESP+4 pointing at stale bytes 0xAA
        ESP, OLD_ARG, PORT_ESP, PORT_ARG, ENTRY = 0x1000, 0x1100, 0x2000, 0x2100, 0x3000
        stack_va, size = 0x2000, 0x200
        pre = bytearray(size)
        pre[PORT_ARG - stack_va:PORT_ARG - stack_va + 4] = port_before
        changed = [dict(va=PORT_ARG + i, after=f"{port_after[i]:02x}") for i in range(4) if port_before[i] != port_after[i]]
        port_stack = struct.pack("<II", 0x1234, PORT_ARG)
        event = dict(symbol=symbol, registers=dict(esp=PORT_ESP, ecx=0), stack=port_stack.hex(),
                     signature=dict(known=1, argc=1, arg_bytes=4, callconv=0, ret_tag=-1, ret_base=0, ret_len=0,
                                    float_args=0, args=[[4, 0]]),
                     writes=changed, after=dict(eax=0, edx=0, ecx=0, esp=PORT_ESP + 4))
        rp = gd.Replay.__new__(gd.Replay)
        region = dict(name="stack", va=stack_va, size=size, offset=0)
        rp.s = type("S", (), {"region": lambda self_, va: region, "pre": bytes(pre)})()
        rp.stack, rp.stack_low, rp.entry_esp, rp.X = region, 0x500, ENTRY, 0
        rp.cursor, rp.events, rp.next_sig, rp.significant = 0, [event], 0, [0]
        rp.port_data, rp.hdata, rp.warnings, rp.reads = [], dict(), [], gd.hashlib.sha256()
        rp.stack_written, rp.orig_dirty, rp.unproven_out_write = set(), set(), False
        rp.compare_state = lambda *a: None
        rp.port_state_init()
        rp.stack_written = set()
        mem = {OLD_ARG + i: 0xAA for i in range(4)}
        mem[ESP], mem[ESP + 4] = 0x77, 0
        mem.update({ESP + 4 + i: b for i, b in enumerate(struct.pack("<I", OLD_ARG))})
        mem.update({ESP + i: b for i, b in enumerate(struct.pack("<I", 0x4000))})
        regs = {k: 0 for k in gd.dfl.REGISTERS.values()}
        regs[gd.dfl.REGISTERS["esp"]] = ESP
        rp.uc = FakeUnicorn(mem, regs)
        rp.stub(0, event, 0)
        return bytes(mem[OLD_ARG + i] for i in range(4)), rp

    def test_unchanged_zero_byte_of_evidenced_dword_is_replayed(self):
        # the port's dword was 0x00000028 -> 0x00000028 + change in low bytes only; byte 3 stays 0
        out, rp = self.replay("title_0c800", bytes([1, 0, 0, 0]), bytes([0x28, 0, 0, 0]))
        self.assertEqual(out, bytes([0x28, 0, 0, 0]))
        self.assertFalse(rp.unproven_out_write)

    def test_unevidenced_callee_keeps_changed_bytes_and_is_flagged(self):
        out, rp = self.replay("some_other_callee", bytes([1, 0, 0, 0]), bytes([0x28, 0, 0, 0]))
        self.assertEqual(out, bytes([0x28, 0xAA, 0xAA, 0xAA]))
        self.assertTrue(rp.unproven_out_write)


if __name__ == "__main__":
    unittest.main()
