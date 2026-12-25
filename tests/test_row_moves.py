"""reviewed-row-moves-v1: an accepted function moves to another canonical unit in one repin.apply() transaction.

The shared miniature repository of test_binding_rename.py (real COFF objects, no compiler, no original image) gets
a unit src/home.c that the caller and the renamed callee belong to. Every refusal must restore every byte.
"""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import repin  # noqa: E402
import row_moves  # noqa: E402
import test_binding_rename as base  # noqa: E402
from test_binding_rename import RELOCATED, sha, write_coff  # noqa: E402

RET = b'\xc3' + b'\x90' * 15
CODE = b'\xe8\0\0\0\0\xa1\0\0\0\0\xc3' + b'\x90' * 5
CALLER = ('_caller', CODE, [(1, '_new_callee', 20), (6, '_cell', 6)])
CONFIG = 'config/eng1/sources.json'
ENG3 = 'assets/pc/HERCULES/ENG3.DLL'
HOME_BEFORE = b'void home(void) {}\n'
HOME_AFTER = b'void home(void) {}\nvoid new_callee(void) {}\nint caller(void) { new_callee(); return cell; }\n'
CALLEE_BEFORE = b'void old_callee(void) {}\nvoid stay(void) {}\n'
CALLEE_AFTER = b'void stay(void) {}\n'


class MoveFixture(base.Fixture):
    """The caller (relocated) moves src/caller.c -> src/home.c and that file disappears; the callee (raw) moves
    src/callee.c -> src/home.c under a new name; stay() keeps src/callee.c."""

    def __init__(self, root):
        super().__init__(root)
        for folder in ('config/eng1', 'work/tmp'):
            (root / folder).mkdir(parents=True, exist_ok=True)
        self.write('src/home.c', HOME_BEFORE)
        self.write('src/callee.c', CALLEE_BEFORE)
        self.write_json(CONFIG, dict(omit_functions={}, notes='before'))
        self.object(HOME_BEFORE, [('_home', RET, [])], [])
        self.object(HOME_AFTER, [('_home', RET, []), ('_new_callee', RET, []), CALLER], [('_cell', 0)], [])
        self.object(CALLEE_BEFORE, [('_old_callee', RET, []), ('_stay', RET, [])], [])
        self.object(CALLEE_AFTER, [('_stay', RET, [])], [])
        rows = [self.row('m.callee', '_old_callee', 'src/callee.c', 'FUNCTION_MATCH', 0x1000),
                self.row('m.stay', '_stay', 'src/callee.c', 'FUNCTION_MATCH', 0x1100),
                self.row('m.home', '_home', 'src/home.c', 'FUNCTION_MATCH', 0x1200),
                *(r for r in self.state['functions'] if r['id'] != 'm.callee')]
        for row in rows:
            row['proof']['context_sha256'] = {row['source']: row['proof']['source_sha256']}
        self.state['functions'] = rows

    def object(self, text, functions, externals, labels=()):
        self.objects[sha(text)] = write_coff(self.root / ('objects/%s.obj' % sha(text)[:12]), functions, externals, labels)
        return text

    def compiled(self, source, flags):
        return self.objects[sha((self.root / source).read_bytes())]

    def candidate(self, text):
        name = 'work/cand/' + sha(text)[:12]
        self.write(name, text)
        return dict(candidate=name, candidate_sha256=sha(text))

    def change(self, name, text):
        return dict(self.candidate(text), before_sha256=sha((self.root / name).read_bytes()))

    def declare(self, plan, path, **review):
        """Write one durable review and name it in the plan."""
        self.write_json(path, dict(dict(schema=1, reason='The function belongs to this unit.'), **review))
        key = 'row_moves' if review['profile'] == row_moves.PROFILE else 'binding_review'
        plan[key] = dict(path=path, sha256=sha((self.root / path).read_bytes()))

    def move_plan(self, home=HOME_AFTER, callee=CALLEE_AFTER, moves=None, renames=None, removed=('src/caller.c',),
                  config=None, created=None):
        plan = dict(state_sha256=sha((self.root / 'recovery.json').read_bytes()), promotions=[],
                    sources={'src/home.c': self.change('src/home.c', home)}, created_sources=dict(created or {}),
                    removed_sources={n: sha((self.root / n).read_bytes()) for n in removed}, companions={})
        if callee is not None:
            plan['sources']['src/callee.c'] = self.change('src/callee.c', callee)
        config = json.dumps(config or dict(omit_functions={}, notes='after')).encode()
        plan['companions'][CONFIG] = self.change(CONFIG, config)
        if moves is None:
            moves = {'m.callee': dict(from_source='src/callee.c', to_source='src/home.c',
                                      from_symbol='_old_callee', to_symbol='_new_callee'),
                     'm.caller': dict(from_source='src/caller.c', to_source='src/home.c',
                                      from_symbol='_caller', to_symbol='_caller')}
        self.declare(plan, 'evidence/moves.json', profile=row_moves.PROFILE, moves=moves,
                     removed_sources=plan['removed_sources'],
                     created_sources={n: i['candidate_sha256'] for n, i in plan['created_sources'].items()})
        renames = {'_old_callee': '_new_callee'} if renames is None else renames
        if renames:
            self.declare(plan, 'evidence/names.json', profile='reviewed-binding-rename-v1', bindings={'m.caller': dict(
                bindings_path='evidence/parent.json', bindings_sha256=sha((self.root / 'evidence/parent.json').read_bytes()),
                renames=renames)})
        return plan


