"""Compare tracked VRAM without level-specific masks; retain unknown bytes.

Coverage is NOT a general initialization certificate. Both masks must agree;
otherwise report a coverage disagreement, even if their intersection is equal.
Exit 0 = identical coverage and covered bytes, 1 = difference, 2 = invalid data.
"""
from pathlib import Path
import argparse,hashlib,json,sys
N=18*65536
def sha(b):return hashlib.sha256(b).hexdigest()
def load(folder):
    rows=[json.loads(s) for s in (folder/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    ticks={r['tick']:r for r in rows if r['event']=='tick'}
    if not ticks:raise ValueError(f'no completed engine ticks: {folder}')
    if len(ticks)!=sum(r['event']=='tick' for r in rows):raise ValueError('duplicate tick')
    return rows,ticks
def compare(a,b,selected=None):
    ar,at=load(a);br,bt=load(b)
    result=dict(meaning='current-allocation write coverage, not full dataflow initialization',ticks=[],snapshots=[])
    result['same_tick_set']=set(at)==set(bt) if selected is None else set(selected)<=set(at)&set(bt)
    result['selected_ticks']=selected
    for t in sorted((set(at)&set(bt)) if selected is None else (set(selected)&set(at)&set(bt))):
        x,y=at[t],bt[t]
        result['ticks'].append(dict(tick=t,coverage_equal=x['coverage_sha256']==y['coverage_sha256'],covered_equal=x['covered_sha256']==y['covered_sha256'],raw_equal=x['raw_sha256']==y['raw_sha256']))
        if (a/f'tick_{t:04}.vram').exists() and (b/f'tick_{t:04}.vram').exists():
            data=[(p/f'tick_{t:04}.vram').read_bytes() for p in (a,b)]
            masks=[(p/f'tick_{t:04}.coverage').read_bytes() for p in (a,b)]
            if any(len(v)!=N for v in data+masks) or any(set(m)-{0,1} for m in masks):raise ValueError('invalid dump extent/mask')
            for d,m,row in zip(data,masks,(x,y)):
                if sha(d)!=row['raw_sha256'] or sha(m)!=row['coverage_sha256']:raise ValueError('dump hash mismatch')
                if sha(bytes(v if k else 0 for v,k in zip(d,m)))!=row['covered_sha256']:raise ValueError('covered hash mismatch')
            raw=[i for i,(l,r) in enumerate(zip(*data)) if l!=r]
            known=[i for i in raw if masks[0][i] and masks[1][i]]
            disagreements=sum(l!=r for l,r in zip(*masks))
            result['snapshots'].append(dict(tick=t,raw_differences=len(raw),covered_differences=len(known),coverage_disagreements=disagreements,first_covered_difference=known[0] if known else None,raw_difference_offsets=raw[:64],uncovered_difference_offsets=[i for i in raw if not masks[0][i] and not masks[1][i]][:64]))
    result['pass']=result['same_tick_set'] and all(r['coverage_equal'] and r['covered_equal'] for r in result['ticks'])
    result['read_findings']=[sum(r['event']=='uncovered_read' for r in rows) for rows in (ar,br)]
    return result
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('left',type=Path);ap.add_argument('right',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--tick',type=int,action='append');args=ap.parse_args()
    r=compare(args.left,args.right,args.tick);args.out.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(('PASS' if r['pass'] else 'DIFFERENT')+f": {len(r['ticks'])} ticks; read findings {r['read_findings']}")
    return 0 if r['pass'] else 1
if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError,KeyError) as e:print(e,file=sys.stderr);sys.exit(2)
