"""동영상 한글 자막: 엔딩 스태프 롤·자막 교체(글자 없는 ENOSP 영상 바탕), 오프닝 로고 옆 작은 한글 제목
결과는 work/movies.pkl {lba: 2048B}"""
import sys,os,struct,pickle
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, mdec as MD, mdecimg as MI, movsub2 as M, iso
from PIL import Image,ImageDraw,ImageFont
SRC='Chrono Trigger (Japan).bin'
FL={n:(l,s//2048) for n,l,s,_,_ in iso.Disc(SRC).walk()}
M.CH[0]=1
BOLD='NanumSquareNeo-dEb.ttf';SER='SeoulHangangEB.ttf'
def frames(n):
    l,s=FL['/MOVIE/%s.STR'%n]
    with open(SRC,'rb') as f: yield from enumerate(M.frame_sectors(f,l,s))
def layer(items):
    """items: (글, x, y, 크기, 글꼴, 정렬) → 채움, 외곽선"""
    S=4;W,H=320*S,240*S
    a=Image.new('L',(W,H));b=Image.new('L',(W,H));da=ImageDraw.Draw(a);db=ImageDraw.Draw(b)
    for t,x,y,sz,fn,an in items:
        f=ImageFont.truetype(fn,int(sz*S))
        da.text((x*S,y*S),t,font=f,fill=255,anchor=an)
        db.text((x*S,y*S),t,font=f,fill=255,anchor=an,stroke_width=int(1.8*S),stroke_fill=255)
    r=lambda i:np.asarray(i.resize((320,240),Image.LANCZOS),float)/255
    return r(a),r(b)
def overlay(buf,nsec,items,alpha,fill=(255,255,255),edge=(0,0,0),dim=None):
    h,bl=MD.decode_frame(buf,1800);q=h['qscale']
    img=MI.decode_image(bl,320,240,q).astype(float)
    F,O=layer(items)
    if edge is not None: o=(O*alpha)[...,None];img=img*(1-o)+np.array(edge,float)*o
    f=(F*alpha)[...,None];img=img*(1-f)+np.array(fill,float)*f
    ys,xs=np.where((O if edge is not None else F)>0.01)
    comp=np.clip(img,0,255).astype(np.uint8)
    T=sorted({(y//16,x//16) for y,x in zip(ys,xs)})
    for tc,td,km in ((64,0,99),(40,1,99),(24,1,99),(20,1,40),(14,2,28),(10,2,20),(10,2,14),(8,3,9),(6,3,5)):
        base=[b if len(b['ac'])<=km else dict(dc=b['dc'],ac=b['ac'][:km]) for b in bl]
        for my,mx in T:
            i=(mx*15+my)*6;base[i:i+6]=MI.encode_macroblock(comp[my*16:my*16+16,mx*16:mx*16+16],q,td,tc)
        bs=MD.encode_blocks(base,q,2)
        if len(bs)<=nsec*M.PAY: return bs
    raise Exception('용량 초과')
OUT={}
def emit(n,secs,bs):
    l,_=FL['/MOVIE/%s.STR'%n]
    with open(SRC,'rb') as f:
        for k,si in enumerate(secs):
            f.seek((l+si)*2352+24);s=bytearray(f.read(2048))
            c=bs[k*M.PAY:(k+1)*M.PAY];s[32:]=c.ljust(M.PAY,b'\0')
            struct.pack_into('<I',s,12,len(bs));s[0x14:0x1c]=bs[:8]
            OUT[l+si]=bytes(s)
def replace(n,clean,ev,pad=14):
    """ev: [(f0,f1,함수(frame)->(items,alpha))]. 구간 안은 글자 없는 프레임으로 교체"""
    g=frames(clean);c=0
    for fi,(secs,info,buf) in frames(n):
        fj,(s2,i2,b2)=next(g);assert fi==fj
        e=next((e for e in ev if e[0]-pad<=fi<e[1]+pad),None)
        if not e: continue
        b=b2[:struct.unpack('<I',struct.pack('<I',i2['nbytes']))[0]]
        items,al=e[2](fi)
        if items and al>0.02: b=overlay(b2,len(secs),items,al)
        assert len(b)<=len(secs)*M.PAY,(n,fi,len(b),len(secs))
        emit(n,secs,b);c+=1
    print(n,'교체',c,flush=True)
def fade(a,b,d=8): return lambda f:max(0,min(1,(f-a)/d,(b-f)/d))
def typed(l1,p1,l2,p2,t0,t1,keys):
    """keys: [(frame, 글자수)] 로 둘째 줄을 점점 표시"""
    def g(f):
        n=0
        for a,b in keys:
            if f>=a: n=b
        it=[(l1,*p1,15,BOLD,'ls')]
        if n: it.append((l2[:n],*p2,15,BOLD,'ls'))
        return it,fade(t0,t1,6)(f)
    return (t0,t1,g)
def esp2():
    replace('ESP2','ENOSP2',[
     typed('1005년,',(50,93),'가르디아 왕국 붕괴',(80,114),138,218,[(160,1),(164,2),(168,3),(172,4),(180,6),(184,7),(192,9),(196,10)]),
     typed('같은 해,',(38,85),'성검 그란드리온 소실',(62,104),276,378,[(296,1),(300,2),(318,4),(322,5),(326,6),(330,7),(334,8),(352,10),(356,11)])])
def op():
    sm=[('크로노 트리거',304,202,13,BOLD,'rs')];big=[('크로노 트리거',212,172,15,SER,'ms')];c=0
    ref=None
    for fi,(secs,info,buf) in frames('OP'):
        if 384<=fi<460:
            h,b=MD.decode_frame(buf,1800);m=MI.decode_image(b,320,240,h['qscale']).mean()
            if fi==400 or ref is None: ref=ref or m
            k=min(1,m/ref); al=min(1,(fi-383)/6)
            v=int(255*k);emit('OP',secs,overlay(buf,len(secs),sm,al,fill=(v,v,v)));c+=1
        elif 2262<=fi<2340:
            h,b=MD.decode_frame(buf,1800);m=MI.decode_image(b,320,240,h['qscale'])[60:70,250:300].mean()
            if m<40: continue
            k=m/235
            emit('OP',secs,overlay(buf,len(secs),big,min(1,(fi-2261)/5)*min(1,k),fill=(int(70*k),int(12*k),int(24*k)),edge=None));c+=1
    print('OP',c,flush=True)
def esp1():
    N=14;R=10
    def ev(a,b,it): return (a,b,lambda f:(it,fade(a,b)(f)))
    def row(x,y,role,name,an):      # 직함+이름 한 줄
        f=ImageFont.truetype(BOLD,N*4);w=f.getlength(name)/4;g=ImageFont.truetype(BOLD,R*4);v=g.getlength(role)/4
        return [(role,x,y,R,BOLD,'ls'),(name,x+v+8,y,N,BOLD,'ls')] if an=='l' else [(name,x,y,N,BOLD,'rs'),(role,x-w-8,y,R,BOLD,'rs')]
    E=[ev(28,106,[('플레이스테이션판 스태프',160,108,15,BOLD,'ms')]),
     ev(143,196,[('이그제큐티브 프로듀서',155,73,R,BOLD,'rs'),('다케치 도모유키',155,92,N,BOLD,'rs'),('사카구치 히로노부',155,111,N,BOLD,'rs')]),
     ev(203,256,row(303,161,'프로듀서','히라타 유스케','r')),
     ev(275,318,row(20,161,'디렉터','가와하라 가쓰요시','l')),
     ev(329,382,[('프로덕션 매니지먼트',299,154,R,BOLD,'rs'),('다니가와 기요미',299,172,N,BOLD,'rs')]),
     ev(480,533,row(18,73,'퍼블리시티','오후지 아키오','l')),
     ev(783,834,row(304,169,'슈퍼바이저','다나카 히로미치','r')+[('가토 마사토',304,189,N,BOLD,'rs')]),
     ev(1152,1206,[('애니메이션 사운드',302,151,R,BOLD,'rs'),('(주)스퀘어 사운즈',302,168,12,BOLD,'rs'),('세키토 쓰요시',302,187,N,BOLD,'rs')]),
     ev(1573,1623,[('애니메이션 제작',20,103,R,BOLD,'ls'),('도에이 애니메이션 주식회사',32,119,12,BOLD,'ls')]+row(200,140,'프로듀서','모리시타 고조','r')+[('요시다 다쓰야',200,160,N,BOLD,'rs')]),
     ev(1660,1706,row(18,71,'미술감독','유키 신조','l')),
     ev(1712,1758,[('캐릭터 디자인',18,160,R,BOLD,'ls'),('작화감독',18,173,R,BOLD,'ls'),('야마무로 다다요시',100,168,N,BOLD,'ls')]),
     ev(1845,1896,row(88,144,'감독','이토 나오유키','l'))]
    replace('ESP1','ENOSP1',E,pad=10)
def m7():
    """자키의 예언 자막 두 줄(어두운 단색 바탕, 기울인 굵은 글씨) → 바탕색으로 지우고 같은 자리에 한글"""
    S=8;c=0;L={}
    for t,cx,base,sz,w in(('당신들 중 누군가 한 명····',157,117,17,236),('죽을 거야, 이제 곧····.',167,125,17,200)):
        f=ImageFont.truetype(BOLD,sz*S);im=Image.new('L',(320*S,240*S));d=ImageDraw.Draw(im)
        sp=(w*S-sum(f.getlength(k) for k in t))/(len(t)-1);sp=min(sp,3.5*S)
        x=cx*S-(sum(f.getlength(k) for k in t)+sp*(len(t)-1))/2
        for k in t: d.text((x,base*S-S),k,font=f,fill=255,anchor='ls');x+=f.getlength(k)+sp
        im=im.transform(im.size,Image.AFFINE,(1,.2,-.2*(base-6)*S,0,1,0),Image.BILINEAR)
        L[base]=np.asarray(im.resize((320,240),Image.LANCZOS),float)[...,None]/255
    for fi,(secs,info,buf) in frames('M7'):
        if not 330<fi<448: continue
        h,bl=MD.decode_frame(buf,1800);q=h['qscale'];img=MI.decode_image(bl,320,240,q).astype(float);g=img.mean(2)
        if abs(np.median(g[60:170])-31)>3 or abs(np.percentile(g[135:200],99)-31)>12: continue
        base=117 if g[103:108,34:52].max()>150 else 125
        bg=np.median(img[60:170].reshape(-1,3),0);comp=img.copy();comp[96:130]=bg
        comp=np.clip(comp*(1-L[base])+255*L[base],0,255).astype(np.uint8)
        for td,km in((0,99),(1,99),(2,40),(2,28),(3,16)):
            b2=[b if len(b['ac'])<=km else dict(dc=b['dc'],ac=b['ac'][:km]) for b in bl]
            for my in range(6,9):
                for mx in range(20):
                    i=(mx*15+my)*6;b2[i:i+6]=MI.encode_macroblock(comp[my*16:my*16+16,mx*16:mx*16+16],q,td,20)
            bs=MD.encode_blocks(b2,q,2)
            if len(bs)<=len(secs)*M.PAY: break
        else: raise Exception('용량 초과')
        emit('M7',secs,bs);c+=1;L.setdefault('f',[]).append(fi)
    print('M7',c,L['f'][0],L['f'][-1],flush=True)
def save():
    import glob
    p='work/movies_%s.pkl'%sys.argv[1];pickle.dump(OUT,open(p,'wb'))
if __name__=='__main__':
    globals()[sys.argv[1]]();save()
