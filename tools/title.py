"""타이틀 메뉴 로고(MC_READ.TIM)의 HRONO 오른쪽 빈 자리에 작은 '크로노 트리거'"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import tim,struct,numpy as np
from PIL import Image,ImageDraw,ImageFont
def battle(d,i):
    """Battle Mode(0,0 91x24) / Active Time(23,25 45x7) / Battle ver.2(23,33 45x8) 자리에 같은 크기로"""
    import pix
    from PIL import ImageFilter
    o=i['data'];ix=i['ix'].copy();c=np.frombuffer(bytes(d),'<u2',256,20)
    L=((c&31).astype(int)+(c>>5&31)+(c>>10&31))*8/3
    # 원본 금속 명암을 부드럽게 펴서 질감으로 사용
    m=(ix[:24,:91]>0).astype(float);v=L[ix[:24,:91]]*m
    bl=lambda a:np.asarray(Image.fromarray(a.clip(0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)),float)
    T=bl(v)/np.maximum(bl(m*255)/255,.05)
    S=8;im=Image.new('L',(89*S,22*S));x=0;f=ImageFont.truetype('NanumSquareNeo-eHv.ttf',200)
    for ch in '전투 모드':                              # 낱글자를 같은 폭(21)으로, 낱말 사이 4
        if ch==' ': x+=2;continue
        q=Image.new('L',(300,300));ImageDraw.Draw(q).text((30,20),ch,font=f,fill=255);l,t,r,u=q.getbbox()
        k=22/(ImageDraw.Draw(q).textbbox((30,20),'전투',font=f)[3]-ImageDraw.Draw(q).textbbox((30,20),'전투',font=f)[1]);t0=ImageDraw.Draw(q).textbbox((30,20),'전투',font=f)[1]
        im.paste(q.crop((l,t,r,u)).resize((21*S,round((u-t)*k*S)),Image.LANCZOS),(x*S,round((t-t0)*k*S)));x+=22
    P=Image.new('L',(91*S,24*S));P.paste(im,(S,S));a=np.asarray(P.resize((91,24),Image.BOX),float)/255
    e=np.asarray(P.filter(ImageFilter.MaxFilter(2*S-1)).resize((91,24),Image.BOX),float)/255
    up=np.roll(np.roll(a,1,0),1,1);dn=np.roll(np.roll(a,-1,0),-1,1)
    g=(T*1.25+35+(a-up).clip(0)*70-(a-dn).clip(0)*55)*a+30*(1-a)*e
    for y in range(24):
        for x in range(91):
            if e[y,x]<.3: k=0
            else: k=2+int(np.abs(L[2:16]-min(g[y,x],244)).argmin())
            d[o+y*214+x]=k
    for y in range(25,42):
        for x in range(20,70):
            if ix[y,x]==1: d[o+y*214+x]=0
    r=pix.line('액티브 타임','7',45,1,2)
    for y in range(7):
        for x in range(45):
            if r[y,x]: d[o+(25+y)*214+23+x]=1
    r=pix.line('배틀','7',17,1,2);X=26
    for y in range(7):
        for x in range(17):
            if r[y,x]: d[o+(33+y)*214+X+x]=1
    for y in range(33,42):
        for x in range(48,70):
            if ix[y,x]==1: d[o+y*214+x-2]=1
def menu(dat,o):
    """새 게임의 선택 화면(메뉴 프로그램): 같은 그림을 SFC 타일로. 4bpp 12x3칸(색 순서 반대) + 2bpp 6x2칸"""
    from ctxt import rom
    assert dat[o:o+0x540]==rom[0x3fe83c:0x3fe83c+0x540]
    d=bytearray(open('work/ext/IMAI/MC_READ.TIM','rb').read());_,i=tim.load(bytes(d));battle(d,i)
    ix=np.frombuffer(bytes(d),np.uint8,214*128,i['data']).reshape(128,214)
    for t in range(36):
        for y in range(8):
            b=[0]*4
            for x in range(8):
                c=t%12*8+x-2;v=int(ix[t//12*8+y,c]) if 0<=c<91 else 0
                if v: v=17-v
                for k in range(4): b[k]|=(v>>k&1)<<(7-x)
            p=o+32*t+2*y;dat[p],dat[p+1],dat[p+16],dat[p+17]=b
    q=o+0x480
    for t in range(12):
        for y in range(8):
            a=0
            for x in range(8):
                f=lambda X,Y:22<=X<70 and 25<=Y<40 and ix[Y,X]==1
                a|=f(22+t%6*8+x,24+t//6*8+y)<<(7-x)
            dat[q+16*t+2*y]=a;dat[q+16*t+2*y+1]=a
def build():
    d=bytearray(open('work/ext/IMAI/MC_READ.TIM','rb').read());_,i=tim.load(bytes(d));o=i['data']
    battle(d,i)
    c=np.frombuffer(bytes(d),'<u2',512,20).reshape(2,256)[1]
    rgb=np.stack([(c&31)<<3,(c>>5&31)<<3,(c>>10&31)<<3],-1).astype(int)
    S=4;W,H=76,18;X,Y=137,66
    im=Image.new('L',(W*S,H*S));ImageDraw.Draw(im).text((W*S//2,13*S),'크로노 트리거',font=ImageFont.truetype('SeoulHangangEB.ttf',13*S),fill=255,anchor='ms')
    a=np.asarray(im.resize((W,H),Image.LANCZOS),float)/255
    bg=d[o+Y*214+X+W//2]
    for y in range(H):
        for x in range(W):
            if a[y,x]<.12: continue
            t=np.array([176,150,120])*a[y,x]
            k=((rgb-t)**2).sum(1);k[0]=10**9
            d[o+(Y+y)*214+X+x]=int(k.argmin())
    return bytes(d)
if __name__=='__main__':
    d=build();im,_=tim.load(d,0,1);im.resize((856,512),0).save('work/v.png')
