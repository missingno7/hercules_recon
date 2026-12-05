# Owner proposal: exact ENG1 allocation extents

No new acceptance form is proposed for landing. None of the thirteen assigned
roots has an independently established exact native allocation extent. Keep
their existing reference proofs intact and their ownership provisional.

A stripped PE does not, in general, encode C object boundaries. Even a complete
enumeration of executed accesses would describe accessed bytes, not unused
trailing elements, padding, or an enclosing aggregate. A static enumeration is
weaker still: computed pointers, values passed through interfaces and aliases
must be closed before calling it complete. Our direct-reference audit is not
such a closure. All modules' equal preferred bases must not be conflated.

The useful general method is to maintain separate obligations:

1. Establish module identity and a native base with independent original
   witnesses. Inventory relocations into a region, including interior targets
   and exclusive bounds; identify operand widths and address arithmetic.
2. Derive a required accessible footprint and member views from original
   instructions, bounded loops, reads, writes and bulk operations. Preserve
   disjoint scalar views and uncertainty over grouping. A bulk length or a
   loop bound proves the operation's span, not automatically its allocation.
3. Obtain an independent native endpoint/correspondence certificate, such as
   original COFF/CodeView/MAP records that actually specify contributions and
   object sizes, or a separately reviewed uniquely identifying whole-owner
   argument. A MAP name/address alone is insufficient if it has no size.
4. Freshly compile the canonical owner in its real language/include/flag context;
   distinguish declared object sizes from alignment intervals and section sizes.
   Only after native endpoints and ownership agree can member_storage's exact
   owner_size and member macros be populated, followed by member_compare,
   binding_rename, repin and protection of affected accepted contributions.

No step can replace step 3 with a fitted modern source layout. The existing
layout-name ruling in docs/title_link_goal.md, “Establish ownership first, and
apply only to complete blocks,” expressly prevents this circular inference.
Current ENG1 source data units are reconstructed shared collections of COMMONs,
not independently recovered original defining contributions. Fresh compilation
confirms those COMMON sizes; it supplies no neighbour placement in the original.

Counterexamples the tempting shortcuts cannot exclude:

- One DWORD, a longer array used only at index zero, and an aggregate whose first
  member is that DWORD produce the same direct uses and loader-zero contents.
- Two adjacent scalar objects and two members of one aggregate can have the same
  addresses, widths, initialization and relocations. Relocations identify target
  addresses, not allocations.
- A four-byte scalar followed by an eight-aligned object can have an eight-byte
  next-symbol interval. The interval is not the scalar's declared size (the bss1
  u0cc90 example is an existing measured instance).
- An array of 81 records and a larger array whose prefix has 81 initialized
  records and whose consumers stop at 81 preserve the measured resource view.
  An adjacent initialized contribution can also produce the same PE bytes.
- ENG1 159b6 reads four bytes at 6ef90 and 159bc masks to sixteen bits. This
  cannot choose between a WORD with an over-read and a larger allocation. It
  does not establish a union or meaningful high WORD.
- The 71370 immediates at 28320/28380 are exclusive command-table bounds. They
  do not access the callback-pointer cell at that address and cannot bound it.
- Changing layout-chosen names, equal-size roles, or zero-tail partitioning can
  reproduce a neighbour layout without recovering original ownership.

If an access-only endpoint form is desired, it needs a separate owner ruling
and native positive evidence. Its negative controls must include unused tail
elements, adjacent equal-size cells, swapped roles, a shifted base in equal
zeros, alignment padding, an interior relocation labelled as a base, an
exclusive bound labelled as a cell access, unresolved computed aliases, and
using selected callers as their own independent witnesses. This lane neither
implements nor uses that form. The bss1 proposal remains a constraint, not an
approved shortcut.

The existing file-data-owner-v1 schema accepts only extent_claim "minimum".
Legacy data bindings may pin a 1620-byte reference/content span without an
extent_claim field; that absence is not an exact-allocation certificate. The
current accepted reference records are inventoried separately in
client_inventory.json. Nothing here downgrades their function matching status.
