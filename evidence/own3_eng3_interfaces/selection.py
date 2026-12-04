import sys,json,hashlib,subprocess,os,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import match
from coff import COFF
from eng3_behavioral import project
from binding_rename import expected_contribution
OUT=ROOT/'work/own3'
os.environ['HERCULES_COMPILE_METRICS_DIR']=str(OUT/'compiler_events')
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(x,indent=2)+'\n').encode())
aliases={'g_2d320':('g_eng3_actor_42540',0x42540),'g_normal_actor_pool':('g_eng3_actor_42540',0x42540),'g_configuration_dword_71370':('g_eng3_game_40b8c',0x40b8c),'g_dispatch_frame_current_71ec4':('g_eng3_frame_41448',0x41448)}
before=json.loads(subprocess.check_output(['git','show','HEAD:config/eng3/sources.json'],cwd=ROOT))
after=json.loads(json.dumps(before))
for name,(provider,rva) in aliases.items():
 after['symbol_aliases'][name]=dict(provider=provider,native_rva=hex(rva),evidence='evidence/own3_eng3_interfaces/owners.json: complete native pointer cell; existing source owner reused; distinct pointee obligations remain provisional.')
units=[]
for u in before['objects']:
 src=ROOT/u['source'];text=src.read_text()
 if project(text,u['source'],before)!=project(text,u['source'],after):units.append(u)
print('affected selection units',len(units),flush=True)
changes={'_'+k:('_'+v[0],0) for k,v in aliases.items()}
receipts=[]
with tempfile.TemporaryDirectory(dir=OUT,prefix='selection-') as td:
 for u in units:
  src=ROOT/u['source'];snap=[]
  for tag,sel in [('before',before),('after',after)]:
   inp=Path(td)/(tag+src.name);inp.write_bytes(project(src.read_text(),u['source'],sel).encode())
   obj,cmd=match.compile_source(inp,[*u['flags'],'/I'+str(src.parent)])
   coff=COFF(obj)
   snap.append([dict(size=s['size'],flags=s['flags'],data=s['data'],relocations=s['relocations']) for s in coff.sections if s['name']!='.drectve'])
  assert len(snap[0])==len(snap[1])
  for old,new in zip(*snap):
   exp=expected_contribution(old,changes,{})
   assert exp['sha256']==sha(new['data']) and exp['relocations']==new['relocations'],u['source']
  receipts.append(dict(source=u['source'],flags=u['flags'],source_sha256=sha(src.read_bytes()),sections=len(snap[0]),instruction_and_data_bytes_identical=True,relocations='Exactly four reviewed zero-addend spelling substitutions; physical target RVAs unchanged'))
  print('protected',u['source'],flush=True)
dump(OUT/'selection_protection.json',dict(compiler_calls=2*len(units),units=receipts,aliases={k:dict(provider=v[0],rva=hex(v[1])) for k,v in aliases.items()}))
dump(OUT/'sources_after.json',after)
plan=json.loads((ROOT/'config/eng3/link_plan.json').read_bytes())
dump(OUT/'plan_before.json',plan)
plan['objects']=after['objects']
dump(OUT/'link_plan_after.json',plan)
# Verify current accepted canonical contributions in every adapted unit.
rows=json.loads((ROOT/'recovery.json').read_bytes())['functions']
affected={u['source'] for u in units}
accepted=[r for r in rows if r['source'] in affected and r['status'] in match.ACCEPTED]
print('fresh accepted verification',len(accepted),flush=True)
result=match.verify_rows(accepted)
dump(OUT/'accepted_protection.json',result)
print('accepted protection complete',len(accepted),flush=True)
