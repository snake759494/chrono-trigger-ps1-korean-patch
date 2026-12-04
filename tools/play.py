"""헤드리스 에뮬 시험 도구. 서버: GAME=... PORT=46717 python tools/host.py
from play import *  → ww(맵,x,y,story=) 순간이동, t/h 입력, s()/sheet() 화면 모음"""
import sys,struct,os,random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from emu import Emu
from PIL import Image
e=Emu(int(os.environ.get('PORT','46717')));P=[]
_t=os.environ.get('PORT','')[-1:]
def s(t=''):
    p='work/k%s_%d.png'%(_t,len(P));e.shot(p);P.append(p)
def sheet(n='S',cols=4,w=400,h=300):
    r=(len(P)+cols-1)//cols
    S=Image.new('RGB',(cols*w,max(1,r)*h))
    for k,p in enumerate(P): S.paste(Image.open(p).convert('RGB').resize((w-2,h-2)),(k%cols*w,k//cols*h))
    S.save('work/%s.png'%n);P.clear()
def h(b,n,r=0): e(cmd='buttons',hold=b if isinstance(b,list) else [b]);e.run(n);e(cmd='buttons',hold=[]);(r and e.run(r))
def t(b,r=60,n=1):
    for _ in range(n): e.tap(b,4,r)
def save(n): e(cmd='save',path='work/%s.st'%n)
def load(n): e(cmd='load',path='work/%s.st'%n)
def w(a,x): e(cmd='write',addr='%x'%a,hex=x)
def rd(a,n=1): return e.read(a,n)
def cheat(party=(0,1,2),story=None,res=(3,4,5,6)):
    for i in range(7):
        a=0x80020600+0x50*i
        w(a+3,'e703e70363006300');w(a+11,'63631063636363')
    w(0x80020980,''.join('%02x'%x for x in party));r=list(res)+[0x80]*(6-len(res));w(0x80020983,''.join('%02x'%x for x in r))
    w(0x80020c53,'3f420f')
    if story is not None: w(0x80010000,'%02x'%story)
def ww(m,x=8,y=8,story=None,run=420,party=(0,1,2),pre=None,st='all'):
    load(st);cheat(party,story)
    if pre: pre()
    e.tap('a',4,0);n=0
    while rd(0x8002e100,2)==bytes([0xf0,1]) and n<90: e.run(1);n+=1
    w(0x8002e100,struct.pack('<H',m).hex()+('%02x%02x'%(x,y) if x is not None else ''))
    e.run(run)
def world(era,x,y,run=500):
    load('door');e(cmd='buttons',hold=['down']);n=0
    while rd(0x8002e100,2)!=bytes([0xf0,1]) and n<20: e.run(1);n+=1
    e(cmd='buttons',hold=[]);w(0x8002e100,'%02x01%02x%02x'%(0xf0+era,x,y));e.run(run)
def boot():
    """새 게임 → 세계지도 → work/all.st"""
    e.run(1500);t('start',200);t('start',300);t('start',300);t('up');t('a',1000);s();t('a',700)
    t('start',400,3);e.run(3000)
    for r in(300,300,700,300,300,600,300,300,900,300,300): t('a',r)
    s();save('room')
def out():
    load('room')
    h('left',110);h('down',150);h('up',16);h('right',60);e.run(100);h('up',12);h('right',80);e.run(200)
    h('down',60);t('a',120);s();t('a',300,3);t('start',400);s();t('a',150,6)
    h('left',20);h('down',80);h('left',30);h('down',60);e.run(400);s()
    h('up',40);h('left',10);h('up',12);e.run(20);s();save('wmh')
    cheat();its=[i for i in range(1,242) if i not in(90,123,148,188)]
    w(0x80020400,''.join('%02x'%i for i in its));w(0x80020500,'63'*len(its));w(0x80020830,'08'*7);save('all')
