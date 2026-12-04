"""Expand explicit finite fixture domains into existing schema-1 regions/stubs.

These are writable test providers and recording boundaries, never production
data owners, capacity evidence, or recovered callee implementations.
"""
from __future__ import annotations

import copy
import random

WIDTHS = {"u8": 1, "u16": 2, "u32": 4}
LIMIT = 1 << 20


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
