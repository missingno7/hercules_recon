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
FORMATS.update({31:'3iI',32:'4I4i',33:'6H',34:'4I4i6HI2I4i',35:'23i3f2I',36:'2I3f9i',
                37:FORMATS[22]+'4I16i3f4I4i',38:'9I',39:'2I4B6HI',40:'B',41:'7I',
                42:FORMATS[23],43:'2I3i',44:'7I',45:FORMATS[22],46:'2I3f9i',47:'I3i4I',48:FORMATS[23],49:'4I2iI',50:'2I10iI2I',51:'I32H',52:'I3i4I',53:'3i',54:'14I'})
LABELS.update({34:'overlay_items',35:'effective_camera',36:'actor_poses',37:'submissions',38:'object_blocks',
               39:'object_faces',40:'object_cache',41:'epoch',42:'submission_parts',43:'morph_points',
               44:'object_instances',45:'premove_actors',46:'premove_poses',47:'actor_render_info',48:'premove_parts',49:'sprite_origins',50:'backdrop_state',51:'palette_cache',52:'premove_render_info',53:'sprite_projection',54:'texture_validity'})
FORMATS.update({55:'19i',56:'4i3I2i3I'})
LABELS.update({55:'eng1_state',56:'eng1_cells'})
FORMATS.update({57:'4i2I2H',58:'H'});LABELS.update({57:'eng1_backdrop',58:'eng1_tile_words'})
FORMATS[59]='2I';LABELS[59]='eng1_clear'
FORMATS.update({60:FORMATS[56],61:'7i'});LABELS.update({60:'eng1_resident_cells',61:'eng1_retained_rows'})
FORMATS.update({62:FORMATS[37]+'6i3f3I16iI',63:FORMATS[23]+'I'});LABELS.update({62:'eng1_sprites',63:'eng1_sprite_parts'})
FORMATS.update({64:'h',65:'5i2I',66:'I'});LABELS.update({64:'eng1_mesh_selectors',65:'eng1_cell_basis',66:'eng1_colors'})
FORMATS[67]=FORMATS[34];LABELS[67]='eng1_parallax_items'
FORMATS[68]='I9iI';LABELS[68]='eng1_backdrop_anchors'
FORMATS[69]='I3iI';LABELS[69]='eng1_cell_visits'
FORMATS[70]='4I4i4I';LABELS[70]='eng1_object_poses'
FORMATS[71]='B';LABELS[71]='eng1_object_streams'
FORMATS[72]=FORMATS[22];LABELS[72]='eng1_object_actors'
FORMATS[74]='2i';LABELS[74]='eng3_fog'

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
    if tick.header['engine']==1:
        c=tick.rows(55)[0]
        return dict(engine=1,tick=tick.header['tick'],transform=list(c[:8]),camera_z=c[8],camera_z_base=c[9],
                    projection=dict(center_x=c[10],center_y=c[11],H=c[12]),mode=c[13],width=c[14],
                    group_count=c[15],hidden=c[16],fog_shift=c[17],fog_limit=c[18],cells=tick.rows(56))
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
