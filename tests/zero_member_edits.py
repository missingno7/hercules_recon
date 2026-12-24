"""The complete reviewed difference that zero-section-member-v1 makes in a relocated comparator.
The verbatim tests apply exactly these edits to the pinned comparator; any other difference still fails."""
OLD_GUARD = ("            if sym['type'] & 0x20 or sym['section'] != 0 or sym['value'] not in (0, extent):\n"
             "                raise ValueError('Loader-zero caller symbol must be undefined or exact-size COMMON data')\n")
ZERO_MEMBER_EDITS = [
    (OLD_GUARD, "            from zero_section_member import PROFILE as ZERO_MEMBER, verify_caller as verify_zero_member\n"),
    ("                raise ValueError('Loader-zero binding needs its independently compiled owner object')\n",
     "                raise ValueError('Loader-zero binding needs its independently compiled owner object')\n"
     "            representation = record.get('owner_storage')\n"
     "            if representation == ZERO_MEMBER:\n"
     "                verify_zero_member(obj, sym, owner, name, record)\n"
     "            elif sym['type'] & 0x20 or sym['section'] != 0 or sym['value'] not in (0, extent):\n"
     "                raise ValueError('Loader-zero caller symbol must be undefined or exact-size COMMON data')\n"),
    ("                raise ValueError('Same-name loader-zero owner cannot carry an alias adapter')\n"
     "            representation = record.get('owner_storage')\n",
     "                raise ValueError('Same-name loader-zero owner cannot carry an alias adapter')\n"),
    ("                verify_zero_section(owner, owner_name, extent)\n",
     "                verify_zero_section(owner, owner_name, extent)\n"
     "            elif representation == ZERO_MEMBER:\n"
     "                pass  # The exact member and caller identity were checked above.\n"),
]


def apply_zero_member_edits(case, text):
    for old, new in ZERO_MEMBER_EDITS:
        case.assertEqual(text.count(old), 1, old)
        text = text.replace(old, new, 1)
    return text
