"""Read HSC2 L2 scene blobs. No game/archive parser or third-party dependency.

python -B port/scene/read_scene.py DIR/tick_00000100.hsc --output tick100.json
Import Blob, mesh_catalog and camera_snapshot to consume engine-owned snapshots.
"""
import argparse
import json
from pathlib import Path
import struct as S

HEADER=S.Struct('<4s11I');SECTION=S.Struct('<5I');HEADER_BYTES=HEADER.size+32*SECTION.size
NAMES='version bytes kind engine level tick epoch coverage assets_id_lo assets_id_hi section_count'.split()
FORMATS={1:'5I',2:'I',3:'3I4B',4:'6HI',5:'4I',6:'I',7:'5I4B2H',8:'Ii',9:'iihhHBB',
         10:'7I',11:'I',12:'h',13:'2H',14:'I',20:'19i',21:'3i',22:'11I3i4h3i8H4I',
         23:'2I4i6HI2I6HIIi',24:'5I',25:'I'}
LABELS={1:'meshes',2:'packed_points',3:'faces',4:'materials',5:'lanes',6:'lane_words',7:'layers',
        8:'layer_streams',9:'track_cells',10:'object_shapes',11:'object_points',12:'sine',13:'cell_attributes',
        14:'cell_shades',20:'camera',21:'ranges',22:'actors',23:'sprite_parts',24:'resources',25:'colors',
        26:'vram',27:'palette_rgb',28:'clut_remap',29:'shade_lut',30:'blend_luts',31:'effects',32:'overlays',33:'hud_state'}
# Keep enum numbers synchronized with scene.h: effects=31, overlays=32, HUD=33.
FORMATS.update({31:'3iI',32:'4I4i',33:'6H'});FORMATS.pop(34,None)

class Blob:
    def __init__(self,path=None,data=None):
        self.path=Path(path) if path else None
        self.data=self.path.read_bytes() if data is None else bytes(data)
        if len(self.data)<HEADER_BYTES:raise ValueError('short HSC2 header')
        magic,*values=HEADER.unpack_from(self.data);self.header=dict(zip(NAMES,values));h=self.header
        if magic!=b'HSC2' or h['version']!=1 or h['bytes']!=len(self.data) or h['kind'] not in (1,2) or h['section_count']>32:
            raise ValueError('invalid HSC2 header')
        self.sections={};ranges=[]
        for i in range(h['section_count']):
            kind,offset,count,stride,size=SECTION.unpack_from(self.data,HEADER.size+SECTION.size*i)
            if kind in self.sections or not stride or size!=count*stride or offset<HEADER_BYTES or offset%4 or offset+size>len(self.data):
                raise ValueError('invalid HSC2 section')
            if any(size and b>a and offset<b and a<offset+size for a,b in ranges):raise ValueError('overlapping HSC2 sections')
            self.sections[kind]=dict(offset=offset,count=count,stride=stride,bytes=size);ranges.append((offset,offset+size))
            if kind in FORMATS and S.calcsize('<'+FORMATS[kind])!=stride:raise ValueError(f'wrong stride for section {kind}')
    def raw(self,kind):
        s=self.sections[kind];return self.data[s['offset']:s['offset']+s['bytes']]
    def rows(self,kind):return list(S.iter_unpack('<'+FORMATS[kind],self.raw(kind)))
    @property
    def assets_id(self):return f'{self.header["assets_id_hi"]:08x}{self.header["assets_id_lo"]:08x}'
    def assets(self):
        if self.header['kind']==1:return self
        if not self.path:raise ValueError('supply assets blob for an in-memory tick')
        a=Blob(self.path.parent/f'assets_{self.assets_id}.hsc')
        if a.header['kind']!=1 or a.assets_id!=self.assets_id:raise ValueError('assets ID mismatch')
        return a
    def summary(self):
        return dict(header=self.header,assets_id=self.assets_id,sections={LABELS.get(k,str(k)):v for k,v in self.sections.items()})

def mesh_catalog(assets):
    """rL2-compatible mesh/material shape, sourced entirely from a scene blob."""
    points=[p[0] for p in assets.rows(2)];faces=assets.rows(3);materials=assets.rows(4);meshes={}
    for ident,first,n,ff,nf in assets.rows(1):
        fs=[]
        for topo,word,mat,*indices in faces[ff:ff+nf]:
            uv0,uv1,uv2,uv3,page,clut,flags=materials[mat]
            fs.append(dict(packed=topo,material_word=word,indices=indices,
                           uvs=[(u&255,u>>8) for u in [uv0,uv1,uv2,uv3]],
                           tpage=page,clut=clut,direct=bool(flags&2),semi=bool(flags&1)))
        meshes[ident]=dict(points=points[first:first+n],faces=fs)
    return meshes

def camera_snapshot(tick,assets=None):
    a=assets or tick.assets();c=tick.rows(20)[0];alltracks=a.rows(9);tracks=[]
    for layer in a.rows(7):tracks.append([list(x) for x in alltracks[layer[3]:layer[3]+layer[4]]])
    return dict(tick=tick.header['tick'],view=dict(zip(['x','y','z','pitch','yaw','unknown_14','row','grid_y','column'],c[:9])),
                camera_x=c[9],height=c[12],active_layer=c[13],projection=dict(center_x=c[14],center_y=c[15],H=c[16]),
                visible_ranges=tick.rows(21),track=tracks,colors=[x[0] for x in tick.rows(25)])

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('path',type=Path);ap.add_argument('--output',type=Path);ap.add_argument('--catalog',action='store_true');args=ap.parse_args()
    b=Blob(args.path);out=b.summary()
    if b.header['kind']==2:out['scene']=camera_snapshot(b)
    if args.catalog:out['meshes']=mesh_catalog(b.assets())
    text=json.dumps(out,indent=2)+'\n'
    if args.output:args.output.write_text(text,encoding='utf-8')
    else:print(text,end='')
if __name__=='__main__':main()
