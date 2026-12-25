"""reviewed-unit-delta-v4: a unit loses unaccepted functions to another unit (no compiler, no originals)."""
from pathlib import Path
import sys
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / 'scripts')]
import repin
import unit_refresh as refresh
from test_unit_refresh_v3 import ACCEPTED, ADDED, PENDING, PENDING2, Unit, pin, undef, v3

MOVED = ('_moved', b'\xe8\0\0\0\0\xc3' + b'\x90' * 10, [(1, '_old_ext')], b'M' * 16)
MOVED2 = ('_moved', b'\xe9\0\0\0\0\xc3' + b'\x90' * 10, [(1, '_old_ext')], b'M' * 16)


def gone(before, name):
    return dict(before_sha256=refresh.group_digest(before, refresh.contribution_group(before, name)), after_sha256=None)


def v4(**changes):
    return v3(**{'profile': 'reviewed-unit-delta-v4', 'removed_functions': [], **changes})


class RemovedFunctionTests(unittest.TestCase):
    def setUp(self):
        self.before = Unit([ACCEPTED, MOVED, PENDING], ['_ext', '_old_ext'])
        self.after = Unit([ACCEPTED, PENDING], ['_ext'])

    def declared(self, **changes):
        return v4(**{**dict(removed_functions=['_moved'], contributions={'_moved': gone(self.before, '_moved')},
                            removed=[undef(self.before, '_old_ext')]), **changes})

    def check(self, after=None, declaration=None, protected=('_accepted',)):
        return refresh.check_delta(self.before, after or self.after, declaration or self.declared(), set(protected))

    def test_moved_definition_with_its_own_external_passes(self):
        self.assertEqual(self.check()['removed_functions'], ['_moved'])
        self.assertEqual(refresh.declared_removed_functions(self.declared()), ['_moved'])

    def test_older_profiles_still_refuse_a_lost_function(self):
        with self.assertRaisesRegex(ValueError, 'section inventory'):
            self.check(declaration=v3(removed=[undef(self.before, '_old_ext')]))
        with self.assertRaisesRegex(ValueError, 'Invalid reviewed unit delta'):
            self.check(declaration=dict(self.declared(), profile='reviewed-unit-delta-v3'))

    def test_undeclared_or_mispinned_removal_refuses(self):
        with self.assertRaisesRegex(ValueError, 'section inventory'):
            self.check(declaration=v4(removed=[undef(self.before, '_old_ext')]))
        for pinned in (dict(before_sha256='0' * 64, after_sha256=None), gone(Unit([MOVED2], ['_old_ext']), '_moved')):
            with self.assertRaisesRegex(ValueError, 'before contribution differs'):
                self.check(declaration=self.declared(contributions={'_moved': pinned}))
        with self.assertRaisesRegex(ValueError, 'symbol/auxiliary'):
            self.check(declaration=self.declared(removed=[]))
        with self.assertRaisesRegex(ValueError, 'exactly one pinned contribution'):
            self.check(declaration=self.declared(contributions={}))

    def test_a_function_that_stays_or_is_accepted_cannot_be_declared_removed(self):
        with self.assertRaisesRegex(ValueError, 'must not exist after'):
            self.check(after=self.before)
        with self.assertRaisesRegex(ValueError, 'touches an accepted contribution'):
            self.check(protected=('_accepted', '_moved'))

    def test_every_other_contribution_stays_exact_and_in_order(self):
        with self.assertRaisesRegex(ValueError, 'Undeclared section'):
            self.check(after=Unit([ACCEPTED, PENDING2], ['_ext']))
        with self.assertRaisesRegex(ValueError, 'Accepted contribution changed'):
            self.check(after=Unit([PENDING, ACCEPTED], ['_ext']))
        with self.assertRaisesRegex(ValueError, 'Undeclared section'):
            self.check(after=Unit([ACCEPTED, PENDING], ['_ext'], data=b'\1' * 4))
        self.after.sections.append(dict(self.after.sections[0], name='.rdata'))
        with self.assertRaisesRegex(ValueError, 'section inventory'):
            self.check()

    def test_an_external_whose_first_user_left_is_declared_on_both_sides(self):
        before = Unit([ACCEPTED, MOVED, PENDING], ['_shared', '_ext', '_old_ext'])
        after = Unit([ACCEPTED, PENDING], ['_ext', '_shared'])
        declaration = dict(removed_functions=['_moved'], contributions={'_moved': gone(before, '_moved')})
        with self.assertRaisesRegex(ValueError, 'symbol/auxiliary'):
            refresh.check_delta(before, after, v4(removed=[undef(before, '_old_ext')], **declaration), {'_accepted'})
        declaration.update(removed=[undef(before, '_old_ext'), undef(before, '_shared')], added=[undef(after, '_shared')])
        refresh.check_delta(before, after, v4(**declaration), {'_accepted'})

    def test_removal_addition_and_change_together(self):
        after = Unit([ACCEPTED, PENDING2, ADDED], ['_ext', '_new_ext'])
        result = self.check(after, self.declared(
            added=[undef(after, '_new_ext')], added_functions=['_added'], changed_functions=['_pending'],
            contributions={'_moved': gone(self.before, '_moved'), '_added': pin(None, after, '_added'),
                           '_pending': pin(self.before, after, '_pending')}))
        self.assertEqual((result['added_functions'], result['changed_functions'], result['removed_functions']),
                         (['_added'], ['_pending'], ['_moved']))

    def test_rename_still_applies_beside_a_removal(self):
        before = Unit([ACCEPTED, MOVED, PENDING], ['_ext', '_old_ext', '_old'])
        before.sections[5]['relocations'].append(dict(offset=8, symbol='_old', type=20))
        after = Unit([ACCEPTED, PENDING], ['_ext', '_new'])
        after.sections[3]['relocations'].append(dict(offset=8, symbol='_new', type=20))
        declaration = v4(removed_functions=['_moved'], contributions={'_moved': gone(before, '_moved')},
                         removed=[undef(before, '_old_ext')],
                         symbol_renames=[dict(before=undef(before, '_old'), after=undef(after, '_new'))])
        self.assertEqual(refresh.check_delta(before, after, declaration, {'_accepted'})['symbol_renames'], {'_old': '_new'})

    def test_label_renames_follow_their_section(self):
        def labelled(functions, externals, label, value=4):
            unit = Unit(functions, externals)
            number = next(s['section'] for s in unit.symbols.values() if s['name'] == '_pending')
            unit.symbols[999] = dict(name=label, value=value, section=number, type=0, storage=6, aux=[])
            return unit
        before = labelled([ACCEPTED, MOVED, PENDING], ['_ext', '_old_ext'], '$L20')
        after = labelled([ACCEPTED, PENDING], ['_ext'], '$L10')
        declaration = dict(removed_functions=['_moved'], contributions={'_moved': gone(before, '_moved')},
                           removed=[undef(before, '_old_ext')])
        rename = dict(before=undef(before, '$L20'), after=undef(after, '$L10'))
        result = refresh.check_delta(before, after, v4(symbol_renames=[rename], **declaration), {'_accepted'})
        self.assertEqual(result['symbol_renames'], {'$L20': '$L10'})
        other = labelled([ACCEPTED, PENDING], ['_ext'], '$L10', value=5)
        with self.assertRaisesRegex(ValueError, 'only the name'):
            refresh.check_delta(before, other, v4(symbol_renames=[dict(rename, after=undef(other, '$L10'))], **declaration), {'_accepted'})
        after.symbols[999]['section'] = 1
        with self.assertRaisesRegex(ValueError, 'only the name'):
            refresh.check_delta(before, after, v4(symbol_renames=[dict(rename, after=undef(after, '$L10'))], **declaration), {'_accepted'})

    def test_plan_and_delta_must_declare_the_same_removed_functions(self):
        declaration = self.declared()
        repin.check_refresh_additions(dict(sources={'src/a.c': dict(removed_functions=['_moved'])}), {'src/a.c': declaration})
        for sources in ({'src/a.c': {}}, {'src/a.c': dict(removed_functions=['_moved', '_other'])}):
            with self.assertRaisesRegex(ValueError, 'disagree about removed functions'):
                repin.check_refresh_additions(dict(sources=sources), {'src/a.c': declaration})
        with self.assertRaisesRegex(ValueError, 'disagree about removed functions'):
            repin.check_refresh_additions(dict(sources={'src/a.c': dict(removed_functions=['_moved'])}), {'src/a.c': v3()})


if __name__ == '__main__':
    unittest.main()
