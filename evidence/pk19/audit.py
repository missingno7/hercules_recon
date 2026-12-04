import os,sys,json,hashlib,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]; L=R/'work/pk19'
sys.path.insert(0,str(R/'scripts'))
import funcdiff,match
from coff import COFF
from pe import PE
from title_behavioral import context_files
os.environ['HERCULES_COMPILE_METRICS_DIR']='work/pk19/compiler_events'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
dump=lambda p,v:Path(p).write_text(json.dumps(v,indent=2)+'\n')
p=json.loads(Path(__file__).with_name('packet.json').read_bytes()); state=json.loads((R/'recovery.json').read_bytes()); rows={x['id']:x for x in state['functions']}
config=json.loads((R/'config/eng1/sources.json').read_bytes())
groups={}
for f in p['functions']:
 if not f['work_kind'].startswith('source') and f['implementation']!='partial':continue
 recipe=p['recipe_by_function'][f['id']]
 if f['id'] in rows:row=dict(rows[f['id']])
 else:
  cf=next(x for x in config['functions'] if int(x['rva'],0)==int(f['rva'],0))
  row=dict(f,source=recipe['source'],symbol=cf['symbol'],flags=recipe['flags'],target='assets/pc/HERCULES/ENG1.DLL',target_sha256=config['target_sha256'],status='CONFIG_ONLY')
 groups.setdefault((row['source'],tuple(row['flags'])),[]).append(row)
allrows=[]; builds=[]
for (source,flags),members in groups.items():
 print('compile',source,flush=True)
 try:
  obj,cmd=match.compile_source(R/source,list(flags))
  rec=dict(source=source,flags=flags,object=str(obj),command=cmd,source_sha256=sha(R/source),object_sha256=sha(obj),inputs={str(q.relative_to(R)):sha(q) for q in context_files(R/source)})
  builds.append(rec)
  for row in members:
   target=R/row['target']
   if not target.is_file() and row['target'].startswith('work/discs'):target=Path('D:/Prog/hercules_recon')/row['target']
   row['target']=str(target)
   d=funcdiff._classify_row(row,{'path':obj},state,keep_listing=True)
   d['raw']=match.compare(obj,row['symbol'],target,int(row['rva'],0),row['size'])
   dump(L/(row['id'].replace(':','_')+'.json'),d)
   allrows.append({k:d[k] for k in ['id','source','symbol','rva','family','classes','raw','native_size','compiled_size'] if k in d})
   print(row['id'],d['family'],d['raw']['exact'],flush=True)
 except Exception as e:
  builds.append(dict(source=source,error=str(e)))
  print(type(e).__name__,str(e),flush=True)
dump(L/'diagnostics.json',dict(base=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),builds=builds,functions=allrows))
