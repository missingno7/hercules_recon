"""Expand explicit finite fixture domains into existing schema-1 regions/stubs.

These are writable test providers and recording boundaries, never production
data owners, capacity evidence, or recovered callee implementations.
"""
from __future__ import annotations

import copy
import random

WIDTHS = {"u8": 1, "u16": 2, "u32": 4}
LIMIT = 1 << 20
MAX_PRINTF_FORMAT = 4096
MAX_PRINTF_STRING = 4096


def printf_argument_plan(format_bytes):
    """Return the x86 promoted argument widths used by a supported printf format.

    Widths are stack bytes, not source-language object sizes.  In particular,
    Windows x86 ``long`` and pointers occupy four bytes, while ``long long``
    and floating conversions occupy eight.  Dynamic ``*`` widths are rejected
    because they add arguments not described by a conversion specifier.
    """
    if not isinstance(format_bytes, bytes):
        raise ValueError("printf format must be bytes")
    end = format_bytes.find(b"\0")
    if end < 0 or end >= MAX_PRINTF_FORMAT:
        raise ValueError("printf format is not NUL terminated within the fixture limit")
    data = format_bytes[:end]
    plan = []
    i = 0
    while i < len(data):
        if data[i] != ord("%"):
            i += 1
            continue
        i += 1
        if i >= len(data):
            raise ValueError("truncated printf conversion")
        if data[i] == ord("%"):
            i += 1
            continue
        while i < len(data) and data[i] in b"-+ #0'":
            i += 1
        if i < len(data) and data[i] == ord("*"):
            raise ValueError("unsupported dynamic printf width '*'")
        while i < len(data) and ord("0") <= data[i] <= ord("9"):
            i += 1
        precision = None
        if i < len(data) and data[i] == ord("."):
            i += 1
            if i < len(data) and data[i] == ord("*"):
                raise ValueError("unsupported dynamic printf precision '*'")
            start = i
            while i < len(data) and ord("0") <= data[i] <= ord("9"):
                i += 1
            precision = int(data[start:i] or b"0")
        length = ""
        if data[i:i + 3] == b"I64":
            length, i = "I64", i + 3
        elif data[i:i + 2] in (b"hh", b"ll"):
            length, i = data[i:i + 2].decode("ascii"), i + 2
        elif i < len(data) and data[i] in b"hlztjL":
            length, i = chr(data[i]), i + 1
        if i >= len(data):
            raise ValueError("truncated printf conversion")
        specifier = chr(data[i])
        i += 1
        if specifier in "diuoxX":
            width = 8 if length in ("ll", "I64", "j") else 4
            signed = specifier in "di"
        elif specifier in "cspn":
            if length:
                raise ValueError(f"unsupported printf length modifier {length!r} for %{specifier}")
            width, signed = 4, specifier == "c"
        elif specifier in "fFeEgGaA":
            if length not in ("", "l", "L"):
                raise ValueError(f"unsupported printf length modifier {length!r} for %{specifier}")
            width, signed = 8, False
        else:
            raise ValueError(f"unsupported printf conversion %{specifier}")
        item = {"specifier": specifier, "width": width, "signed": signed}
        if precision is not None:
            item["precision"] = precision
        plan.append(item)
    return plan


def capture_cdecl_variadic(format_bytes, stack_address, read, read_c_string):
    """Capture the ordered promoted arguments following a fixed format pointer."""
    plan = printf_argument_plan(format_bytes)
    arguments = []
    cursor = stack_address
    string_bytes = 0
    for item in plan:
        raw = read(cursor, item["width"])
        if len(raw) != item["width"]:
            raise ValueError("truncated variadic argument on fixture stack")
        record = {"specifier": item["specifier"], "width": item["width"]}
        if item["specifier"] == "s":
            pointer = int.from_bytes(raw, "little")
            payload = read_c_string(pointer, item.get("precision"))
            record["bytes"] = payload.hex()
            string_bytes += len(payload)
        else:
            value = int.from_bytes(raw, "little")
            if item["signed"] and value & (1 << (item["width"] * 8 - 1)):
                value -= 1 << (item["width"] * 8)
            record["value"] = value
            record["raw"] = raw.hex()
        arguments.append(record)
        cursor += item["width"]
    return {"format_bytes": format_bytes.hex(), "variadic_arguments": arguments,
            "variadic_argument_count": len(arguments), "stack_bytes": cursor - stack_address,
            "string_bytes": string_bytes}


