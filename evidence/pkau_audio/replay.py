"""Run exact fixture schemas through the bounded original/COFF interpreter."""
import json
import hashlib
import importlib.util
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "recovery.json").is_file())
LANE = Path(__file__).resolve().parent
ORIGINAL_ROOT = Path("D:/Prog/hercules_recon")
sys.path.insert(0, str(ROOT / "scripts"))

def load_private_differential():
    original = (LANE / "base_differential.py").read_text(encoding="utf-8")
    needle = "        observed_arguments = list(arguments)\n        scratch_ranges = []"
    replacement = """        observed_arguments = list(arguments)
        scratch_ranges = []"""
    if needle not in original:
        raise RuntimeError("Private transcript instrumentation anchor changed")
    # The next replacement occurs after stack-scratch classification.
    needle2 = "        trace.append(record)\n        return esp, arguments, record"
    replacement2 = """        for key, extent in policy.get("cstring_args", {}).items():
            index, extent = int(key), integer(extent)
            require(0 <= index < len(arguments) and policy["args"][index] == "u32"
                    and 0 < extent <= 4096, "Invalid C-string argument declaration")
            pointer = arguments[index]
            if pointer == 0:
                observed_arguments[index] = {"cstring": None}
                continue
            data = bytearray()
            terminated = False
            for offset in range(extent):
                value = read(pointer + offset, 1)
                if value == b"\\0":
                    terminated = True
                    break
                data.extend(value)
            observed_arguments[index] = {"cstring_hex": data.hex(), "nul_terminated": terminated}
        trace.append(record)
        return esp, arguments, record"""
    if needle2 not in original:
        raise RuntimeError("Private C-string instrumentation anchor changed")
    source = original.replace(needle2, replacement2, 1)
    scratch_anchor = '''        if inputs:
            record["scratch_inputs"] = {str(index): read(arguments[int(index)],
                integer(policy["stack_scratch"][str(index)])).hex() for index in inputs}
'''
    scratch_replacement = '''        if inputs:
            record["scratch_inputs"] = {str(index): read(arguments[int(index)],
                integer(policy["stack_scratch"][str(index)])).hex() for index in inputs}
        nested_inputs = policy.get("stack_pointer_inputs", {})
        for key, fields in nested_inputs.items():
            index = int(key)
            require(index in [int(item) for item in inputs] and str(index) in policy["stack_scratch"],
                    "Nested pointer inputs require an observed stack object")
            raw = bytearray.fromhex(record["scratch_inputs"][str(index)])
            nested = {}
            for offset_text, extent in fields.items():
                offset, extent = int(offset_text), integer(extent)
                require(0 <= offset <= len(raw) - 4 and 0 < extent <= 4096,
                        "Invalid nested stack pointer input")
                pointer = int.from_bytes(raw[offset:offset + 4], "little")
                if not inside(pointer, extent, STACK, STACK_SIZE):
                    raise OutsideFixture("nested_stack_input_outside_stack", callee=name, argument=index)
                nested[offset_text] = read(pointer, extent).hex()
                raw[offset:offset + 4] = b"\\xff\\xff\\xff\\xff"
            record["scratch_inputs"][str(index)] = raw.hex()
            record.setdefault("nested_scratch_inputs", {})[str(index)] = nested
'''
    if scratch_anchor not in source:
        raise RuntimeError("Private nested stack input anchor changed")
    source = source.replace(scratch_anchor, scratch_replacement, 1)
    # This bank fixture observes the complete synthetic sound scratch region
    # (1 MiB) together with its adjacent declared tables.
    source = source.replace("MAX_REGION_BYTES = 1 << 20", "MAX_REGION_BYTES = 2 << 20", 1)
    source = source.replace("MAX_OBSERVED_BYTES = 4 << 20", "MAX_OBSERVED_BYTES = 32 << 20", 1)
    source = source.replace(
        'code.readonly[f"object{list(objects.values()).index(obj)}:{section[\'name\']}"]',
        'code.readonly[f"object{list(objects.values()).index(obj)}:{index}:{section[\'name\']}"]', 1)
    source = source.replace(
        'name = f\'object{list(objects.values()).index(obj)}:{section["name"]}\'',
        'name = f\'object{list(objects.values()).index(obj)}:{index}:{section["name"]}\'', 1)
    needle3 = "        require(\"compiler_runtime\" not in policy, \"Unknown compiler runtime boundary\")\n        esp, arguments, record = observe_call(name, policy, True)"
    replacement3 = """        require("compiler_runtime" not in policy, "Unknown compiler runtime boundary")
        if policy.get("sprintf_decimal_pair"):
            esp, arguments, record = observe_call(name, policy, True)
            record["before"] = snapshots(policy)
            fmt_pointer = arguments[1]
            fmt = bytearray()
            for offset in range(256):
                value = read(fmt_pointer + offset, 1)
                if value == b"\\0":
                    break
                fmt.extend(value)
            require(bytes(fmt).decode("ascii") == "play cdaudio from %d to %d",
                    "sprintf fixture received an unexpected format")
            signed = lambda value: value if value < 0x80000000 else value - 0x100000000
            rendered = f"play cdaudio from {signed(arguments[2])} to {signed(arguments[3])}"
            payload = rendered.encode("ascii") + b"\\0"
            destination = arguments[0]
            check_access(destination, len(payload), True)
            machine.mem_write(destination, payload)
            record["formatted_output_hex"] = payload.hex()
            record["after"] = snapshots(policy)
            esp = reg("esp")
            require(inside(esp, 4, STACK, STACK_SIZE), "sprintf return address is outside stack")
            ret = int.from_bytes(read(esp, 4), "little")
            set_reg("eax", len(payload) - 1)
            set_reg("esp", esp + 4)
            set_reg("eip", ret)
            return
        if policy.get("sprintf_single_decimal"):
            esp, arguments, record = observe_call(name, policy, True)
            record["before"] = snapshots(policy)
            fmt_pointer = arguments[1]
            fmt = bytearray()
            for offset in range(256):
                value = read(fmt_pointer + offset, 1)
                if value == b"\\0":
                    break
                fmt.extend(value)
            require(bytes(fmt).decode("ascii") == "m:\\language\\sonix\\pc_%ld.esf",
                    "sprintf fixture received an unexpected format")
            signed = arguments[2] if arguments[2] < 0x80000000 else arguments[2] - 0x100000000
            payload = f"m:\\language\\sonix\\pc_{signed}.esf".encode("ascii") + b"\\0"
            destination = arguments[0]
            check_access(destination, len(payload), True)
            machine.mem_write(destination, payload)
            record["formatted_output_hex"] = payload.hex()
            record["after"] = snapshots(policy)
            esp = reg("esp")
            require(inside(esp, 4, STACK, STACK_SIZE), "sprintf return address is outside stack")
            ret = int.from_bytes(read(esp, 4), "little")
            set_reg("eax", len(payload) - 1)
            set_reg("esp", esp + 4)
            set_reg("eip", ret)
            return
        esp, arguments, record = observe_call(name, policy, True)"""
    if needle3 not in source:
        raise RuntimeError("Private sprintf instrumentation anchor changed")
    source = source.replace(needle3, replacement3, 1)
    synthetic_anchor = '    ledger = {row["id"]: row for row in json.loads(recovery_bytes)["functions"]}\n    rows = [ledger[name] for name in ids]'
    synthetic_replacement = '''    ledger = {row["id"]: row for row in json.loads(recovery_bytes)["functions"]}
    ledger.update(spec.get("synthetic_rows", {}))
    rows = [ledger[name] for name in ids]'''
    if synthetic_anchor not in source:
        raise RuntimeError("Private synthetic-row fixture anchor changed")
    source = source.replace(synthetic_anchor, synthetic_replacement, 1)
    runtime_anchor = '''    if not native:
        for address, payload in [*getattr(code, "mapped_code", code).values(), *getattr(code, "readonly", {}).values()]:
            machine.mem_map(address, align(len(payload)))
            machine.mem_write(address, payload)
    for address in stubs:'''
    runtime_replacement = '''    if not native:
        for address, payload in [*getattr(code, "mapped_code", code).values(), *getattr(code, "readonly", {}).values()]:
            machine.mem_map(address, align(len(payload)))
            machine.mem_write(address, payload)
        # A narrowly declared original compiler-runtime helper may be replayed
        # from the PE image in Unicorn without launching the native module.
        for rva_text, extent_text in case.get("original_code_ranges", []):
            runtime_va, extent = base + integer(rva_text), integer(extent_text)
            for page in range(runtime_va & -PAGE, align(runtime_va + extent), PAGE):
                if page not in pages:
                    machine.mem_map(page, PAGE)
                    pages.add(page)
                offset = page - base
                machine.mem_write(page, image[offset:offset + PAGE])
    for address in stubs:'''
    if runtime_anchor not in source:
        raise RuntimeError("Private original-runtime replay anchor changed")
    source = source.replace(runtime_anchor, runtime_replacement, 1)
    valid_anchor = '    valid_code = list(entries.values()) if native else [(va, len(data)) for va, data in code.values()] + list(getattr(code,"clones",{}).values())'
    valid_replacement = '''    valid_code = list(entries.values()) if native else [(va, len(data)) for va, data in code.values()] + list(getattr(code,"clones",{}).values())
    valid_code.extend((base + integer(rva), integer(extent)) for rva, extent in case.get("original_code_ranges", []))'''
    if valid_anchor not in source:
        raise RuntimeError("Private original-runtime whitelist anchor changed")
    source = source.replace(valid_anchor, valid_replacement, 1)
    xmm_anchors = [
        ('for name in ("eax", "ebx", "ecx", "edx", "esi", "edi", "ebp", "esp", "eip", "eflags")',
         'for name in ("eax", "ebx", "ecx", "edx", "esi", "edi", "ebp", "esp", "eip", "eflags", "xmm0")'),
        ('machine.reg_write(REGISTERS[name], value & 0xffffffff)',
         'machine.reg_write(REGISTERS[name], value & ((1 << 128) - 1 if name == "xmm0" else 0xffffffff))'),
        ('set(response) <= {"eax", "ecx", "edx", "writes"}',
         'set(response) <= {"eax", "ecx", "edx", "xmm0", "writes"}'),
        ('arg in WIDTHS or arg in ("ecx", "edx")',
         'arg in WIDTHS or arg in ("ecx", "edx", "xmm0")'),
    ]
    for anchor, replacement in xmm_anchors:
        if anchor not in source:
            raise RuntimeError(f"Private XMM0 instrumentation anchor changed: {anchor}")
        source = source.replace(anchor, replacement, 1)
    response_anchor = '''        outputs = {}
        for register in ("eax", "ecx", "edx"):
            if register in response:
                value = int.from_bytes(scalar(integer(response[register], variables), 4), "little")
                set_reg(register, value)
                outputs[register] = value'''
    response_replacement = '''        outputs = {}
        for register in ("eax", "ecx", "edx", "xmm0"):
            if register in response:
                value = (integer(response[register], variables) & ((1 << 128) - 1) if register == "xmm0"
                         else int.from_bytes(scalar(integer(response[register], variables), 4), "little"))
                set_reg(register, value)
                outputs[register] = value'''
    if response_anchor not in source:
        raise RuntimeError("Private XMM0 response anchor changed")
    source = source.replace(response_anchor, response_replacement, 1)
    seeded_anchor = '''    def stub_call(name, policy):
        if policy.get("compiler_runtime") == "msvc_memset":'''
    seeded_replacement = '''    def stub_call(name, policy):
        if policy.get("compiler_runtime") == "seeded_xmm0":
            require(not native and policy["args"] == ["xmm0"] and policy.get("pop", 0) == 0,
                    "Unsupported seeded XMM0 runtime boundary")
            esp, arguments, record = observe_call(name, policy, True)
            before = snapshots(policy)
            responses = case.get("responses", {}).get(name, policy.get("responses", []))
            index = counts[name]
            counts[name] += 1
            if policy.get("expected_xmm0_input_fraction"):
                expected = int.from_bytes(__import__("struct").pack("<d", (index + 1) / 16384.0), "little")
                require((arguments[0] & ((1 << 64) - 1)) == expected,
                        "Modern log10 helper input differs from declared index/16384 sequence")
            response = responses[index] if index < len(responses) else policy.get("default")
            if response is None or "xmm0" not in response:
                raise OutsideFixture("seed_response_exhausted", stub=name, call_index=index)
            output = integer(response["xmm0"], variables) & ((1 << 128) - 1)
            set_reg("xmm0", output)
            after = snapshots(policy)
            trace.pop()
            compiler_checks.append({"check": "seeded_xmm0_runtime", "callee": name,
                                    "arguments": arguments, "before": before, "after": after,
                                    "xmm0_output": output, "response_index": index})
            ret = int.from_bytes(read(esp, 4), "little")
            set_reg("esp", esp + 4)
            set_reg("eip", ret)
            return
        if policy.get("compiler_runtime") == "msvc_memset":'''
    if seeded_anchor not in source:
        raise RuntimeError("Private seeded XMM0 runtime anchor changed")
    source = source.replace(seeded_anchor, seeded_replacement, 1)
    # The unmodified main TITLE unit leaves title_fx_pan out of line under
    # /Ob1. It is unreachable in this nonlinked fixture domain. Reserve only
    # its identity using the existing execution-forbidden COFF policy; do not
    # load a body, create a stub or permit execution at that address.
    closure_anchor = 'require(compiler == "modern-mingw", f"Unsupported cross-contribution code binding: {symbol}")'
    closure_replacement = 'require(compiler == "modern-mingw" or (compiler == "modern-msvc" and symbol == "_title_fx_pan"), f"Unsupported cross-contribution code binding: {symbol}")'
    if closure_anchor not in source:
        raise RuntimeError("Private unreachable-helper anchor changed")
    source = source.replace(closure_anchor, closure_replacement, 1)
    adapted = ROOT / "work/pkau/replay/lowword_runtime.py"
    adapted.parent.mkdir(parents=True, exist_ok=True)
    adapted.write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("pkau_differential", adapted)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, hashlib.sha256(source.encode("utf-8")).hexdigest()

