"""ENDPICS.BIN 12번째 그림의 일본어 대사 → 한국어"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import tim,numpy as np
from PIL import Image,ImageDraw,ImageFont
def build(lines=('크로노','「도대체 어디가','『반성회』라는 거야!?')):
    d=bytearray(open('work/ext/IMAI/ENDPICS.BIN','rb').read());p=0x9f800;_,i=tim.load(bytes(d),p);o=i['data']
    c=np.frombuffer(bytes(d),'<u2',256,p+20);rgb=np.stack([(c&31)<<3,(c>>5&31)<<3,(c>>10&31)<<3],-1).astype(int)
    near=lambda v:int((((rgb-np.array(v))**2).sum(1)).argmin())
    W,G=near((248,248,248)),near((112,112,120));K=int(i['ix'][0,0])
    for y in range(40,90):
        for x in range(90,256): d[o+y*256+x]=K
    import pix                                       # 원본 줄: (97,43) (96,58) (99,74), 글자 간격 12
    for (X,Y),t in zip(((97,43),(96,58),(99,74)),lines):
        for ch in t:
            g=pix.glyph(ch,'11');A,_=pix.ink('11')
            if ch!=' ':
                c=np.where(g.any(0))[0];l=c[0];w=c[-1]-l+1;off=(11-w)//2 if ch in '!?' else 0
                if ch in '『「': off=0
                m,h=pix.shadow(g[A:A+12,l:l+w],False)
                for y in range(13):
                    for x in range(w+1):
                        if X+off+x<256 and (m[y,x] or h[y,x]): d[o+(Y+y)*256+X+off+x]=W if m[y,x] else G
            X+=8 if ch in ' 「『』」' else 12
    return bytes(d)
if __name__=='__main__':
    im,_=tim.load(build(),0x9f800);im.crop((80,30,256,180)).resize((704,600),0).save('work/v.png')
