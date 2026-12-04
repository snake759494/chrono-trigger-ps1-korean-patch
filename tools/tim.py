import struct
import numpy as np
from PIL import Image
def load(d,o=0,pal=0):
    m,f=struct.unpack_from('<II',d,o);p=o+8;clut=None;info={}
    if f&8:
        l,x,y,w,h=struct.unpack_from('<IHHHH',d,p);clut=np.frombuffer(d,'<u2',w*h,p+12).reshape(h,w);info['clut']=(x,y,w,h);p+=l
    l,x,y,w,h=struct.unpack_from('<IHHHH',d,p);info['img']=(x,y,w,h);info['data']=p+12;info['bpp']=[4,8,16,24][f&7]
    raw=np.frombuffer(d,np.uint8,w*2*h,p+12).reshape(h,w*2);info['end']=p+l
    ix=np.stack([raw&15,raw>>4],2).reshape(h,w*4) if f&7==0 else raw
    info['ix']=ix
    if f&7==0 and clut.shape[1]!=16: clut=clut.reshape(-1,16)
    c=clut[pal][ix];return Image.fromarray(np.stack([(c&31)<<3,(c>>5&31)<<3,(c>>10&31)<<3],-1).astype(np.uint8)),info
