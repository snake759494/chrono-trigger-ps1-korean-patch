"""한글 문자코드표 + 폰트 + 이름표 생성"""
import sys,glob,re,collections,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import names,systr
from PIL import Image,ImageDraw,ImageFont
FIX=[('노르슈테인 베켈러','노르슈틴 베켈러'),('도펠','도플'),('아니오','아니요'),('오우간','오우건')]
def load_tr():
    T={}
    for f in sorted(glob.glob('work/tr/out_*.txt')):
        for l in open(f,encoding='utf8'):
            l=l.rstrip('\n')
            if '\t' in l:
                k,v=l.split('\t',1)
                for a,b in FIX: v=v.replace(a,b)
                T[k]=v
    return T
TR=load_tr()
LABEL=[]           # 0x4E 매크로 라벨
def label(s):
    if s not in LABEL: LABEL.append(s)
    return LABEL.index(s)
import labels       # 라벨 문자열 등록
for s in labels.ALL: label(s)
cnt=collections.Counter()
def han(s): return [c for c in s if '가'<=c<='힣' or ''<=c<'']
for v in list(TR.values())+[x for d in systr.S.values() for x in d.values()]+names.ITEM+names.TECH+list(names.MON.values())+LABEL+systr.PLACE: cnt.update(han(re.sub(r'\{[^}]*\}','',v)))
pc=set(''.join(names.PC))
for c in pc: cnt[c]+=100000
# 이름에 쓸 수 있는 1바이트: 0x80~0xE4 (101)
order=[c for c,_ in sorted(cnt.items(),key=lambda x:(-x[1],x[0]))]
S1=list('가간개거건것게겠고공구군그기까나내너네노는니님다대데도드들디라란래러려로루르를리마만말면명모무물버보부분비사상서세소수스습시신실아안야어없었에여오왕요우위으은을의이인일있자장저전정제주지카크키타트하한해')   # 세이브 호환: 고정 (바꾸지 말 것)
assert len(S1)==101 and set(''.join(names.PC))<=set(S1)
rest=[c for c in order if c not in S1]
E={c:bytes([0x80+i]) for i,c in enumerate(S1)}
menu0=set(''.join(han(''.join(names.ITEM+names.TECH+LABEL))))
S2=[c for c in rest if c not in menu0][:34];rest=[c for c in rest if c not in S2]
for i,c in enumerate(S2): E[c]=bytes([0x50+i])
E[' ']=b'\x72'
E.update({'　':b'\xff','.':b'\xf0',',':b'\xf9','!':b'\xe9','?':b'\xeb','…':b'\xe7','「':b'\xfa','『':b'\xee','』':b'\xef',':':b'\xfb','~':b'\xfc','/':b'\xed','-':b'\xe5'})
for i in range(10): E[str(i)]=bytes([0x73+i])
for c,b in zip('ABYLRHMP',range(0xf1,0xf9)): E[c]=bytes([b])
for c,b in zip('XEG',(0x7d,0x7e,0x7f)): E[c]=bytes([b])
menu=set(''.join(han(''.join(names.ITEM+names.TECH+LABEL))))
two=[c for c in rest if c in menu]+[c for c in rest if c not in menu]
allc=set(''.join(re.sub(r'\{[^}]*\}','',v) for v in list(TR.values())+[x for d in systr.S.values() for x in d.values()]+names.ITEM+names.TECH+list(names.MON.values())+LABEL+systr.PLACE+['A.D.BC만? ']))
two+=sorted(c for c in allc if c not in E and c not in two)
two=[c for c in two if c not in E]
# 메뉴 오버레이가 쓰는 글자를 앞에: MENU 글꼴은 여기까지만 싣고 남는 자리에 작은 글꼴을 둔다
_strip=lambda v:re.sub(r'\{[^}]*\}','',v)
mneed=set(' '+''.join(_strip(v) for k,d in systr.S.items() if k not in(0xcd000,0xeef11) for v in d.values())+''.join(names.ITEM+names.TECH+LABEL)+''.join(_strip(v) for k,v in TR.items() if k.startswith('1EE')))
mon=set(han(''.join(names.MON.values())))
bneed=set(''.join(_strip(v) for k,d in systr.S.items() if k in(0xcd000,0xeef11,0xc2e3f,0xc3800) for v in d.values()))
_k=lambda c:0 if c in menu else 1 if c in mon else 2 if c in mneed and c in bneed else 3 if c in mneed else 4 if c in bneed else 5
two.sort(key=_k)
n=1
for c in two:
    if n&255==0: n+=1
    E[c]=bytes([0x40+(n>>8),n&255]); n+=1
NGL=0x100+n-0x48      # 글리프 수
SUB={'」':'』'}
PLAIN={v:k for k,v in E.items()}
def slot(b):
    return b[0]-0x48 if len(b)==1 else 0x100-0x48+((b[0]-0x40)<<8|b[1])
