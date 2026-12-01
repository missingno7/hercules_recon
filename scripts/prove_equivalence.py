"""Fail-closed symbolic equivalence of bounded i386 leaves.

Reads original bytes and freshly compiled canonical /Gy contributions. Relocations
are resolved in operand expressions, never by rewriting bytes. This is a semantic
certificate for the selected compiler profile, not a C language/UB or matching proof.
"""
from __future__ import annotations
import argparse, copy, hashlib, json, pathlib, struct, sys, time, os, subprocess, uuid
from functools import reduce
HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent/'recovery.json').is_file())
sys.path[:0] = [str(ROOT/'scripts'), 'C:/tools/z3-solver-5.4.1.0']
import env
import capstone as cs
from capstone.x86_const import X86_OP_REG, X86_OP_IMM, X86_OP_MEM
import z3 as z
from coff import COFF
import pefile
SP=0x70008000
REGS=['eax','ebx','ecx','edx','esi','edi','ebp','esp']
NV=['ebx','esi','edi','ebp']
ALIAS={}
for full,word,lo,hi in [('eax','ax','al','ah'),('ebx','bx','bl','bh'),('ecx','cx','cl','ch'),('edx','dx','dl','dh')]:
    for name,bits,shift in [(full,32,0),(word,16,0),(lo,8,0),(hi,8,8)]: ALIAS[name]=(full,bits,shift)
for full,word in [('esi','si'),('edi','di'),('ebp','bp'),('esp','sp')]:
    ALIAS[full]=(full,32,0); ALIAS[word]=(full,16,0)
def sha(b):return hashlib.sha256(b).hexdigest()
def bv(x,n=32):return z.BitVecVal(x%(1<<n),n)
def simp(x):return z.simplify(x,bv_sort_ac=True)
def width(x,n):
    return x if x.size()==n else z.Extract(n-1,0,x) if x.size()>n else z.ZeroExt(n-x.size(),x)
def unsigned_interval(v):
    """Sound conservative interval; wraparound falls back to the full range."""
    n=v.size();top=(1<<n)-1
    if z.is_bv_value(v):return (v.as_long(),v.as_long())
    k=v.decl().kind();args=v.children()
    if k==z.Z3_OP_CONCAT:
        lo=hi=0
        for a in args:
            l,h=unsigned_interval(a);lo=(lo<<a.size())+l;hi=(hi<<a.size())+h
        return lo,hi
    if k==z.Z3_OP_ZERO_EXT:return unsigned_interval(args[0])
    if k==z.Z3_OP_BAND:
        constants=[a.as_long() for a in args if z.is_bv_value(a)]
        if constants:return 0,min(constants)
    if k in [z.Z3_OP_BADD,z.Z3_OP_BMUL]:
        lo=hi=0 if k==z.Z3_OP_BADD else 1
        for a in args:
            l,h=unsigned_interval(a)
            if k==z.Z3_OP_BADD:lo+=l;hi+=h
            else:lo*=l;hi*=h
        if hi<=top:return lo,hi
    return 0,top

def select_byte(mem,addr):
    low,high=unsigned_interval(addr)
    while z.is_store(mem):
        location=mem.arg(1);lo,hi=unsigned_interval(location)
        if high<lo or hi<low:mem=mem.arg(0)
        else:break
    return simp(z.Select(mem,addr))