def number(value):
    result = int(value, 0) if isinstance(value, str) else value
    if type(result) is not int:
        raise ValueError(f"Expected a deterministic integer, got {value!r}")
    return result


def expand(spec):
    """Return a copy; reject collisions rather than replacing reviewed bindings."""
    result = copy.deepcopy(spec)
    regions = result.setdefault("regions", [])
    bindings = result.setdefault("bindings", {})
    stubs = result.setdefault("stubs", {})
    declarations = result.setdefault("fixture_scaffolding", {})
    providers = result.pop("data_providers", [])
    hooks = result.pop("recording_hooks", {})
    if providers or hooks:
        declarations["limit"] = (
            "Fixture-only synthetic domains and external responses; no production "
            "provider, identity, capacity or callee-contract claim."
        )
    names = {r["name"] for r in regions}
    for provider in providers:
        name, kind = provider["name"], provider["type"]
        count = number(provider["count"])
        if (name in names or kind not in WIDTHS or type(count) is not int
                or not 0 < count * WIDTHS[kind] <= LIMIT or not provider.get("domain")):
            raise ValueError(f"Invalid fixture data prefix: {name}")
        if ("va" in provider) == ("rva" in provider):
            raise ValueError(f"{name}: declare exactly one fixture address")
        size = count * WIDTHS[kind]
        initial = copy.deepcopy(provider["initial"])
        if set(initial) == {"seed"}:
            rng = random.Random(number(initial["seed"]))
            initial = {"hex": bytes(rng.randrange(256) for _ in range(size)).hex()}
        region = {"name": name, "size": size, "kind": "global", "writable": True,
                  "initial": initial, "writes": copy.deepcopy(provider.get("writes", [])),
                  **{k: provider[k] for k in ("va", "rva") if k in provider}}
        symbols = provider["symbols"]
        if not isinstance(symbols, list) or not symbols:
            raise ValueError(f"{name}: declare at least one exact COFF symbol")
        for symbol in symbols:
            if symbol in bindings:
                raise ValueError(f"Duplicate fixture binding: {symbol}")
            bindings[symbol] = "$" + name
        regions.append(region)
        names.add(name)
    if providers:
        declarations.setdefault("data_providers", []).extend(providers)
    for name, declaration in hooks.items():
        if name in stubs or not declaration.get("domain"):
            raise ValueError(f"Invalid recording hook: {name}")
        policy = copy.deepcopy(declaration)
        policy.pop("domain")
        kind = policy.get("kind")
        if kind is not None:
            if kind != "cdecl_variadic":
                raise ValueError(f"{name}: unsupported recording hook kind {kind!r}")
            args = policy.get("args")
            format_arg = policy.get("format_arg")
            if (not isinstance(args, list) or not args
                    or any(arg not in WIDTHS for arg in args)
                    or type(format_arg) is not int or not 0 <= format_arg < len(args)
                    or args[format_arg] != "u32" or number(policy.get("pop", 0)) != 0):
                raise ValueError(f"{name}: cdecl_variadic needs stack-only fixed args, a u32 format_arg, and pop 0")
        returns = policy.pop("seeded_returns", None)
        if returns is not None:
            if "responses" in policy or "default" in policy:
                raise ValueError(f"{name}: ambiguous recording returns")
            kind, count = returns["type"], number(returns["count"])
            if kind not in WIDTHS or type(count) is not int or not 0 < count <= 1000:
                raise ValueError(f"{name}: invalid recording return domain")
            choices = returns.get("choices")
            if choices is not None and not choices:
                raise ValueError(f"{name}: empty recording return domain")
            rng = random.Random(number(returns["seed"]))
            values = [number(rng.choice(choices)) if choices is not None else
                      rng.randrange(1 << (WIDTHS[kind] * 8)) for _ in range(count)]
            if any(type(v) is not int or not 0 <= v < (1 << (WIDTHS[kind] * 8)) for v in values):
                raise ValueError(f"{name}: recording return outside declared type")
            policy["responses"] = [{"eax": v} for v in values]
        if "observe" not in policy:
            policy["observe"] = [r["name"] for r in regions]
            # fixture_gen can add argument objects after expansion. Resolve
            # this default again after the runner materializes every region.
            policy["recording_observe_all"] = True
        policy.setdefault("observe_sha256", True)
        stubs[name] = policy
    if hooks:
        declarations.setdefault("recording_hooks", {}).update(hooks)
    return result
