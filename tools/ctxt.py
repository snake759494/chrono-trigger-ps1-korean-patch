"""원본 문자열 해독. 표기: \n=06(들여쓰기 줄바꿈) {05} 등"""
import struct,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from jptab import C,R
rom=open('work/ext/ROM.BIN','rb').read()
def _rd(p,l):
    for _ in range(l): p+=2 if rom[p] in(1,2) else 1
    return p
def plain(b):
    o='';i=0
    while i<len(b):
        c=b[i]
        if c in(1,2): o+=C[c*256+b[i+1]];i+=2
        else: o+=C[c];i+=1
    return o
D=[]
for k in range(215):
    w=struct.unpack_from('<H',rom,0x36a610+2*k)[0]+0x360000
    D.append(plain(rom[w+1:_rd(w+1,rom[w])]))
NAME={0x13:'크로노',}
def decode(p,end=None):
    """0에서 종료. (text,next)"""
    o='';
    while True:
        c=rom[p]
        if c==0: return o,p+1
        if c in(1,2): o+=C.get(c*256+rom[p+1],'<?>');p+=2
        elif c==3:
            o+='{03%02X}'%rom[p+1];p+=2
            if rom[p-1]==0: return o,p
        elif c==0x12:
            k=rom[p+1]+23
            o+=D[k] if k<len(D) else '{12%02X}'%rom[p+1]
            p+=2
        elif 0x21<=c<0x40: o+=D[c-0x21];p+=1
        elif c<0x40: o+='{%02X}'%c;p+=1
        else: o+=C[c];p+=1
TABS=[(0x0c2e3f,242),(0x0c3800,130),(0x0eef11,14),(0x18f000,81),(0x1ed000,78),(0x1ee700,39),(0x1eee00,145),(0x36ac10,5),(0x36ad10,187),(0x370000,900),(0x377000,1203),(0x385000,768),(0x38f000,106),(0x39b000,529),(0x3cbc00,542),(0x3fcd95,4),(0x3fce34,26),(0x3fd090,9)]
def table(a,n):
    b=a&~0xffff
    return [b+x for x in struct.unpack_from('<%dH'%n,rom,a)]
if __name__=='__main__':
    tot=0
    with open('work/jp.txt','w',encoding='utf8') as f:
        for a,n in TABS:
            s=0
            for i,p in enumerate(table(a,n)):
                t,e=decode(p); f.write('%06X:%03d %06X %s\n'%(a,i,p,t)); s+=len(t)
            print('%06x n=%d chars=%d'%(a,n,s)); tot+=s
    print(tot)
