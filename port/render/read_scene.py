"""Read SceneFrame v1 dumps (raw or gzip); no third-party dependencies.

Usage: python -B port/render/read_scene.py DIR --output summary.json
Import read_frame(path) to obtain the transforms, vertices and raw face packets.
Vertex references are 1-based; zero means unresolved, never invented geometry.
"""
import argparse
import gzip
import json
import lzma
from pathlib import Path
import struct

HEADER = struct.Struct('<4s21I')
TRANSFORM = struct.Struct('<9hH3i2iI')
VERTEX = struct.Struct('<4I5hH3i')
FACE = struct.Struct('<11IHBB52s')
CALL = struct.Struct('<5I32s32s')
NAMES = ('version bytes dispatch engine level tick_pre_tail configs vertices faces calls '
         'submissions emitted full checked_vertices projection_mismatches packet_mismatches '
         'overflow flags tick_completed reserved1 reserved2').split()

def read_frame(path):
    path=Path(path)
    data=gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes()
    return read_frame_bytes(data,str(path))

def read_frame_bytes(data,label='<memory>'):
    path=label
    if len(data)<HEADER.size: raise ValueError(f'{path}: short header')
    magic,*values=HEADER.unpack_from(data)
    h=dict(zip(NAMES,values))
    if magic!=b'SCN1' or h['version']!=1 or h['bytes']!=len(data):
        raise ValueError(f'{path}: invalid SceneFrame header')
    offset=HEADER.size
    result={'header':h}
    for name,layout in [('configs',TRANSFORM),('vertices',VERTEX),('faces',FACE),('calls',CALL)]:
        end=offset+h[name]*layout.size
        if end>len(data):raise ValueError(f'{path}: truncated {name}')
        result[name]=list(layout.iter_unpack(data[offset:end]));offset=end
    if offset!=len(data):raise ValueError(f'{path}: unexpected trailer')
    for v in result['vertices']:
        if v[2]>=h['configs'] and v[2]!=0xffffffff:raise ValueError('bad transform reference')
    for f in result['faces']:
        if any(v>h['vertices'] for v in f[3:7]):raise ValueError('bad vertex reference')
    return result

def iter_frames(path):
    """Solid .scenes.xz contains consecutive length-prefixed SCN1 snapshots."""
    path=Path(path)
    if path.suffix!='.xz':
        yield read_frame(path);return
    with lzma.open(path,'rb') as src:
        while True:
            head=src.read(HEADER.size)
            if not head:return
            if len(head)!=HEADER.size:raise ValueError(f'{path}: short stream header')
            magic,version,size,*_=HEADER.unpack(head)
            if magic!=b'SCN1' or version!=1 or not HEADER.size<=size<=100_000_000:
                raise ValueError(f'{path}: invalid stream header')
            yield read_frame_bytes(head+src.read(size-HEADER.size),str(path))

def i32(x):
    x &= 0xffffffff
    return x-0x100000000 if x&0x80000000 else x
def i16(x):
    x &= 0xffff
    return x-0x10000 if x&0x8000 else x
def project(t,xyz,slot):
    camera=[i16((i32(sum(t[r*3+c]*xyz[c] for c in range(3)))>>12)+t[10+r]) for r in range(3)]
    if slot==106:camera[2]=max(1,camera[2])
    h=i32(t[15]<<16)
    if camera[2]:
        z=camera[2];h=(abs(h)//abs(z))*(-1 if (h<0)!=(z<0) else 1)
    xy=[i16((i32(h*camera[c])>>16)+t[13+c]) for c in range(2)]
    return camera,xy

def verify(frame):
    h=frame['header'];errors=0;packet_errors=0
    for v in frame['vertices']:
        if v[2]==0xffffffff:continue
        cam,xy=project(frame['configs'][v[2]],v[4:7],v[3])
        errors += cam!=list(v[10:13]) or xy!=list(v[7:9])
    for f in frame['faces']:
        wire=f[-1];stride=12 if wire[7]&0xfc==0x3c else 8
        for corner,vid in enumerate(f[3:7]):
            if not vid:continue
            screen=frame['vertices'][vid-1][7:9]
            packet_errors += tuple(screen)!=struct.unpack_from('<hh',wire,8+corner*stride)
    return {'reference_mismatches':errors,'bound_packet_mismatches':packet_errors}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path',type=Path);p.add_argument('--output',type=Path)
    args=p.parse_args();paths=sorted([*args.path.rglob('*.scn'),*args.path.rglob('*.scn.gz'),*args.path.rglob('*.scenes.xz')]) if args.path.is_dir() else [args.path]
    rows=[];groups={}
    for path in paths:
        if path.suffix=='.tmp':continue
        for frame in iter_frames(path):
            h=frame['header'];checks=verify(frame)
            row={'path':str(path),**h,**checks};rows.append(row)
            key=f'{h["engine"]}:{h["level"]}';g=groups.setdefault(key,dict(frames=0,emitted=0,full=0,checked_vertices=0,
              projection_mismatches=0,packet_mismatches=0,overflow=0,reference_mismatches=0,bound_packet_mismatches=0))
            g['frames']+=1
            for field in g:
                if field!='frames':g[field]+=row[field]
    for g in groups.values():g['coverage']=g['full']/g['emitted'] if g['emitted'] else None
    result={'schema':'SceneFrame-v1-readback','groups':groups,'frames':rows}
    if args.output:args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(groups,indent=2))
    if any(g[k] for g in groups.values() for k in ('projection_mismatches','packet_mismatches','overflow','reference_mismatches','bound_packet_mismatches')):
        raise SystemExit(1)
if __name__=='__main__':main()
