import sys,json,re,hashlib,tempfile,os,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import differential as df
from refinery_forms import function_text
from pe import PE
OUT=ROOT/'work/own3';os.environ['HERCULES_COMPILE_METRICS_DIR']=str(OUT/'compiler_events')
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(x,indent=2)+'\n').encode())
pe=PE(ROOT/'assets/pc/HERCULES/ENG3.DLL');base=pe.image_base
rows=json.loads((OUT/'clients.json').read_bytes())
selection=json.loads((ROOT/'config/eng3/sources.json').read_bytes())
allrows=json.loads((ROOT/'recovery.json').read_bytes())['functions']
symbol_rvas={x['symbol']:int(x['rva'],0) for x in selection['native_providers']}
for x in allrows:
 if x['target'].endswith('ENG3.DLL'):
  for k,v in x.get('link_symbols',{}).items():symbol_rvas.setdefault(k,int(v,0))
data_symbols={x['symbol']:int(x['rva'],0) for x in json.loads((ROOT/'config/eng3/section_image.json').read_bytes())['data_symbols']}
binding_inputs={}
for path in sorted({r.get('proof',{}).get('bindings_path') for r in allrows if r['target'].endswith('ENG3.DLL') and r.get('proof',{}).get('bindings_path')}):
 doc=json.loads((ROOT/path).read_bytes());binding_inputs[path]=hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
 for f in doc.get('functions',{}).values():
  for name,record in f.get('symbols',{}).items():
   if isinstance(record,dict) and 'rva' in record:
    at=record['rva'];symbol_rvas.setdefault(name,int(at,0) if isinstance(at,str) else at)
# Shared symbol spellings carry the per-row ENG3 map, never ENG1 coordinates.
ARENA=0x50010000;CTX=0x50020000;FRAME=0x50030000;PRIM=0x50040000;HOOKS=0x51000000;TABLE=0x50050000;SINE=0x50060000
regions=[dict(name='actor',va=ARENA,size=0x134*16,kind='buffer',initial={'fill':0},writable=True),dict(name='context',va=CTX,size=0x2000,kind='buffer',initial={'fill':0},writable=True,writes=[[0,'u8',2]]),dict(name='frame_pair',va=FRAME,size=0x4110,kind='buffer',initial={'fill':0},writable=True),dict(name='primitive',va=PRIM,size=0x4000,kind='buffer',initial={'fill':0},writable=True),dict(name='callbacks',va=TABLE,size=0x1000,kind='buffer',initial={'fill':0},writable=False,writes=[[i,'u32',HOOKS] for i in range(0,0x1000,4)]),dict(name='sine',va=SINE,size=0x2000,kind='buffer',initial={'fill':0},writable=False)]
for s in pe.sections:
 if s['name'] in ['.data','.rdata']:
  rr=dict(name=s['name'][1:],rva=hex(s['virtual_address']),size=s['virtual_size'],kind='global',initial={'pe_rva':hex(s['virtual_address'])},writable=s['name']=='.data',writes=[])
  if s['name']=='.data':
   # Independently measured pointer cells. Fixture allocations do not assert native capacities.
   for at,v in [(0x42540,ARENA),(0x41d54,ARENA),(0x41c64,ARENA),(0x431d4,ARENA),(0x43174,ARENA),(0x431c0,ARENA),(0x407a4,CTX),(0x407b4,SINE),(0x41448,FRAME),(0x4144c,FRAME),(0x43164,PRIM),(0x405c4,PRIM),(0x40b8c,TABLE)]:
    rr['writes'].append([at-s['virtual_address'],'u32',v])
  regions.append(rr)

def signature(name,text):
 # Parameter types are read from the canonical local prototype/definition.
 pats=list(re.finditer(r'\b'+re.escape(name)+r'\s*\(((?:[^()]|\([^()]*\))*)\)\s*(?:;|\{)',text))
 for m in pats:
  prefix=text[max(0,text.rfind('\n',0,m.start())):m.start()]
  if not re.search(r'\b(void|int|long|short|char|Actor|u32|u16|u8|unsigned|signed|static|extern|__cdecl)\b',prefix):continue
  p=m[1].strip()
  if not p or p=='void':return []
  if '...' in p:return None
  return [('u16' if re.search(r'\b(short|u16)\b',a) else 'u8' if re.search(r'\b(char|u8)\b',a) else 'u32') if '*' not in a else 'u32' for a in re.split(r',\s*(?![^()]*\))',p)]
 return None

