"""Run a differential script whose bytes accepted proofs pin, on the unit that holds its functions now.

angle_lookup_, contact_motion_ and scene_insert_differential.py name source fragments that were joined into
src/shared/actor_unit.c and action_unit.c. The scripts stay as the proofs recorded them; this driver gives them
a slice of the unit instead of the fragment.
"""
import argparse
import importlib
import re
import sys

from env import ROOT
import unit_slice

UNITS = {
    'angle_lookup': ('src/shared/action_unit.c', ['lookup_tangent_angle', 'lookup_cosine_phase'], {}),
    'contact_motion': ('src/shared/action_unit.c', ['damped_contact_motion', 'contact_motion', 'rounded_sine_angle',
                                                    'cosine_angle', 'advance_object_motion'],
                       {'land_on_support': 'eng1_29e20', 'land_on_ground': 'eng1_29f50'}),   # names of its services
    'scene_insert': ('src/shared/actor_unit.c', ['insert_scene'], {}),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', choices=sorted(UNITS))
    name = parser.parse_args().name
    source, functions, old_names = UNITS[name]
    output = ROOT / 'work/pinned_differentials' / name
    fixture = unit_slice.write(ROOT / source, output, functions)
    text = fixture.read_text(encoding='utf-8')
    for new, old in old_names.items():
        text = re.sub(r'\b%s\b' % new, old, text)
    fixture.write_text(text, encoding='utf-8', newline='\n')
    script = importlib.import_module(name + '_differential')
    if name == 'contact_motion':
        script.SOURCES = [fixture.relative_to(ROOT).as_posix(), 'src/title/title_sine.c']
    else:
        script.SOURCE = fixture
    sys.argv = [name, '--output', str(output)]
    script.main()


if __name__ == '__main__':
    main()