class RowMoveTests(unittest.TestCase):
    tearDown = base.EndToEndApplyTests.tearDown
    before_report = base.EndToEndApplyTests.before_report
    run_apply = base.EndToEndApplyTests.run_apply

    def setUp(self):
        with base.patch.object(base, 'Fixture', MoveFixture):
            base.EndToEndApplyTests.setUp(self)
        more = [base.patch.object(row_moves, 'ROOT', self.root),
                base.patch.object(row_moves, '_object', self.fx.compiled)]
        for p in more:
            p.start()
        self.patches += more

    def tree(self):
        """Everything a refusal must leave as it was; preserved snapshots are content-addressed copies and may stay."""
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in sorted(self.root.rglob('*'))
                if p.is_file() and p.relative_to(self.root).parts[0] in ('src', 'config', 'evidence', 'recovery.json') and
                'repin_snapshots' not in p.parts}

    def save_state(self):
        (self.root / 'recovery.json').write_text(json.dumps(self.fx.state, indent=2) + '\n')

    def rows(self):
        return {r['id']: r for r in json.loads((self.root / 'recovery.json').read_bytes())['functions']}

    def refuse(self, message, plan=None, **options):
        plan = plan or self.fx.move_plan(**options)
        before = self.tree()
        with self.assertRaisesRegex(Exception, message):
            self.run_apply(plan)
        self.assertEqual(self.tree(), before)
        self.assertEqual(list((self.root / 'work/repin').glob('journal*')), [])

    # ---- accepted

    def test_moves_a_relocated_and_a_renamed_raw_row_and_removes_the_empty_unit(self):
        old = self.rows()
        caller_source = (self.root / 'src/caller.c').read_bytes()
        receipt = self.run_apply(self.fx.move_plan())
        rows = self.rows()
        self.assertEqual(list(rows), list(old))
        caller, callee = rows['m.caller'], rows['m.callee']
        self.assertEqual((caller['source'], caller['symbol'], caller['status']), ('src/home.c', '_caller', RELOCATED))
        self.assertEqual((callee['source'], callee['symbol'], callee['status']), ('src/home.c', '_new_callee', 'FUNCTION_MATCH'))
        for row in (caller, callee, rows['m.home']):
            self.assertEqual(row['proof']['source_sha256'], sha(HOME_AFTER))
            self.assertEqual(row['proof']['context_sha256'], {'src/home.c': sha(HOME_AFTER)})
        history = callee['source_history'][0]
        self.assertEqual((history['source'], history['symbol'], history['review']),
                         ('src/callee.c', '_old_callee', 'evidence/moves.json'))
        self.assertEqual({k: caller[k] for k in ('rva', 'size', 'flags', 'target')},
                         {k: old['m.caller'][k] for k in ('rva', 'size', 'flags', 'target')})
        self.assertEqual(rows['m.other'], old['m.other'])
        self.assertFalse((self.root / 'src/caller.c').exists())
        # The parent manifest pins the removed file: the pin stays readable.
        snapshot = caller['proof']['reference_snapshots']['src/caller.c']
        self.assertEqual((self.root / snapshot).read_bytes(), caller_source)
        self.assertEqual(json.loads((self.root / CONFIG).read_bytes())['notes'], 'after')
        manifest = json.loads((self.root / caller['proof']['bindings_path']).read_bytes())
        self.assertEqual(manifest['functions']['m.caller']['symbols']['_new_callee'], base.function_record(0x1000, [1]))
        self.assertEqual(receipt['row_moves']['removed'], {'src/caller.c': sha(caller_source)})
        self.assertEqual(receipt['row_moves']['selections'][Path(base.T).name.upper()]['rows'], 2)

    def test_moves_into_a_created_unit(self):
        text = self.fx.object(b'int caller(void) { old_callee(); return cell; }  /* new unit */\n',
                              [('_caller', CODE, [(1, '_old_callee', 20), (6, '_cell', 6)])], [('_old_callee', 0x20), ('_cell', 0)])
        plan = self.fx.move_plan(home=HOME_BEFORE, callee=None, renames={}, created={'src/fresh.c': self.fx.candidate(text)},
                                 moves={'m.caller': dict(from_source='src/caller.c', to_source='src/fresh.c',
                                                         from_symbol='_caller', to_symbol='_caller')})
        self.run_apply(plan)
        self.assertEqual((self.root / 'src/fresh.c').read_bytes(), text)
        self.assertEqual(self.rows()['m.caller']['proof']['context_sha256'], {'src/fresh.c': sha(text)})

    def test_the_old_unit_keeps_the_function_of_another_module(self):
        other = dict(self.fx.row('x.callee', '_old_callee', 'src/callee.c', 'FUNCTION_MATCH', 0x900), target=ENG3)
        self.fx.state['functions'].append(other)
        self.save_state()
        self.refuse('_old_callee')                              # its provider would disappear
        self.run_apply(self.fx.move_plan(callee=None))          # the old unit stays as it is: both modules are served
        self.assertEqual(self.rows()['x.callee'], other)
        self.assertEqual(self.rows()['m.callee']['source'], 'src/home.c')

    def pending(self, before, after):
        """A masked-only caller late(), in its own unit first, moves with the others."""
        old, new = b'int late(void) { old_callee(); }\n', HOME_AFTER + b'int late(void) { new_callee(); }\n'
        self.fx.write('src/late.c', old)
        self.fx.object(old, [('_late', *before)], [('_old_callee', 0x20)])
        self.fx.object(new, [('_home', RET, []), ('_new_callee', RET, []), CALLER, ('_late', *after)], [('_cell', 0)])
        self.fx.state['functions'].append(self.fx.row('m.late', '_late', 'src/late.c', 'CODEGEN_SIMILAR', 0x3000))
        self.save_state()
        plan = self.fx.move_plan(home=new, removed=('src/caller.c', 'src/late.c'))
        review = json.loads((self.root / 'evidence/moves.json').read_bytes())
        review['moves']['m.late'] = dict(from_source='src/late.c', to_source='src/home.c', from_symbol='_late', to_symbol='_late')
        self.fx.declare(plan, 'evidence/moves.json', **review)
        return plan

    def test_a_masked_row_moves_with_equal_masked_code(self):
        code = b'\xe8\0\0\0\0\xc3' + b'\x90' * 10
        self.run_apply(self.pending((code, [(1, '_old_callee', 20)]), (code, [(1, '_new_callee', 20)])))
        row = self.rows()['m.late']
        self.assertEqual((row['source'], row['status']), ('src/home.c', 'CODEGEN_SIMILAR'))

    def test_a_masked_row_with_other_code_is_refused(self):
        code = b'\xe8\0\0\0\0\xc3' + b'\x90' * 10
        self.refuse('diagnostic function compiles differently: m.late',
                    plan=self.pending((code, [(1, '_old_callee', 20)]), (code[:-1] + b'\xcc', [(1, '_new_callee', 20)])))

    # ---- refused; every byte restored

    def home(self, caller=CALLER, callee='_new_callee', externals=(), text=b'/* variant */\n'):
        functions = [('_home', RET, []), (callee, RET, []), caller]
        return self.fx.object(HOME_AFTER + text, functions, [('_cell', 0), *externals])

    def test_changed_addend(self):
        code = CODE[:6] + b'\x04' + CODE[7:]
        self.refuse('Fresh after acceptance failed', home=self.home(('_caller', code, CALLER[2])))

    def test_changed_target(self):
        """The same bytes with a call to another function of the module."""
        self.refuse('Fresh after acceptance failed',
                    home=self.home(('_caller', CODE, [(1, '_stay', 20), (6, '_cell', 6)]), externals=[('_stay', 0x20)]))

    def test_changed_instruction(self):
        self.refuse('Preservation failed.*m.caller', home=self.home(('_caller', CODE[:-1] + b'\xcc', CALLER[2])))

    def test_moved_relocation(self):
        code = b'\x90' + CODE[:-1]
        self.refuse('m.caller', home=self.home(('_caller', code, [(2, '_new_callee', 20), (7, '_cell', 6)])))

    def test_two_providers_in_the_old_unit(self):
        text = b'void old_callee(void) {}\n/* forgotten copy */\nvoid stay(void) {}\n'
        self.fx.object(text, [('_old_callee', RET, []), ('_stay', RET, [])], [])
        self.refuse('Two providers', callee=text)

    def test_two_providers_in_the_selection(self):
        """A third selected unit defines the new name as well."""
        text = b'void new_callee(void) {}\nint other(void) { return owner[0]; }\n'
        self.fx.object(text, [('_new_callee', RET, []), ('_other', b'\x90\x90\xa1\0\0\0\0\xc3' + b'\x90' * 8, [(3, '_owner', 6)])],
                       [('_owner', 0)])
        self.fx.write('src/other.c', text)
        row = next(r for r in self.fx.state['functions'] if r['id'] == 'm.other')
        row['proof'].update(source_sha256=sha(text), context_sha256={'src/other.c': sha(text)})
        self.save_state()
        self.refuse('must have one provider')
        self.run_apply(self.fx.move_plan(config=dict(omit_functions={'src/other.c': [dict(function='new_callee')]})))

    def test_no_provider_in_the_selection(self):
        self.refuse('must have one provider', config=dict(omit_functions={'src/home.c': [dict(function='new_callee')]}))

    def test_a_caller_left_behind(self):
        """An unaccepted row of the module still calls the old name."""
        text = b'int late(void) { old_callee(); }\n'
        self.fx.write('src/late.c', text)
        self.fx.object(text, [('_late', b'\xe8\0\0\0\0\xc3' + b'\x90' * 10, [(1, '_old_callee', 20)])], [('_old_callee', 0x20)])
        self.fx.state['functions'].append(self.fx.row('m.late', '_late', 'src/late.c', 'RECONSTRUCTED', 0x3000))
        self.save_state()
        self.refuse('A caller still refers to the old name: m.late')

    def test_an_undeclared_reference_rename(self):
        self.refuse('Fresh after acceptance failed', renames={})

    def test_a_wrong_declared_rename(self):
        """The unit defines another name than the review says."""
        plan = self.fx.move_plan()
        review = json.loads((self.root / 'evidence/moves.json').read_bytes())
        review['moves']['m.callee']['to_symbol'] = '_wrong_callee'
        self.fx.declare(plan, 'evidence/moves.json', **review)
        self.refuse('callee', plan=plan)

    def test_a_rename_onto_a_taken_name(self):
        plan = self.fx.move_plan()
        review = json.loads((self.root / 'evidence/moves.json').read_bytes())
        review['moves']['m.callee']['to_symbol'] = '_stay'
        self.fx.declare(plan, 'evidence/moves.json', **review)
        self.refuse('same symbol|maps to two', plan=plan)

    def test_wrong_origin_unknown_row_and_other_statuses(self):
        good = dict(from_source='src/callee.c', to_source='src/home.c', from_symbol='_old_callee', to_symbol='_new_callee')
        for message, moves in (
                ('as the ledger records it', {'m.callee': dict(good, from_source='src/home.c', to_source='src/callee.c')}),
                ('as the ledger records it', {'m.callee': dict(good, from_symbol='_stay')}),
                ('Unknown moved row', {'m.nobody': good}),
                ('Invalid row move', {'m.callee': dict(good, to_source='src/callee.c')}),
                ('Invalid row move', {'m.callee': dict(good, rva='0x1000')}),
                ('C or C\\+\\+ units', {'m.callee': dict(good, to_source='src/home.h')})):
            with self.subTest(message=message, moves=moves):
                self.refuse(message, moves=moves)
        for change, message in ((dict(status='LINKED_MATCH'), 'Linked or retained'),
                                (dict(prior_raw_proof={'x': 1}), 'Linked or retained')):
            state = copy.deepcopy(self.fx.state)
            next(r for r in state['functions'] if r['id'] == 'm.callee').update(change)
            moves = row_moves.load(self.fx.move_plan())
            with self.assertRaisesRegex(ValueError, message):
                moves.place(state)
        state = copy.deepcopy(self.fx.state)
        next(r for r in state['functions'] if r['id'] == 'm.callee')['proof']['unit_inventory_sha256'] = 'a' * 64
        with self.assertRaisesRegex(ValueError, 'complete old unit'):
            row_moves.load(self.fx.move_plan()).place(state)

    def test_another_profile_in_the_new_unit(self):
        state = copy.deepcopy(self.fx.state)
        next(r for r in state['functions'] if r['id'] == 'm.home')['flags'] = ['/Od']
        with self.assertRaisesRegex(ValueError, 'another profile'):
            row_moves.load(self.fx.move_plan()).place(state)

    def test_a_removed_file_that_is_still_named(self):
        self.fx.state['functions'].append(self.fx.row('m.pending', '_pending', 'src/caller.c', 'RECONSTRUCTED', 0x4000))
        self.save_state()
        self.refuse('A removed source is still named by m.pending')

    def test_a_removed_storage_owner(self):
        self.refuse('owns accepted storage|owner', removed=('src/caller.c', 'src/owner.c'))

    def test_a_removed_file_that_is_still_included(self):
        self.fx.write('src/part.h', b'/* part */\n')
        row = next(r for r in self.fx.state['functions'] if r['id'] == 'm.other')
        row['proof']['context_sha256']['src/part.h'] = sha(b'/* part */\n')
        self.save_state()
        self.refuse('still includes a removed file: m.other', removed=('src/caller.c', 'src/part.h'))

    def test_stale_pins(self):
        cases = []
        for key, name in (('sources', 'src/home.c'), ('companions', CONFIG)):
            plan = self.fx.move_plan()
            plan[key][name]['before_sha256'] = 'b' * 64
            cases.append(plan)
        plan = self.fx.move_plan()
        plan['removed_sources']['src/caller.c'] = 'b' * 64
        cases.append(plan)
        plan = self.fx.move_plan()
        plan['companions'][CONFIG]['candidate_sha256'] = 'b' * 64
        cases.append(plan)
        plan = self.fx.move_plan()
        plan['row_moves']['sha256'] = 'b' * 64
        cases.append(plan)
        plan = self.fx.move_plan()
        plan['state_sha256'] = 'b' * 64
        cases.append(plan)
        for index, plan in enumerate(cases):
            with self.subTest(index):
                self.refuse('.', plan=plan)

    def test_files_without_a_review_and_paths_outside_their_roots(self):
        plan = self.fx.move_plan()
        del plan['row_moves']
        self.refuse('need a reviewed row move', plan=plan)
        for name in ('evidence/parent.json', 'scripts/x.py', '../config/x.json', 'recovery.json', 'config/../src/home.c'):
            plan = self.fx.move_plan()
            plan['companions'][name] = dict(plan['companions'][CONFIG], before_sha256=None)
            with self.subTest(name):
                self.refuse('Not a canonical file', plan=plan)

    # ---- interruption

    def test_a_late_failure_restores_removed_created_and_companion_files(self):
        with base.patch.object(row_moves.Moves, 'verify', side_effect=RuntimeError('power')):
            self.refuse('power')

    def test_an_interrupted_transaction_is_recovered_from_its_journal(self):
        before = self.tree()
        real, seen = repin.recover_transaction, []
        with base.patch.object(row_moves.Moves, 'verify', side_effect=KeyboardInterrupt), \
                base.patch.object(repin, 'recover_transaction', seen.append):     # the process dies here
            with self.assertRaises(KeyboardInterrupt):
                self.run_apply(self.fx.move_plan())
        self.assertNotEqual(self.tree(), before)
        self.assertFalse((self.root / 'src/caller.c').exists())
        with self.assertRaisesRegex(ValueError, 'recover it before retrying'):
            repin.transaction({}, seen[0], None)
        real(seen[0])
        after = {n: d for n, d in self.tree().items() if n in before}
        self.assertEqual(after, before)
        self.assertEqual({n for n in self.tree() if n not in before and not n.startswith('evidence/')}, set())

    def test_recovery_refuses_a_concurrent_edit(self):
        seen = []
        with base.patch.object(row_moves.Moves, 'verify', side_effect=KeyboardInterrupt), \
                base.patch.object(repin, 'recover_transaction', seen.append):
            with self.assertRaises(KeyboardInterrupt):
                self.run_apply(self.fx.move_plan())
        self.fx.write('src/home.c', b'/* edited by someone */\n')
        with self.assertRaisesRegex(ValueError, 'Concurrent edit'):
            repin.recover_transaction(seen[0])
        self.assertEqual((self.root / 'src/home.c').read_bytes(), b'/* edited by someone */\n')