def load(mem,addr,bits):
    addr=width(addr,32)
    parts=[select_byte(mem,simp(addr+bv(i))) for i in reversed(range(bits//8))]
    return simp(parts[0] if len(parts)==1 else z.Concat(*parts))
def store(mem,addr,value,bits):
    for i in range(bits//8):mem=z.Store(mem,simp(addr+bv(i)),z.Extract(i*8+7,i*8,width(value,bits)))
    return simp(mem)
def check(formula,timeout=30000):
    s=z.Solver();s.set(timeout=timeout);s.add(formula);r=s.check()
    return str(r),s
class Unsupported(Exception):pass
class Program:
    def __init__(self,data,base,relocs=(),bindings=None):
        c=cs.Cs(cs.CS_ARCH_X86,cs.CS_MODE_32);c.detail=True
        self.ins={i.address:i for i in c.disasm(data,base)};self.base=base;self.end=base+len(data)
        self.relocs={r['offset']:r for r in relocs};self.bindings=bindings or {}
        self.used=set()
        if len(self.relocs)!=len(relocs):raise Unsupported('duplicate relocation site')
        fields={i.address-base+off for i in self.ins.values() for off,size in [(i.imm_offset,i.imm_size),(i.disp_offset,i.disp_size)] if size==4}
        if set(self.relocs)-fields:raise Unsupported('relocation outside a complete decoded dword field')
    def constant(self,ins,value,kind):
        off=ins.imm_offset if kind=='imm' else ins.disp_offset
        r=self.relocs.get(ins.address-self.base+off)
        if r:
            if r['type']!=6 or r['symbol'] not in self.bindings:raise Unsupported('unbound/non-DIR32 relocation '+str(r))
            value+=self.bindings[r['symbol']];self.used.add(ins.address-self.base+off)
        return value
class State:
    def __init__(self,mem,regs,path=z.BoolVal(True)):
        self.mem=mem;self.regs=regs.copy();self.path=path
        self.flags={k:z.Bool(k+'_initial') for k in ['cf','zf','sf','of','pf']}
        self.steps=0;self.trace=[];self.reads=[];self.writes=[];self.undefined_flags=set()
    def clone(self):
        t=copy.copy(self);t.regs=self.regs.copy();t.flags=self.flags.copy();t.undefined_flags=self.undefined_flags.copy();t.trace=self.trace.copy();t.reads=self.reads.copy();t.writes=self.writes.copy();return t
    def reg(self,name):
        r,n,b=ALIAS[name];v=self.regs[r];return v if n==32 else simp(z.Extract(b+n-1,b,v))
    def setreg(self,name,v):
        r,n,b=ALIAS[name];v=width(v,n)
        if n==32:self.regs[r]=simp(v)
        else:
            pieces=[]
            if b+n<32:pieces.append(z.Extract(31,b+n,self.regs[r]))
            pieces.append(v)
            if b:pieces.append(z.Extract(b-1,0,self.regs[r]))
            self.regs[r]=simp(z.Concat(*pieces))
    def address(self,p,i,o):
        m=o.mem
        if m.segment:raise Unsupported('segment override')
        v=bv(p.constant(i,m.disp,'disp'))
        if m.base:v+=width(self.reg(i.reg_name(m.base)),32)
        if m.index:v+=width(self.reg(i.reg_name(m.index)),32)*bv(m.scale)
        return simp(v)
    def read(self,p,i,o):
        n=o.size*8
        if o.type==X86_OP_REG:return self.reg(i.reg_name(o.reg))
        if o.type==X86_OP_IMM:return bv(p.constant(i,o.imm,'imm'),n)
        if o.type==X86_OP_MEM:
            a=self.address(p,i,o);self.reads.append((a,n));return load(self.mem,a,n)
        raise Unsupported('operand')
    def write(self,p,i,o,v):
        if o.type==X86_OP_REG:self.setreg(i.reg_name(o.reg),v)
        elif o.type==X86_OP_MEM:
            a=self.address(p,i,o);self.writes.append((a,o.size*8));self.mem=store(self.mem,a,v,o.size*8)
        else:raise Unsupported('destination')
    def logicflags(self,r):
        self.undefined_flags=set();n=r.size();self.flags.update(cf=z.BoolVal(False),of=z.BoolVal(False),zf=r==bv(0,n),sf=z.Extract(n-1,n-1,r)==bv(1,1))
        self.flags['pf']=z.Not(reduce(z.Xor,[z.Extract(b,b,r)==bv(1,1) for b in range(8)]))
    def arithflags(self,a,b,r,sub=False):
        self.logicflags(r);n=r.size();sa=z.Extract(n-1,n-1,a);sb=z.Extract(n-1,n-1,b);sr=z.Extract(n-1,n-1,r)
        self.flags['cf']=z.ULT(a,b) if sub else z.ULT(r,a)
        self.flags['of']=z.And(sa!=sb,sr!=sa) if sub else z.And(sa==sb,sr!=sa)
    def cond(self,k):
        needs=({'e','z','ne','nz'},{'l','nge','ge','nl'},{'le','ng','g','nle'},{'b','c','nae','ae','nb','nc'},{'be','na','a','nbe'},{'s','ns'},{'o','no'},{'p','np'})
        flags=({'zf'},{'sf','of'},{'zf','sf','of'},{'cf'},{'cf','zf'},{'sf'},{'of'},{'pf'})
        for names,required in zip(needs,flags):
            if k in names and self.undefined_flags & required:raise Unsupported('branch consumes undefined flags')
        f=self.flags;eq=f['zf'];lt=f['sf']!=f['of'];cf=f['cf']
        cc={'e':eq,'z':eq,'ne':z.Not(eq),'nz':z.Not(eq),'l':lt,'nge':lt,'ge':z.Not(lt),'nl':z.Not(lt),'le':z.Or(eq,lt),'ng':z.Or(eq,lt),'g':z.And(z.Not(eq),z.Not(lt)),'nle':z.And(z.Not(eq),z.Not(lt)),'b':cf,'c':cf,'nae':cf,'ae':z.Not(cf),'nb':z.Not(cf),'nc':z.Not(cf),'be':z.Or(cf,eq),'na':z.Or(cf,eq),'a':z.And(z.Not(cf),z.Not(eq)),'nbe':z.And(z.Not(cf),z.Not(eq)),'s':f['sf'],'ns':z.Not(f['sf']),'o':f['of'],'no':z.Not(f['of']),'p':f['pf'],'np':z.Not(f['pf'])}
        if k not in cc:raise Unsupported('condition '+k)
        return simp(cc[k])
def execute(p,initial,max_steps=500,max_paths=128):
    todo=[(p.base,initial)];done=[]
    while todo:
        pc,s=todo.pop()
        while True:
            if s.steps>=max_steps:raise Unsupported('step bound reached')
            if pc not in p.ins:raise Unsupported('control left decoded contribution '+hex(pc))
            i=p.ins[pc];m=i.mnemonic;ops=i.operands;nextpc=pc+i.size
            s.steps+=1;s.trace.append(i.address-p.base)
            if m in ['nop']:pass
            elif m=='ret':
                dest=load(s.mem,s.regs['esp'],32)
                s.regs['esp']=simp(s.regs['esp']+bv(4+(ops[0].imm if ops else 0)))
                s.return_pc=dest;done.append(s);break
            elif m=='push':
                v=s.read(p,i,ops[0]);s.regs['esp']=simp(s.regs['esp']-bv(4));s.mem=store(s.mem,s.regs['esp'],v,32)
            elif m=='pop':
                v=load(s.mem,s.regs['esp'],32);s.regs['esp']=simp(s.regs['esp']+bv(4));s.write(p,i,ops[0],v)
            elif m=='leave':
                s.regs['esp']=s.regs['ebp'];s.regs['ebp']=load(s.mem,s.regs['esp'],32);s.regs['esp']=simp(s.regs['esp']+bv(4))
            elif m in ['mov','movsx','movzx']:
                v=s.read(p,i,ops[1]);n=ops[0].size*8
                if m=='movsx':v=z.SignExt(n-v.size(),v)
                else:v=width(v,n)
                s.write(p,i,ops[0],v)
            elif m=='lea':s.write(p,i,ops[0],s.address(p,i,ops[1]))
            elif m in ['and','or','xor','add','sub','cmp','test']:
                a=s.read(p,i,ops[0]);b=width(s.read(p,i,ops[1]),a.size())
                r=simp({'and':lambda:a&b,'test':lambda:a&b,'or':lambda:a|b,'xor':lambda:a^b,'add':lambda:a+b,'sub':lambda:a-b,'cmp':lambda:a-b}[m]())
                if m in ['add','sub','cmp']:s.arithflags(a,b,r,m!='add')
                else:s.logicflags(r)
                if m not in ['cmp','test']:s.write(p,i,ops[0],r)
            elif m in ['inc','dec','neg','not']:
                a=s.read(p,i,ops[0]);r=simp({'inc':lambda:a+1,'dec':lambda:a-1,'neg':lambda:-a,'not':lambda:~a}[m]())
                if m in ['inc','dec']:
                    cf=s.flags['cf'];undefined_cf='cf' in s.undefined_flags;s.arithflags(a,bv(1,a.size()),r,m=='dec');s.flags['cf']=cf
                    if undefined_cf:s.undefined_flags.add('cf')
                elif m=='neg':s.arithflags(bv(0,a.size()),a,r,True)
                s.write(p,i,ops[0],r)
            elif m in ['shl','sal','shr','sar']:
                a=s.read(p,i,ops[0]);b=simp(width(s.read(p,i,ops[1]),a.size())&bv(31,a.size()))
                # Immediate counts only; flags modeled for nonzero counts, undefined OF at >1 fails if consumed.
                if not z.is_bv_value(b):raise Unsupported('symbolic shift count')
                n=b.as_long()
                if n:
                    r=simp(a<<n if m in ['shl','sal'] else z.LShR(a,n) if m=='shr' else a>>n)
                    if n>=a.size():raise Unsupported('undefined shift carry')
                    oldsign=z.Extract(a.size()-1,a.size()-1,a);s.logicflags(r)
                    s.flags['cf']=z.Extract(a.size()-n if m in ['shl','sal'] else n-1,a.size()-n if m in ['shl','sal'] else n-1,a)==bv(1,1)
                    s.flags['of']=(z.Xor(z.Extract(a.size()-1,a.size()-1,r)==bv(1,1),s.flags['cf']) if m in ['shl','sal'] else oldsign==bv(1,1) if m=='shr' else z.BoolVal(False)) if n==1 else z.Bool('undefined_of_'+str(pc))
                    if n!=1:s.undefined_flags.add('of')
                    s.write(p,i,ops[0],r)
            elif m=='imul' and len(ops) in [2,3]:
                a=s.read(p,i,ops[0] if len(ops)==2 else ops[1]);b=width(s.read(p,i,ops[-1]),a.size());wide=z.SignExt(a.size(),a)*z.SignExt(a.size(),b);r=width(wide,a.size());s.write(p,i,ops[0],r)
                overflow=wide!=z.SignExt(a.size(),r)
                s.flags={k:z.Bool('undefined_'+k+'_'+str(pc)) for k in s.flags};s.flags.update(cf=overflow,of=overflow);s.undefined_flags={'sf','zf','pf'}
            elif m=='cdq':s.regs['edx']=simp(s.regs['eax']>>31)
            elif m.startswith('set'):
                s.write(p,i,ops[0],z.If(s.cond(m[3:]),bv(1,8),bv(0,8)))
            elif m.startswith('j'):
                if len(ops)!=1 or ops[0].type!=X86_OP_IMM:raise Unsupported('indirect branch')
                dest=ops[0].imm
                if not p.base<=dest<p.end:raise Unsupported('external jump')
                if m=='jmp':pc=dest;continue
                condition=s.cond(m[1:]);branches=[]
                for pred,addr in [(condition,dest),(z.Not(condition),nextpc)]:
                    guard=simp(z.And(s.path,pred));result,_=check(guard)
                    if result=='unknown':raise Unsupported('branch feasibility unknown')
                    if result=='sat':
                        t=s.clone();t.path=guard;branches.append((addr,t))
                todo.extend(branches)
                if len(todo)+len(done)>max_paths:raise Unsupported('path bound reached')
                break
            else:raise Unsupported('instruction '+m+' '+i.op_str)
            pc=nextpc
    if set(p.relocs)-p.used:raise Unsupported('unreached relocation fields')
    return done

def make_initial(spec):
    mem=z.Array('input_memory',z.BitVecSort(32),z.BitVecSort(8))
    regs={r:z.BitVec('initial_'+r,32) for r in REGS};regs['esp']=bv(SP)
    mem=store(mem,bv(SP),bv(0x60000000),32);constraints=[];args=[]
    for j,a in enumerate(spec['args']):
        v=z.BitVec('arg_'+str(j),32)
        if isinstance(a,dict):
            if 'pointer' in a:
                if a.get('nullable'):constraints.append(z.Or(v==bv(0),v==bv(a['pointer'])))
                else:v=bv(a['pointer'])
            else:constraints.extend([z.UGE(v,bv(a['min'])),z.ULE(v,bv(a['max']))])
        args.append(v);mem=store(mem,bv(SP+4+4*j),v,32)
    for x in spec.get('fixed_memory',[]):mem=store(mem,bv(x['address']),bv(x['value'],x['bits']),x['bits'])
    path=simp(z.And(*constraints));return State(mem,regs,path),args

def equivalence_formula(initial,a,b,spec):
    observer=z.BitVec('observable_address',32);outside=z.Or(z.ULT(observer,bv(SP-4096)),z.UGE(observer,bv(SP+4+4*len(spec['args']))))
    obligations=[]
    for sa in a:
        for sb in b:
            diffs=[sa.regs[r]!=sb.regs[r] for r in NV+['esp']]+[sa.return_pc!=sb.return_pc]
            # In addition to mutual equality, require preserved incoming nonvolatile registers and valid return.
            diffs += [sa.regs[r]!=initial.regs[r] for r in NV]+[sb.regs[r]!=initial.regs[r] for r in NV]
            diffs += [sa.return_pc!=bv(0x60000000),sb.return_pc!=bv(0x60000000),sa.regs['esp']!=bv(SP+4+spec.get('callee_pop_bytes',0)),sb.regs['esp']!=bv(SP+4+spec.get('callee_pop_bytes',0))]
            bits=spec['return_bits']
            if bits:diffs.append(width(sa.regs['eax'],bits)!=width(sb.regs['eax'],bits))
            diffs.append(z.And(outside,z.Select(sa.mem,observer)!=z.Select(sb.mem,observer)))
            obligations.append(z.And(sa.path,sb.path,z.Or(*diffs)))
    return simp(z.Or(*obligations))

def prove(p,q,spec):
    initial,args=make_initial(spec);domain,_=check(initial.path)
    if domain!='sat':raise Unsupported('empty/unknown input domain')
    t=time.monotonic();a=execute(p,initial.clone());b=execute(q,initial.clone())
    covera=simp(z.Or(*[s.path for s in a]));coverb=simp(z.Or(*[s.path for s in b]));coverage,_=check(z.And(initial.path,z.Not(z.And(covera,coverb))))
    if coverage!='unsat':raise Unsupported('termination coverage '+coverage)
    formula=equivalence_formula(initial,a,b,spec);result,solver=check(formula)
    return {'input_domain_satisfiable':domain,'solver_reason':solver.reason_unknown() if result=='unknown' else None,'result':result,'termination_coverage':coverage,'paths':[len(a),len(b)],'max_steps':[max(s.steps for s in a),max(s.steps for s in b)],'seconds':time.monotonic()-t,'query_sha256':sha(formula.sexpr().encode()),'counterexample':str(solver.model()) if result=='sat' else None},formula

def fresh_builds(rows,cases,out):
    """Compile each full canonical unit once; never clone or project source."""
    from match import DEFAULT_TOOLCHAIN,verify_toolchain
    from title_behavioral import context_files
    toolchain_id=verify_toolchain(DEFAULT_TOOLCHAIN)
    results=[];seen=set()
    for fid in cases:
        row=rows[fid];key=(row['source'],tuple(row['flags']))
        if key in seen:continue
        seen.add(key);directory=out/'build'/str(len(results));directory.mkdir(parents=True,exist_ok=True)
        obj=directory/'unit.obj';source=ROOT/row['source']
        context={str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in context_files(source)}
        en=os.environ.copy()
        for k in ['CL','_CL_']:en.pop(k,None)
        en['PATH']=str(DEFAULT_TOOLCHAIN/'bin')+os.pathsep+en.get('PATH','')
        en['INCLUDE']=str(DEFAULT_TOOLCHAIN/'include');en['LIB']=str(DEFAULT_TOOLCHAIN/'lib')
        metrics=ROOT/'work/campaign_s/compiler_events';metrics.mkdir(parents=True,exist_ok=True)
        en['HERCULES_COMPILE_METRICS_DIR']=str(metrics)
        command=[str(DEFAULT_TOOLCHAIN/'bin/cl.exe'),'/nologo','/c','/Gy',*row['flags'],'/Fo'+str(obj),str(source)]
        t=time.monotonic();result=subprocess.run(command,cwd=directory,env=en,capture_output=True,text=True,timeout=60)
        (directory/'compile.log').write_text(result.stdout+result.stderr)
        record={'source':row['source'],'flags':row['flags'],'command':command,'returncode':result.returncode,'elapsed_seconds':time.monotonic()-t,'context':context,'toolchain_id':toolchain_id,'lane':'v2'}
        (metrics/(uuid.uuid4().hex+'.json')).write_text(json.dumps(record)+'\n')
        if result.returncode or not obj.is_file():raise RuntimeError('Compile failed: '+str(directory/'compile.log'))
        assert all(sha((ROOT/f).read_bytes())==h for f,h in context.items()),'source changed during compile'
        record.update(object=str(obj.relative_to(ROOT)),object_sha256=sha(obj.read_bytes()))
        results.append(record)
    (out/'builds.json').write_text(json.dumps(results,indent=2)+'\n')
    return results

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ids',nargs='*')
    ap.add_argument('--cases',type=pathlib.Path,default=HERE/'proof_cases.json')
    ap.add_argument('--output',type=pathlib.Path,default=HERE/'receipts')
    ap.add_argument('--reuse-builds',type=pathlib.Path,help='Explicit replay of hashed previous objects; default is fresh full-unit compilation.')
    ns=ap.parse_args();cfg=json.loads(ns.cases.read_text())
    rows={r['id']:r for r in json.loads((ROOT/'recovery.json').read_text())['functions']}
    selected={fid:spec for fid,spec in cfg['cases'].items() if not ns.ids or fid in ns.ids}
    if ns.ids and set(ns.ids)-set(selected):raise ValueError('Unknown IDs')
    if any(rows[fid]['status'] not in ['RECONSTRUCTED','CODEGEN_SIMILAR'] for fid in selected):raise ValueError('Only unaccepted rows belong in this diagnostic')
    out=ns.output.resolve();assert out.is_relative_to(ROOT/'work');out.mkdir(parents=True,exist_ok=True)
    builds=json.loads(ns.reuse_builds.read_text()) if ns.reuse_builds else fresh_builds(rows,selected,out)
    summary=[];images={}
    input_pins={str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in [pathlib.Path(__file__).resolve(),ns.cases.resolve(),ROOT/'recovery.json',ROOT/'toolchains/manifest.json']}
    for fid,spec in selected.items():
        row=rows[fid];build,= [b for b in builds if b['source']==row['source'] and b['flags']==row['flags']]
        for f,h in build['context'].items():assert sha((ROOT/f).read_bytes())==h,('source drift',f)
        obj=ROOT/build['object'];assert sha(obj.read_bytes())==build['object_sha256']
        con=COFF(obj).function(row['symbol']);target=ROOT/row['target']
        if str(target) not in images:
            raw=target.read_bytes();assert sha(raw)==row['target_sha256'];images[str(target)]=pefile.PE(data=raw)
        pe=images[str(target)];rva=int(row['rva'],0);base=pe.OPTIONAL_HEADER.ImageBase+rva;raw=pe.get_data(rva,row['size']);assert len(raw)==row['size']
        if not any(sec.Characteristics&0x20000000 and sec.VirtualAddress<=rva and rva+row['size']<=sec.VirtualAddress+min(sec.Misc_VirtualSize,sec.SizeOfRawData) for sec in pe.sections):raise ValueError('Oracle extent is not wholly file-backed executable storage')
        p=Program(raw,base);q=Program(con['data'],base,con['relocations'],cfg['bindings'])
        receipt={'id':fid,'status_at_input':row['status'],'source':row['source'],'symbol':row['symbol'],'target':row['target'],'rva':row['rva'],'size':row['size'],'original_image_sha256':row['target_sha256'],'original_extent_sha256':sha(raw),'compiled_contribution_sha256':sha(con['data']),'build':build,'scope':spec,'binding_assumptions':{r['symbol']:hex(cfg['bindings'][r['symbol']]) for r in con['relocations']},'comparison':'Declared-width return; complete final memory outside private [entry ESP-4096,entry ESP+4+4*argument_count); caller argument copies are private; ESP, return PC and all nonvolatile registers; flat valid little-endian memory, no external calls; compiler-specific integer semantics.'}
        try:
            result,formula=prove(p,q,spec);receipt.update(result)
            solver=z.Solver();solver.add(formula);query=solver.to_smt2();(out/(fid+'.smt2')).write_text(query,newline='\n')
            receipt['smt2_sha256']=sha(query.encode())
        except Unsupported as exc:receipt.update(result='unsupported',reason=str(exc))
        (out/(fid+'.json')).write_text(json.dumps(receipt,indent=2)+'\n');summary.append({k:receipt[k] for k in ['id','result','size']})
        print(fid,receipt['result'],receipt.get('reason',''),receipt.get('seconds',''),flush=True)
    assert all(sha((ROOT/f).read_bytes())==h for f,h in input_pins.items()),'proof inputs changed during run'
    manifest={'results':summary,'inputs_sha256':input_pins,'solver':z.get_version_string(),'capstone':cs.__version__,'fresh_compiles':0 if ns.reuse_builds else len(builds),'reuse_builds':str(ns.reuse_builds) if ns.reuse_builds else None,'claims':'Compiler-profile semantic equivalence only; global bindings are explicit assumptions; no recovery.json acceptance and no universal C-language or modern-compiler proof.'}
    (out/'summary.json').write_text(json.dumps(manifest,indent=2)+'\n')
    if any(r['result']!='unsat' for r in summary):raise SystemExit(1)
if __name__=='__main__':main()
