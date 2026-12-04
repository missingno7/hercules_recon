"""Focused tests for cdecl variadic fixture recording."""
import unittest

from fixture_scaffolding import (capture_cdecl_variadic, expand,
                                 printf_argument_plan)


def store(memory, address, payload):
    for offset, value in enumerate(payload):
        memory[address + offset] = value


def memory_reader(memory):
    def read(address, size):
        try:
            return bytes(memory[address + offset] for offset in range(size))
        except KeyError as error:
            raise ValueError(f"unmapped byte at {error.args[0]:#x}") from error
    return read


def c_string_reader(read):
    def read_string(address, precision=None):
        payload = bytearray()
        limit = precision if precision is not None else 4096
        for offset in range(limit):
            byte = read(address + offset, 1)
            payload += byte
            if byte == b"\0":
                break
        else:
            if precision is None:
                raise ValueError("unterminated test string")
        return bytes(payload)
    return read_string


class CdeclVariadicFixtureTests(unittest.TestCase):
    def test_existing_hook_schema_expands_without_new_transcript_fields(self):
        expanded = expand({"schema": 1, "regions": [], "recording_hooks": {
            "legacy": {"rva": "0x1234", "symbols": ["_legacy"],
                       "args": ["u32"], "pop": 0, "domain": "test",
                       "responses": [{"eax": 9}], "observe": []}}})
        self.assertEqual(expanded["stubs"]["legacy"], {
            "rva": "0x1234", "symbols": ["_legacy"], "args": ["u32"],
            "pop": 0, "responses": [{"eax": 9}], "observe": [],
            "observe_sha256": True})

    def test_format_plan_counts_promoted_widths_and_escaped_percent(self):
        self.assertEqual(printf_argument_plan(b"%d %s %08x %% %lld\0"), [
            {"specifier": "d", "width": 4, "signed": True},
            {"specifier": "s", "width": 4, "signed": False},
            {"specifier": "x", "width": 4, "signed": False},
            {"specifier": "d", "width": 8, "signed": True},
        ])

    def test_order_and_pointed_to_string_bytes_are_in_the_transcript(self):
        memory = {}
        fmt, stack, string = 0x1000, 0x2000, 0x3000
        store(memory, fmt, b"%d%s%x\0")
        store(memory, stack, (17).to_bytes(4, "little"))
        store(memory, stack + 4, string.to_bytes(4, "little"))
        store(memory, stack + 8, (0x89abcdef).to_bytes(4, "little"))
        store(memory, string, b"Audio.bin\0")
        read = memory_reader(memory)

        expected = capture_cdecl_variadic(b"%d%s%x\0", stack, read,
                                          c_string_reader(read))
        self.assertEqual(expected["format_bytes"], b"%d%s%x\0".hex())
        self.assertEqual(expected["variadic_argument_count"], 3)
        self.assertEqual(expected["variadic_arguments"], [
            {"specifier": "d", "width": 4, "value": 17, "raw": "11000000"},
            {"specifier": "s", "width": 4, "bytes": b"Audio.bin\0".hex()},
            {"specifier": "x", "width": 4, "value": 0x89abcdef, "raw": "efcdab89"},
        ])

        # Negative control: swapped numeric arguments must change the transcript.
        swapped = bytearray((0x89abcdef).to_bytes(4, "little"))
        swapped.extend(string.to_bytes(4, "little"))
        swapped.extend((17).to_bytes(4, "little"))
        store(memory, stack, swapped)
        wrong_order = capture_cdecl_variadic(b"%d%s%x\0", stack, read,
                                             c_string_reader(read))
        self.assertNotEqual(expected, wrong_order)

        # Negative control: a changed %s payload must change the transcript.
        store(memory, stack, (17).to_bytes(4, "little")
              + string.to_bytes(4, "little")
              + (0x89abcdef).to_bytes(4, "little"))
        store(memory, string, b"Audio.bad\0")
        wrong_string = capture_cdecl_variadic(b"%d%s%x\0", stack, read,
                                              c_string_reader(read))
        self.assertNotEqual(expected, wrong_string)

    def test_unknown_and_dynamic_specifiers_fail_explicitly(self):
        with self.assertRaisesRegex(ValueError, "unsupported printf conversion %q"):
            printf_argument_plan(b"%q\0")
        with self.assertRaisesRegex(ValueError, "dynamic printf width"):
            printf_argument_plan(b"%*d\0")
        with self.assertRaisesRegex(ValueError, "NUL terminated"):
            printf_argument_plan(b"%d")

    def test_variadic_schema_requires_cdecl_fixed_signature(self):
        base = {"rva": "0x1234", "symbols": ["_debug"], "args": ["u32"],
                "pop": 0, "kind": "cdecl_variadic", "format_arg": 0,
                "domain": "test"}
        expanded = expand({"schema": 1, "regions": [], "recording_hooks": {"debug": base}})
        self.assertEqual(expanded["stubs"]["debug"]["kind"], "cdecl_variadic")
        for change in ({"format_arg": 1}, {"args": ["ecx"]}, {"pop": 4}):
            invalid = dict(base, **change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                expand({"schema": 1, "regions": [],
                        "recording_hooks": {"debug": invalid}})


if __name__ == "__main__":
    unittest.main()
