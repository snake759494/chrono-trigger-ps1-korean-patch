"""오버레이별 개별 패치"""
import struct,engine,re
from engine import jal,jmp
import codec,names,systr,hooks
from ctxt import rom,decode
# ROM 뱅크 → 데이터파일 오프셋
MAP={'MENU':{0x0c:0x90000,0x3f:0x60000,0x1e:0x50000},'KAZ':{0x0c:0x50000,0x3f:0x90000,0x06:0x70000},'BTL':{0x0c:0x1b014,0x0e:0x3b014},'KOK':{}}
def fo(n,a): return MAP[n][a>>16]+(a&0xffff)
def mid(a,b,i): return bytes([a,0x40+i]) if i<160 else bytes([b,0x40+i-160])
def namefields(n,dat):
    if n=='KOK': I,T,M=0x12400,0x12c8a,None
    else: I,T,M=fo(n,0xc0b5e),fo(n,0xc13e8),fo(n,0xc6700)
    def chk(o,a,l): assert dat[o:o+l]==rom[a:a+l],(n,hex(o))
    chk(I,0xc0b5e,400);chk(T,0xc13e8,400)
    for i in range(1,242):
        if names.ITEM[i]: dat[I+9*i+1:I+9*i+9]=mid(0x4c,0x4b,i)+b'\xff'*6
    for i in range(116):
        p=T+8*i
        b=mid(0x4d,0x4d,i); pre=b'\x2f' if dat[p]==0x2f else b''
        dat[p:p+8]=(pre+b).ljust(8,b'\xff')
    if M is None:
        M=dat.find(rom[0xc6700:0xc6740]); assert M>0
    chk(M,0xc6700,300)
    for i,_ in names.MON.items(): dat[M+8*i:M+8*i+8]=mid(0x4f,0x4a,i)+b'\xff'*6
def extent(a,n):
    """표 문자열이 차지하던 구간 [최소,최대끝)"""
    b=a&~0xffff;ps=[b+x for x in struct.unpack_from('<%dH'%n,rom,a)]
    return min(ps),max(decode(p)[1] for p in ps)
