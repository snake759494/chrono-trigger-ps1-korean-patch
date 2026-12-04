"""원본 글자 상자에 맞춘 그림 글자: CH_DEMO(시스템 파일 설명), SUGIDAT/ROM(바이크 레이스)"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,tim,pix,gauge
def demo():
    """GAME/CLEAR! 등. 원본: 잉크 11줄(122~132, 138~148), 본체 19, 그림자 17"""
    d=bytearray(open('work/ext/IMAI/CH_DEMO.TIM','rb').read());i=tim.load(bytes(d))[1];o=i['data']
    for x,y,w,t in((0,122,48,'게임'),(0,138,48,'클리어!'),(56,122,48,'엔딩'),(112,122,48,'엔딩'),(168,122,48,'시스템'),(168,138,48,'파일')):
        m,s=pix.shadow(pix.line(t,'11b',w,1,1,align='l'))
        for r in range(12):
            for c in range(w+1): d[o+(y+r)*512+x+c]=19 if m[r,c] else 17 if s[r,c] else 0
    return bytes(d)
RA,RE=0x3e1371,0x3e1739
def race(src):
    """GOAL(0,0 23x16) START(40,0 23x16) REST(88,0 16x7) W.P.(88,8 16x8)"""
    u,e=gauge.dec(src,0);assert len(u)==1344
    def put(b,x,y,v):
        t=(y//8*16+x//8)*32+y%8*2;k=128>>x%8
        for q in range(4):
            p=t+(q&1)+16*(q//2);b[p]=b[p]|k if v>>q&1 else b[p]&~k
    b=bytearray(u)
    def big(t,x,ol,ramp):
        for r in range(16):
            for c in range(24): put(b,x+c,r,0)
        m,s=pix.outline(pix.line(t,'11b',22,0,0))
        for r in range(13):
            for c in range(24):
                if m[r,c]: put(b,x+c,r+1,ramp[r-1])
                elif s[r,c]: put(b,x+c,r+1,ol)
    big('골인',0,2,[9,10,10,11,11,12,12,13,12,11,10]);big('출발',40,7,[4,4,5,5,6,9,9,6,5,5,4])
    for t,y,ramp in(('남음',0,[13,13,12,12,11,11,11]),('승점',8,[13,13,12,12,11,11,11])):
        m,s=pix.shadow(pix.line(t,'7',15,1,1))
        for r in range(8):
            for c in range(16): put(b,88+c,y+r,ramp[r] if m[r,c] else 1 if s[r,c] else 0)
    z=min((gauge.enc(bytes(b),W) for W in(11,12)),key=len);assert gauge.dec(z,0)[0]==bytes(b)
    print('레이스 글자',len(z),'/',RE-RA);assert len(z)<=RE-RA
    return z,bytes(b)
def install(write_at,FL):
    from ctxt import rom
    z,_=race(rom[RA:RE]);write_at(FL['/IMAI/CH_DEMO.TIM'][0],0,demo())
    # 레이스는 MINIGAME.BIN 0x1d000의 압축 데이터(SUGIDAT와 같은 내용)를 쓴다
    import ovl
    m=open('work/ext/GAME2/MINIGAME.BIN','rb').read();o=bytearray(ovl.dec(m[0x1d000:])[0]);assert o[0x21371:0x21371+RE-RA]==rom[RA:RE]
    o[0x21371:0x21371+len(z)]=z;c=ovl.enc(bytes(o));print('MINIGAME',hex(len(c)),'/',hex(len(m)-0x1d000));assert len(c)<=len(m)-0x1d000
    write_at(FL['/GAME2/MINIGAME.BIN'][0],0x1d000,c)
if __name__=='__main__':
    sys.path.insert(0,'work')
    from ctxt import rom
    from ti import snes
    from PIL import Image
    S=Image.new('RGB',(1100,460));S.paste(tim.load(demo())[0].crop((0,118,220,152)).resize((1100,170),0),(0,0))
    g=snes(race(rom[RA:RE])[1],4,16);S.paste(g.resize((g.width*8,g.height*8),0).convert('RGB'),(0,180));S.save('work/v/z.png')