EXE = 'work/discs/pc_install/HERCULES.EXE'
EXE_CONFIG = 'config/pc/sources.json'


def selected(*sources, **extra):
    """A reviewed, partial list of host objects as config/pc/sources.json holds it."""
    return dict(schema=1, module='HERCULES.EXE', objects=[dict(source=s, flags=['/O2'], role='host') for s in sources],
                functions=[], **extra)


class ExeRowMoveTests(RowMoveTests):
    """Every case above again for rows of HERCULES.EXE, whose selection is config/pc/sources.json: a partial list of
    objects, completed by the units of the module's rows. The moves refused above must stay refused there."""

    def setUp(self):
        self.outer = [base.patch.object(base, 'T', EXE), base.patch.dict(globals(), CONFIG=EXE_CONFIG)]
        for p in self.outer:
            p.start()
        real = MoveFixture.move_plan

        def move_plan(fx, config=None, **options):
            if config and 'objects' not in config:      # the omission lists of another kind of selection
                config = dict(selected('src/home.c'), **config)
            return real(fx, config=config or selected('src/home.c', 'src/callee.c', notes='after'), **options)
        (Path(__file__).resolve().parents[1] / 'work').mkdir(exist_ok=True)
        self.outer.append(base.patch.object(MoveFixture, 'move_plan', move_plan))
        self.outer[-1].start()
        init = MoveFixture.__init__

        def with_folder(fx, root):
            (root / 'config/pc').mkdir(parents=True)
            init(fx, root)
        self.outer.append(base.patch.object(MoveFixture, '__init__', with_folder))
        self.outer[-1].start()
        super().setUp()

    def tearDown(self):
        super().tearDown()
        for p in reversed(self.outer):
            p.stop()

    def test_the_receipt_covers_the_exe_selection(self):
        receipt = self.run_apply(self.fx.move_plan())
        selection = receipt['row_moves']['selections']['HERCULES.EXE']
        self.assertEqual(selection, dict(rows=2, config_sha256=sha((self.root / EXE_CONFIG).read_bytes())))
        self.assertEqual({r['target'] for r in self.rows().values()}, {EXE})

    def test_a_raw_row_whose_bytes_change_is_refused(self):
        """A raw proof is made again in the new unit: complete equality there, not a carried-over result."""
        text = HOME_AFTER + b'/* other callee */\n'
        self.fx.object(text, [('_home', RET, []), ('_new_callee', b'\x90\xc3' + b'\x90' * 14, []), CALLER], [('_cell', 0)])
        self.refuse('Preservation failed.*m.callee', home=text)

    def test_a_raw_row_that_gains_a_reference_is_refused(self):
        text = HOME_AFTER + b'/* callee with a call */\n'
        self.fx.object(text, [('_home', RET, []), ('_new_callee', b'\xe8\0\0\0\0\xc3' + b'\x90' * 10, [(1, '_home', 20)]), CALLER],
                       [('_cell', 0)])
        self.refuse('m.callee', home=text)

    def test_an_object_of_the_list_that_no_row_names_is_a_provider_too(self):
        text = b'void new_callee(void) {}\n'
        self.fx.object(text, [('_new_callee', RET, [])], [])
        self.fx.write('src/cells.c', text)
        self.refuse('must have one provider', config=selected('src/home.c', 'src/callee.c', 'src/cells.c'))

    def test_a_row_unit_missing_from_the_list_is_a_provider_too(self):
        """The list is partial: it may omit the new unit, but not hide a second provider."""
        self.run_apply(self.fx.move_plan(config=selected('src/callee.c')))
        self.assertEqual(self.rows()['m.callee']['source'], 'src/home.c')

    def test_a_list_that_still_names_a_removed_file(self):
        self.refuse('names a missing file: src/caller.c', config=selected('src/home.c', 'src/callee.c', 'src/caller.c'))

    def test_a_list_with_one_object_twice(self):
        self.refuse('names one object twice', config=selected('src/home.c', 'src/home.c', 'src/callee.c'))


if __name__ == '__main__':
    unittest.main()
