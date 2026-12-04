"""실버드 시대 선택 화면의 그림 글자 (ROM 0x38000 = KAZ 데이터 0x28000, SFC LZ 압축 4bpp 타일)"""
import struct
OFF=0x28000;END=0x28b74
LABELS=((85,3,'원시'),(88,5,'고대 문명'),(93,3,'중세'),(96,3,'현대'),(99,5,'세계 붕괴'),(104,3,'미래'),(107,7,'시간의 끝'))
def dec(d,s):
    p=s+2;end=p+(d[s]|d[s+1]<<8);o=bytearray();W=11 if d[end]>>6==3 else 12
    n=8
    while 1:
        if p==end:
            n=d[end]&0x3f
            if n==0: return bytes(o),end+1
            p=end+3;end=s+(d[end+1]|d[end+2]<<8)
        c=d[p];p+=1
        for i in range(n):
            if c>>i&1:
                w=d[p]|d[p+1]<<8;p+=2
                for _ in range((w>>W)+3): o.append(o[-(w&(1<<W)-1)])
            else: o.append(d[p]);p+=1
        n=8
def enc(d,W):
    n=len(d);mx=(1<<16-W)+2;M=(1<<W)-1;best=[(0,0)]*n
    for i in range(n):
        for L in range(min(mx,n-i),2,-1):           # 가장 긴 일치
            k=d.rfind(d[i:i+L],max(0,i-M),i+L-1)
            if k>=0: best[i]=(L,i-k);break
    cost=[0]*(n+1);ch=[1]*n
    for i in range(n-1,-1,-1):
        cost[i]=cost[i+1]+9
        for L in range(3,best[i][0]+1):
            if cost[i+L]+17<cost[i]: cost[i]=cost[i+L]+17;ch[i]=L
    T=[];i=0
    while i<n:
        T.append((i,ch[i]));i+=ch[i]
    while len(T)%8:                                  # 항목 수를 8의 배수로
        j=next(j for j,(i,L) in enumerate(T) if L>3);i,L=T[j];T[j:j+1]=[(i,L-1),(i+L-1,1)]
    o=bytearray()
    for b in range(0,len(T),8):
        c=0;q=b''
        for k,(i,L) in enumerate(T[b:b+8]):
            if L>1: c|=1<<k;q+=struct.pack('<H',(L-3)<<W|best[i][1])
            else: q+=d[i:i+1]
        o.append(c);o+=q
    return struct.pack('<H',len(o))+bytes(o)+bytes([0xc0 if W==11 else 0])
def build(dat):
    from PIL import Image
    import pix
    o,e=dec(dat,OFF);assert e==END;o=bytearray(o)
    for t,n,s in LABELS:
        # 원본 글자가 차지한 가로 범위를 재서 그 안에 배치 (세로 8줄 중 1~7)
        q=[x for x in range(n*8) if any(o[(t+x//8)*32+p]>>(7-x%8)&1 for p in range(32))]
        m=pix.line(s,'7',q[-1]-q[0]+1,1,2,3);im=Image.new('L',(n*8,10))
        for y in range(7):
            for x in range(m.shape[1]):
                if m[y,x]: im.putpixel((q[0]+x,y+1),255)
        for i in range(n):
            b=bytearray(32)
            for y in range(8):
                for x in range(8):
                    if im.getpixel((i*8+x,y))>127:
                        for k in (0,1,16): b[2*y+k]|=128>>x      # 색 7
            o[(t+i)*32:(t+i)*32+32]=b
    c=min((enc(bytes(o),W) for W in(11,12)),key=len)
    assert dec(c,0)[0]==o
    print('시대 글자',len(c),'/',END-OFF);assert len(c)<=END-OFF
    dat[OFF:OFF+len(c)]=c
MISS='''
1111.11....11...
1..1.11....11...
1..1.11...1111..
1..1.11..11..11.
1111.11.........
.....11.11111111
.....11.........
................'''.split()
MISS_OFF=0x4fd34   # BTL 데이터: 전투 중 뜨는 ミス (2bpp 2타일)
def miss(dat):
    from ctxt import rom
    assert dat[MISS_OFF:MISS_OFF+32]==rom[0x114d20:0x114d40]
    g=lambda x,y:0<=x<16 and 0<=y<8 and MISS[y][x]=='1'
    for t in (0,1):
        for y in range(8):
            a=b=0
            for x in range(t*8,t*8+8):
                v=1 if g(x,y) else 3 if any(g(x+i,y+j) for i in(-1,0,1) for j in(-1,0,1)) else 0
                a=a*2+(v&1);b=b*2+(v>>1)
            dat[MISS_OFF+16*t+2*y]=a;dat[MISS_OFF+16*t+2*y+1]=b
