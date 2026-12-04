"""원본 글자의 측정 상자에 맞춰 도트 글자를 배치하는 도구"""
import numpy as np
from PIL import Image,ImageDraw,ImageFont
FT={'7':('Galmuri7',8),'9':('Galmuri9',10),'11':('Galmuri11',12),'11b':('Galmuri11-Bold',12)}
_c={}
def glyph(ch,f):
    """잉크 부분 (폭만 잘라냄), 세로는 글꼴 전체의 잉크 높이에 맞춤"""
    if f not in _c: _c[f]=ImageFont.truetype('work/fonts/%s.ttf'%FT[f][0],FT[f][1])
    im=Image.new('L',(32,32));ImageDraw.Draw(im).text((8,8),ch,font=_c[f],fill=255)
    return np.asarray(im)>127
def ink(f):
    r=np.where(sum(glyph(c,f).astype(int) for c in '를뿔홍게임').any(1))[0];return r[0],r[-1]+1
def line(t,f,w,gap=1,mx=3,sp=4,align='c'):
    """t를 폭 w 안에 배치: 글자 사이를 원본 폭에 맞춰 최대 mx까지 넓힘. (높이, w) bool"""
    a,b=ink(f);G=[]
    for ch in t:
        if ch==' ': G.append(None);continue
        g=glyph(ch,f);c=np.where(g.any(0))[0];G.append(g[a:b,c[0]:c[-1]+1])
    def tot(s): return sum(sp if g is None else g.shape[1]+s for g in G)-s
    s=gap
    while s<mx and tot(s+1)<=w: s+=1
    W=tot(s);assert W<=w,(t,W,w)
    o=np.zeros((b-a,w),bool);x=(w-W)//2 if align=='c' else w-W if align=='r' else 0
    for g in G:
        if g is None: x+=sp;continue
        o[:,x:x+g.shape[1]]|=g;x+=g.shape[1]+s
    return o
def shadow(m,diag=True):
    """오른쪽·아래 그림자 (한 줄·한 칸 늘어남)"""
    p=np.pad(m,((0,1),(0,1)));s=np.zeros_like(p);s[:,1:]|=p[:,:-1];s[1:]|=p[:-1]
    if diag: s[1:,1:]|=p[:-1,:-1]
    return p,s&~p
def outline(m):
    p=np.pad(m,1);s=np.zeros_like(p)
    for y in(-1,0,1):
        for x in(-1,0,1): s|=np.roll(np.roll(p,y,0),x,1)
    return p,s&~p
def vec(ch,font,w,h):
    """트루타입 글자를 잉크 상자 w x h 에 정확히 채운 농도(0~1)"""
    f=ImageFont.truetype(font,400);im=Image.new('L',(600,600));ImageDraw.Draw(im).text((80,60),ch,font=f,fill=255)
    return np.asarray(im.crop(im.getbbox()).resize((w,h),Image.BOX),float)/255