T4=' '
def pad12(s):
    """메뉴 설명문: 공백 8px, T4=4px 여백. 글자가 128px 경계에 걸리면 깨지므로(원본은 12px 간격이라 안 걸림)
    앞쪽 공백을 넓혀 피하고, 줄 전체 폭은 12의 배수로 맞춘다"""
    W=lambda c:{' ':8,T4:4}.get(c,12)
    def line(x):
        import itertools
        c=re.findall(r'\{[0-9A-F]+\}|.',x);I=[i for i,k in enumerate(c) if k==' '];best=None
        # 공백마다 8px/12px 중에서 골라, 어떤 칸도 120·124px 에서 시작하지 않게 한다 (넓힌 공백이 적은 쪽 우선)
        for o in itertools.product((' ','　',T4),repeat=len(I)):
            d=c[:]
            for i,k in zip(I,o): d[i]=k
            w=sum(map(W,d));d+=[T4]*(-w//4%3)
            p=8;bad=0
            for k in d: bad+=p in(120,124) and (10 if k not in(' ','　',T4) or p+W(k)<8+w else 1);p+=W(k)
            v=(bad,o.count(T4),o.count('　'))
            if best is None or v<best[0]: best=(v,d)
        if best[0][0]>=10: print('128px 경계',x)
        return ''.join(best[1])
    return ''.join(x if x.startswith('{0') else line(x) for x in re.split(r'(\{0[5-9A-C]\})',s))
def strtable(n,dat,a,cnt,tr,pools):
    if n=='MENU': tr={k:pad12(v) for k,v in tr.items()}
    """문자열표 교체. pools: [[파일오프셋,끝]] (같은 뱅크)"""
    b=a&~0xffff;base=fo(n,b);t=fo(n,a)
    assert dat[t:t+cnt*2]==rom[a:a+cnt*2],(n,hex(a))
    ps=struct.unpack_from('<%dH'%cnt,rom,a);new={}
    first={}
    for i,p in enumerate(ps): first.setdefault(p,i)
    for p,i in sorted(first.items(),key=lambda x:-len(codec.enc(tr.get(x[1],'')))):
        s=tr.get(i,'');e=codec.enc(s)+b'\0'
        f=next((f for f in pools if f[1]-f[0]>=len(e)),None)
        assert f,('공간부족',n,hex(a),sum(x[1]-x[0] for x in pools))
        dat[f[0]:f[0]+len(e)]=e;new[p]=f[0]-base;f[0]+=len(e)
    for i,p in enumerate(ps): struct.pack_into('<H',dat,t+2*i,new[p])
def pool(n,dat,*rngs):
    o=[]
    for lo,hi in rngs:
        x=fo(n,lo);assert sum(a!=b for a,b in zip(dat[x:x+hi-lo],rom[lo:hi]))<24,(n,hex(lo))
        dat[x:x+hi-lo]=bytes(hi-lo); o.append([x,x+hi-lo])
    return o
def apply(n,o,lab,dat):
    if n=='KOK':
        assert o.r(0x80108ef4)==0x240200e7
        o.a(0x80108ef4,'j 0x8010914c\naddiu s0,sp,0x10')
        for a in (0x800b74fc,0x800feee8,0x800fefc8):
            assert o.r(a)==jal(0x80036b24); o.w(a,jal(lab['bankload']))
        o.w(0x800b74fc,jal(lab['b8load']));assert o.r(0x800b74dc)==0x10620009 and o.r(0x800b74e4)==0xac834868;o.w(0x800b74dc,0);o.w(0x800b74e4,0)
        # PS1판은 특정 맵·대사 번호(26개)를 코드 안 일본어 문자열로 바꿔치기한다 → 건너뛰고 대사표 번역을 쓴다
        assert o.r(0x801071a4)==0x3c058002 and o.r(0x801071a8)==0x3c028011
        o.w(0x801071a4,0x08000000|(0x801071d4>>2&0x3ffffff),0)
        # 보물상자 획득 문구: 대사 뱅크가 아니라 이 사본(RAM 0x8014AC10)에서 직접 읽는다
        t=0x27c10;assert dat[t:t+31]==rom[0x36ac10:0x36ac2f] and not any(dat[t+0x1f:t+0x100])
        p=t+10
        for i in range(5):
            b=codec.enc(codec.TR.get('36AC10:%d'%i) or '')+bytes(1)
            struct.pack_into('<H',dat,t+2*i,0xac10+p-t);dat[p:p+len(b)]=b;p+=len(b)
        assert p<=t+0x100
    namefields(n,dat)
    hooks.install(n,o,lab)
    # 탁점 분리 제거
    if n=='MENU':
        assert o.r(0x800add9c)==0x24050073; o.w(0x800add9c,0x24050000)
    if n=='BTL':
        assert o.r(0x80109f50)&0xffff==0x73; o.w(0x80109f50,o.r(0x80109f50)&0xffff0000)
    if n in('MENU','BTL'):
        P=pool(n,dat,extent(0xc2e3f,240),extent(0xc3800,121),(0xc41d2,0xc47f0),(0xc364e,0xc37ff))
        if n=='BTL': P+=pool(n,dat,extent(0xcd000,228),(0xcfc50,0xcfffe)); strtable(n,dat,0xcd000,228,systr.S[0xcd000],P)
        strtable(n,dat,0xc2e3f,240,systr.S[0xc2e3f],P)
        strtable(n,dat,0xc3800,121,systr.S[0xc3800],P)
    if n=='BTL':
        P=pool(n,dat,extent(0xeef11,14))
        P+=pool(n,dat,(0xeffc6,0xefffe))
        strtable(n,dat,0xeef11,14,systr.S[0xeef11],P)
        btl_labels(dat)
        import gauge;gauge.miss(dat)
    if n in('MENU','KAZ'):
        P=[];T=((0x3fcd95,4),(0x3fce34,26),(0x3fd090,9),(0x3fd0cd,50))
        for t,c in T: P+=pool(n,dat,extent(t,c))
        u=engine.USED;F=engine.FOFF[n]; P.append([F+u,F+engine.RSZ])
        dat[F+u:F+engine.RSZ]=bytes(engine.RSZ-u)
        for t,c in T: strtable(n,dat,t,c,systr.S[t],P)
        labels_patch(n,dat,P)
        import icons;icons.install(dat,fo(n,icons.A))
        import title;title.menu(dat,fo(n,0x3fe83c))
        if n=='KAZ':
            import gauge
            places(dat);gauge.build(dat)
        engine.TAIL[n]=bytes(dat[F+u:F+engine.RSZ])
    if n=='MENU':
        P=pool(n,dat,extent(0x1ee700,39),extent(0x1eee00,145))
        tr={i:codec.TR.get('1EE700:%d'%i,'') for i in range(39)}
        strtable(n,dat,0x1ee700,39,tr,P)
def jb(s):
    from jptab import R
    return bytes(R[c] for c in s)
def mac(k): return bytes([0x4e,0x80+codec.LABEL.index(k)])
def places(dat):
    L=systr.PLACE;b=fo('KAZ',0x60000);t=fo('KAZ',0x6f400)
    w=struct.unpack_from('<112H',rom,0x6f400);jp=[]
    ends=sorted(set(w[1:]))
    lo,hi=0x6f000,0x6f400
    last=max(w); e=0x60000+last
    for i in range(112):
        if i>=len(L) and w[i]:
            p=0x60000+w[i];q=p
            while rom[q]!=9: q+=1
            jp.append((i,rom[p:q]))          # A.D. 표기 등은 코드만 변환
    out=bytearray(bytes([9]));pos={}
    import re as _re
    from ctxt import decode
    def eraconv(raw):
        from ctxt import plain
        s_=plain(raw).replace('．','.').replace('Ａ','A').replace('Ｄ','D').replace('Ｂ','B').replace('Ｃ','C').replace('万','만').replace('？','?')
        return s_
    def add(i,txt):
        e=codec.enc(txt)+bytes([9])
        if e not in pos: pos[e]=len(out); out.extend(e)
        struct.pack_into('<H',dat,t+2*i,0xf000+pos[e])
    for i in range(1,len(L)): add(i,L[i])
    for i,r in jp:
        s_=eraconv(r); add(i,s_)
    print('장소명',len(out),'/',hi-lo)
    assert len(out)<=hi-lo
    dat[fo('KAZ',lo):fo('KAZ',hi)]=bytes(out).ljust(hi-lo,bytes(1))
def labels_patch(n,dat,P):
    import labels
    lo,hi=fo(n,0x3fc320),fo(n,0x3fc7d8)
    c=0
    for j,k in labels.L:
        b=jb(j);p=lo
        while True:
            p=dat.find(b,p,hi)
            if p<0: break
            dat[p:p+len(b)]=mac(k).ljust(len(b),bytes([255]));p+=len(b);c+=1
    for j,k,s_ in labels.MODE:          # 전투 모드 선택: 두 줄의 왼쪽 끝이 맞도록 한 칸 들여씀
        p=dat.find(j,lo,hi);assert p>0,k;dat[p:p+len(j)]=(bytes([255])*s_+mac(k)).ljust(len(j),bytes([255]))
    q=b''.join((bytes([255])*((8-len(j))//2)+jb(j)).ljust(8,bytes([255])) for j,_ in labels.EQ)
    t=dat.find(q); assert t>0,'장비분류'
    for i,(j,k) in enumerate(labels.EQ): dat[t+8*i:t+8*i+8]=(bytes([255])*(3 if len(k)<3 else 1)+mac(k)).ljust(8,bytes([255]))
    # 좁은 줄: 8x8 타일 글자 (빠름/느림)
    from PIL import Image,ImageDraw,ImageFont
    f7=ImageFont.truetype('work/fonts/Galmuri7.ttf',8)
    for i,ch in enumerate('빠름느림'):
        im=Image.new('L',(10,10));ImageDraw.Draw(im).text((0,0),ch,font=f7,fill=255)
        px=[[im.getpixel((x,y))>127 for x in range(8)] for y in range(8)]
        t=fo(n,0x3f8c60)+16*(0x40+i)
        for y in range(8):
            b=s_=0
            for x in range(8):
                v=px[y][x];sh=(x and px[y][x-1]) or (y and px[y-1][x])
                b=b*2+(1 if v else 0);s_=s_*2+(1 if v or sh else 0)
            dat[t+2*y]=s_;dat[t+2*y+1]=b
    p=dat.find(mac('빠름'),lo,hi);assert p>0;dat[p:p+3]=bytes([0x40,0x41,0xff])
    p=dat.find(mac('느림'),lo,hi);assert p>0;dat[p:p+3]=bytes([0xff,0x42,0x43])
    # 이름 입력 글자판 (12열 x 8행 x 2면)
    g=dat.find(jb('あいうえおらりるれろヴー'),lo); assert g>0
    S=codec.S1;rows=[]
    ext='0123456789!?'
    cells=[codec.E[c][0] for c in S]+[0xff]*(12*8*2-len(S)-12)
    cells+=[codec.E[c][0] for c in ext]
    print(n,'라벨',c,'글자판',hex(g),dat[g:g+192]==rom[0x3f0000+g-fo(n,0x3f0000):][:192])
    for i,v in enumerate(cells[:192]): dat[g+i]=v
def btl_labels(dat):
    import labels
    lo,hi=fo('BTL',0xcf800),fo('BTL',0xcfc00);c=0
    for j,k in labels.B:
        b=jb(j);p=lo
        while True:
            p=dat.find(b,p,hi)
            if p<0: break
            dat[p:p+len(b)]=mac(k).ljust(len(b),bytes([255]));c+=1
            p+=len(b)
    for i in range(fo('BTL',0xcfa3a),fo('BTL',0xcfbf0)):
        if dat[i]==0x71: dat[i]=0xff
    print('전투 라벨',c)
def disc(write_at,FL):
    # 기본 동료 이름 (ROM 1B0000 압축블록 안)
    e=lambda s:codec.enc(s);N=names.PC
    old=bytes.fromhex('8edeba2200bce522da2800dacc8a2e00de48893308' '8aae1208aeacd6400004fdfe450896da40e566')
    p=rom.find(old,0x1b0000);assert p>0
    new=e(N[0])+b'\x22\x00'+e(N[1])+b'\x91'+b'\x27\x08'+e(N[2])+b'\0\x2e\x00'+e(N[3])+b'\x33\x08'+b'\x88'+e(N[4])+b'\x3a\x00'+e(N[5])+b'\x40\x00'+b'\x04'+e(N[6])+b'\x45\x08'+e(N[7])+b'\0\0'
    assert len(new)==len(old),(len(new),len(old))
    write_at(FL['/ROM.BIN'][0],p,new)
    import mcpatch; mcpatch.install(write_at,FL)
    import gfxtxt; gfxtxt.install(write_at,FL)
    import staff,title,glob,pickle
    write_at(FL['/GAME2/STAFF.BIN'][0],0,staff.build())
    import endpic; write_at(FL['/IMAI/ENDPICS.BIN'][0],0,endpic.build())
    write_at(FL['/IMAI/MC_READ.TIM'][0],0,title.build())
    for f in glob.glob('work/movies_*.pkl'):          # tools/movies.py 로 생성
        for l,b in pickle.load(open(f,'rb')).items(): write_at(l,0,b)