differential, PRIVATE_HARNESS_SHA256 = load_private_differential()

def run(selector, fixture, mode, output):
    fixture, output = Path(fixture).resolve(), Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    scratch = output.parent / (output.stem + "_scratch")
    scratch.mkdir(parents=True, exist_ok=True)
    if mode == "modern-msvc":
        actual = differential.subprocess
        class CompileProxy:
            def __getattr__(self, name):
                return getattr(actual, name)

            def run(self, command, *args, **kwargs):
                if command and Path(command[0]).resolve() == differential.MODERN_CL.resolve():
                    # Preserve the external call boundaries used by the fixture transcript.
                    # /Ob0 follows /O2 and disables cross-function inlining in this replay.
                    if "/Ob0" not in command:
                        index = command.index("/O2") + 1 if "/O2" in command else 1
                        command.insert(index, "/Ob0")
                    if "/GS-" not in command:
                        index = command.index("/Ob0") + 1 if "/Ob0" in command else 1
                        command.insert(index, "/GS-")
                    if Path(command[-1]).name.lower() == "r04d80.c":
                        index = command.index("/Ob0") + 1 if "/Ob0" in command else 1
                        command.insert(index, "/Ob1")
                    if Path(command[-1]).name.lower() in ("host_sound_startup.cpp", "host_sound_bank.cpp"):
                        command.insert(1, "/DDIRECTSOUND_VERSION=0x0600")
                    if Path(command[-1]).name.lower() == "host_sound_startup.cpp":
                        index = command.index("/GS-") + 1 if "/GS-" in command else 1
                        command.insert(index, "/fp:fast")
                return actual.run(command, *args, **kwargs)
        differential.subprocess = CompileProxy()
    report = differential.run(selector, fixture, scratch, ORIGINAL_ROOT, mode)
    if mode == "modern-msvc":
        report["modern_recipe_note"] = "Main source is unmodified. MSVC /O2 /Gy with /Ob0 and /GS- preserves fixture call boundaries; TITLE /Ob1 keeps title_05080 as a call and reserves the unexecuted title_fx_pan section as execution-forbidden. Audio /DDIRECTSOUND_VERSION=0x0600 selects the original 20-byte descriptor (EXE 0xfefc); startup /fp:fast retains the declared seeded log10 compiler-runtime experiment. TITLE argument 2 is observed as u16 because the installed provider EXE 0xbf38 reads only that WORD."
    report["private_harness_sha256"] = PRIVATE_HARNESS_SHA256
    if json.loads(fixture.read_text(encoding="utf-8")).get("synthetic_rows"):
        report["synthetic_row_note"] = "The configured source extent is directly fixture-bound without adding a recovery ledger row."
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"selector": selector, "compiler": mode,
                      "cases": report["cases_run"], "passed": report["passed"],
                      "compiler_calls": report["compiler_calls"],
                      "first_divergence": report["first_divergence"],
                      "report": str(output)}))

if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit("usage: generic_replay.py SELECTOR FIXTURE MODE OUTPUT")
    run(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
