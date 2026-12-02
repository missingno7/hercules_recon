"""Run a source-built probe and retain compact L2 dumps/hash evidence.

Usage: dump_scene.py OUTPUT PROBE [probe arguments ...]
The probe must have HERCULES_BUILD_SCENE_EXTRACTION enabled and a source-built
ENG3 accessor DLL beside it. This tool never loads a game module itself.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path);ap.add_argument('probe',type=Path)
    ap.add_argument('probe_args',nargs=argparse.REMAINDER);a=ap.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,HERCULES_L2_DUMP=str(a.output.resolve()))
    command=[str(a.probe.resolve()),*a.probe_args]
    frames=[];states=[];invalid=[]
    with (a.output/'stderr.txt').open('wb') as err:
        p=subprocess.Popen(command,env=env,stdout=subprocess.PIPE,stderr=err)
        timer=threading.Timer(180,p.kill);timer.start()
        try:
            for line in p.stdout:
                try:r=json.loads(line)
                except json.JSONDecodeError:invalid.append(line[:200].decode(errors='replace'));continue
                if r.get('boundary')=='eng1_training_tick':states.append(r['state_sha256'])
                if r.get('frame_boundary','').startswith('eng1_tick_'):
                    raw=bytes.fromhex(r['indexed'])+bytes.fromhex(r['palette_rgb'])
                    frames.append(dict(tick=int(r['frame_boundary'].rsplit('_',1)[1]),sha256=hashlib.sha256(raw).hexdigest()))
            code=p.wait(timeout=10)
        finally:
            timer.cancel()
            if p.poll() is None:p.kill();p.wait()
    receipt=dict(command=command,status=code,states=states,frames=frames,invalid_stdout=invalid)
    (a.output/'capture.receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(f'exit={code} states={len(states)} frames={len(frames)} dumps={len(list(a.output.glob("*.hsc")))}')
    return code if code else int(bool(invalid))
if __name__=='__main__':raise SystemExit(main())