def enc(s,name2=False):
    o=bytearray();i=0;last=False
    for t in re.findall(r'\{[0-9A-F]+\}|.',s,re.S):
        if t[0]=='{': o+=bytes.fromhex(t[1:-1])
        else: o+=E[t]
    return bytes(o)
_f=ImageFont.truetype('work/fonts/Galmuri11.ttf',12)
ADV={' ':5,'　':12,'.':5,',':5,'!':5,':':6,"'":5,'「':8,'…':12,'(':7,')':7,'-':8,'~':9,'/':8,'?':8,'%':10,'+':8,'=':8,'·':6,'"':7,'」':8}
EXTRA={0xe6:'ィ',}
def glyph(ch):
    if ch==' ': return [0]*11,4
    im=Image.new('L',(16,14));d=ImageDraw.Draw(im)
    x=1 if ch in '.,!:' else 0
    d.text((x,-(ch==',')),ch,font=_f,fill=255)
    rows=[]
    for y in range(1,12):
        v=0
        for X in range(11): v=v<<1|(im.getpixel((X,y))>127)
        rows.append(v)
    if '가'<=ch<='힣': a=12
    elif ch in ADV: a=ADV[ch]
    elif ch.isascii():
        w=max((11-((r&-r).bit_length()-1) for r in rows if r),default=4); a=min(12,w+2)
        if ch.isdigit(): a=8
    else: a=12
    return rows,a
NMENU=max(slot(b) for c,b in E.items() if c not in two or _k(c) in(0,2,3))+1
NBTL=max(slot(b) for c,b in E.items() if c not in two or _k(c) in(0,1,2,4))+1
NLAB=max(slot(b) for c,b in E.items() if c not in two or _k(c)<1)+1
NHUD=max(slot(b) for c,b in E.items() if c not in two or _k(c)<2)+1   # 이름·라벨 글자의 끝
_f9=ImageFont.truetype('work/fonts/Galmuri9.ttf',10)
# 상점 '사기/팔기': 원본 두 글자 폭(16px)에 맞춘 8px 글자를 10px 조각 두 개로
TIGHT={'':('사기',0),'':('사기',10),'':('팔기',0),'':('팔기',10)}
_f7=ImageFont.truetype('work/fonts/Galmuri7.ttf',8)
def small(first,n,pack=False):
    """메뉴 목록용 9px 글꼴 (16바이트, 11x11비트)"""
    out=bytearray(n*16)
    for ch,b in E.items():
        s=slot(b)-first
        if not 0<=s<n: continue
        im=Image.new('L',(16,14));d=ImageDraw.Draw(im);d.fontmode='1'
        if ch in TIGHT:
            t,x=TIGHT[ch];d.text((-x,1),t,font=_f7,fill=255);d.rectangle((10,0,15,13),fill=0)
        else: d.text((0,0),ch,font=_f9,fill=255)
        v=0
        K=9 if pack else 11                 # pack: 9x9비트 11바이트
        for y in range(1,K+1):
            for X in range(K): v=v<<1|(im.getpixel((X,y))>127)
        if pack: out[s*11:s*11+11]=(v<<7).to_bytes(11,'big')
        else: out[s*16:s*16+16]=(v<<7).to_bytes(16,'big')
    return bytes(out[:n*11] if pack else out)
def fontdata(fine=True):
    out=bytearray(NGL*16)
    def put(b,ch):
        rows,a=glyph(ch);v=0
        for r in rows: v=v<<11|r
        if fine!=1: a={' ':8,' ':4}.get(ch,12) if fine else 12   # 메뉴 설명문은 4px 단위만 가능
        v=v<<7|a
        s=slot(b);out[s*16:s*16+16]=v.to_bytes(16,'big')
    for ch,b in E.items(): put(b,ch)
    return bytes(out)
def namepool():
    """오프셋표 u16 (문자열풀 기준), 풀. 카테고리: 4C item 4D tech 4E label 4F monster"""
    cats=[names.ITEM,names.TECH,LABEL,[names.MON.get(i,'') for i in range(251)]]
    base=[];off=[];pool=bytearray();seen={}
    for L in cats:
        base.append(len(off))
        for s in L:
            b=enc(s);r=bytes([len(s)])+b+b'\0'
            if r not in seen: seen[r]=len(pool);pool+=r
            off.append(seen[r])
    return base,off,bytes(pool)
if __name__=='__main__':
    b,o,p=namepool()
    print('glyphs',NGL,NGL*16,'pool',len(p),'off',len(o)*2,'total',NGL*16+len(p)+len(o)*2,'of 27648')
    print(''.join(S1));print('메뉴용 2바이트',sum(c in menu for c in two),'기호',[c for c in two if not '가'<=c<='힣'])