def make(r):
 text=(ROOT/r['source']).read_text();body=function_text(text,r['symbol'][1:])
 spec=dict(schema=1,family=r['id'],scope='Finite synthetic initialized pointer-cell/actor/frame observation. All callees are explicit recording boundaries; no dependency closure, full pointee ownership or original host execution claim.',functions=[r['id']],regions=json.loads(json.dumps(regions)),bindings={},recording_hooks={},cases=[],random_cases=[],instruction_limit=30000)
 entryargs=signature(r['symbol'][1:],text)
 if entryargs is None:raise ValueError('Entry ABI needs manual recovery')
 args=[ARENA]+[0]*(len(entryargs)-1) if entryargs else []
 if int(r['rva'],0)==0x72a0:args=[12,34,8,9,10,11,0]
 spec['cases']=[dict(name=r['id']+'/initialized',entry=r['id'],args=args,returns=[],pop=0,writes={})]
 # Region bindings come from the row's original map and existing native source inventory.
 mappings={**data_symbols,**symbol_rvas,**{k:int(v,0) for k,v in r.get('link_symbols',{}).items()}}
 for name,at in mappings.items():
  if any(s['virtual_address']<=at<s['virtual_address']+s['virtual_size'] and not s['characteristics']&0x20000000 for s in pe.sections):spec['bindings'][name]=hex(base+at)
 # Only symbol names used lexically in the selected function need call policies.
 for name,at in mappings.items():
  if name==r['symbol'] or not re.search(r'\b'+re.escape(name[1:])+r'\b',text):continue
  if any(s['characteristics']&0x20000000 and s['virtual_address']<=at<s['virtual_address']+s['virtual_size'] for s in pe.sections):
   if int(r['rva'],0)<=at<int(r['rva'],0)+r['size']:continue
   params=signature(name[1:],text)
   if params is None:
    if re.search(r'\b'+re.escape(name[1:])+r'\b',body):raise ValueError('Callee ABI not locally declared: '+name)
    continue
   key=hex(at)
   found=next((v for v in spec['recording_hooks'].values() if v['rva']==key),None)
   if found:found['symbols'].append(name);continue
   spec['recording_hooks'][name[1:]]=dict(rva=key,symbols=[name],args=params,observe=['actor','context','frame_pair','primitive','data'],observe_sha256=True,default={'eax':0,'ecx':0xdeadbeef,'edx':0xcafef00d},domain='Recorded local canonical prototype; original call target from existing ENG3 map. Synthetic return zero, volatile-register poison.')
 spec['recording_hooks']['kind_callback']=dict(va=hex(HOOKS),symbols=[],args=['u32'],observe=['actor','context','frame_pair','primitive','data'],observe_sha256=True,default={'eax':0,'ecx':0xdeadbeef,'edx':0xcafef00d},domain='One actor argument to original per-kind 12-byte record callback; all test table entries use this recording boundary.')
 # Purposeful small state domains: scalar writes, live loops, ordering buckets and callback record reads.
 at=int(r['rva'],0);data_start=next(s['virtual_address'] for s in pe.sections if s['name']=='.data')
 def case(tag,writes=None,argv=None):
  spec['cases'].append(dict(name=r['id']+'/'+tag,entry=r['id'],args=args if argv is None else argv,returns=[],pop=0,writes=writes or {}))
 if at==0x19b0:
  spec['regions'].append(dict(name='start',va=0x50070000,size=24,initial={'fill':0},writable=True,writes=[[16,'u16',123],[18,'u16',234],[20,'u16',3],[22,'u16',4]]))
  case('callback-kind4',{'data':[[0x38528+2*24+12-data_start,'u32',0x50070000]]})
 if at==0x16f30:
  for st in [1,2,3,4]:case('state'+str(st),{'data':[[0x41d50-data_start,'u32',st],[0x3fafc-data_start,'u16',1]]})
 if at==0x19d40:
  for held in [0x10,0x40,0x80,0x20,0x1000,0x4000]:case('held'+hex(held),{'context':[[0x5c,'u16',held]]})
 if at==0x1a180:
  for rising,velocity,accel in [(1,0x100,0x200),(1,0x300,0x100),(0,0x100,0x200)]:
   case(f'velocity-{rising}-{velocity}',{'actor':[[0x95,'u8',rising],[0xb8,'u32',velocity],[0xc4,'u32',accel],[0xc0,'u32',accel],[0xbc,'u32',0x400]]})
 if at==0x1a290:
  case('press-prev',{'data':[[0x3805c-data_start,'u32',1],[0x431e4-data_start,'u32',0]],'context':[[0x5e,'u16',1]]})
  case('press-next',{'data':[[0x38060-data_start,'u32',2],[0x431e4-data_start,'u32',3]],'context':[[0x5e,'u16',2]]})
 if at==0x72a0:
  case('bucket1',argv=[-1,2,8,9,10,11,1]);case('bucket7',argv=[12,34,8,9,10,11,7])
 if at in [0x259e0,0x13860]:
  for st in [2,4,8]:case('state'+str(st),{'actor':[[0x2a,'u16',st]]})
 # Never bind code through the data map. Original section bytes are fixture providers only.
 return spec

results=[]
for r in rows:
 started=time.monotonic();at=r['rva'][2:];path=OUT/'fixtures4'/f'{at}.json';receipt=OUT/'results4'/f'{at}.json'
 if at not in ['13860','259e0']:continue
 if receipt.exists():continue
 try:
  spec=make(r);dump(path,spec)
  source=ROOT/r['source'];text=source.read_text();original_entry=function_text(text,r['symbol'][1:])
  # Freeze the exact entry body and turn known sibling definitions into declarations,
  # so both compilers meet the same explicit recording boundaries (no inline copies).
  for name in sorted({k[1:] for k in symbol_rvas if k.startswith('_')} - {r['symbol'][1:]},key=len,reverse=True):
   try:
    body=function_text(text,name)
   except ValueError:continue
   if '{' in body:text=text.replace(body,body[:body.index('{')].rstrip()+';')
  assert function_text(text,r['symbol'][1:])==original_entry
  override=OUT/'fixture_src'/at/source.name;override.parent.mkdir(parents=True,exist_ok=True);override.write_bytes(text.encode())
  with tempfile.TemporaryDirectory(dir=OUT,prefix='fixture-') as td:
   result=df.run(r['id'],path,Path(td),Path('D:/Prog/hercules_recon'),'both',[r['source']+'='+str(override)])
  dump(receipt,result)
  modes={k:dict(passed=v['passed'],cases=v['cases_run'],error=v.get('error'),first=v['first_divergence']) for k,v in result['compilers'].items()}
  print(r['id'],json.dumps(modes),flush=True)
 except Exception as e:
  dump(receipt,dict(id=r['id'],preparation_error=str(e),compiler_calls=0));print(r['id'],'PREP',str(e),flush=True)
 assert time.monotonic()-started<300,'Single fixture exceeded five-minute cap'
