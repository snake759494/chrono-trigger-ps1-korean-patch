"""OMAKE.BIN 안의 8x8 이름(보스·몬스터·기술·아이템) 목록과 번역"""
import re,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ctxt import rom
import names,labels8
AREA=((0x160,0x1300),(0x3430,0x42c0),(0x4bc0,0x6600),(0x36f00,0x3b800))
EX=dict(x.split('=') for x in '''ほんたい=본체|じょうはんしん=상반신|かはんしん=하반신|グラン／リオン=그란/리온|すで=맨손|けん=검|ラヴォス：さいきょう〜=라보스: 최강|ラヴォス：から〜=라보스: 껍질|カエルおとし=개구리낙하|ビッグトルネード=빅토네이도|シャインソード=샤인소드|レインボウメット=무지개투구|たいようのめがね=태양안경|にじのめがね=무지개안경|だいじん=대신|ヤクラのかぎ=야쿠라열쇠|せんとうキャラそうび=선두 캐릭터 장비|2ばんめキャラそうび=2번째 캐릭터 장비|3ばんめキャラそうび=3번째 캐릭터 장비|カプセルレプリカ=캡슐 복제품|パワーカプセル<2f><33><2f>ハイパーほしにく=파워캡슐, 하이퍼육포|おかね=돈|アトロポスのリボン=아트로포스의 리본|ジャリー：あお〜=자리: 파랑|ジャリー：みどり〜=자리: 초록|オウガンハンマー=오우건 해머|しょくようガエル=식용 개구리|魔王のしもべ：<34><39>〜=마왕의 부하: 마법|魔王のしもべ：けん〜=마왕의 부하: 검|魔王のしもべ：ゆみ〜=마왕의 부하: 활|セーブポイント=세이브 포인트|ボーンナム<33>イド=본남, 이드|ホォーホォー=호오호|ボゥーボゥー=보오보|ドデッカダッタ=도데카닷다|エィユーのたて：なし〜=영웅의 방패: 없음|エィユーのたて：あり〜=영웅의 방패: 있음'''.split('|'))
PAT=re.compile(rb'(?<=\x00)([\x02-\x2f]?)([\x30-\xfe][\x20-\xfe]{1,27})(?=\x00{2})')
def table():
    D={}
    cut=lambda b:b.rstrip(b'\xff').lstrip(b'\x2f')
    for i in range(1,242):
        if names.ITEM[i]: D.setdefault(cut(rom[0xc0b5e+9*i+1:0xc0b5e+9*i+9]),names.ITEM[i])
    for i in range(116): D.setdefault(cut(rom[0xc13e8+8*i:0xc13e8+8*i+8]),names.TECH[i])
    for i,k in names.MON.items(): D.setdefault(cut(rom[0xc6700+8*i:0xc6700+8*i+8]),k)
    return D
def find(d):
    """(오프셋, 아이콘바이트 또는 0, 원문, 원문글자, 번역)"""
    D=table();skip=labels8.slots('OMAKE');o=[]
    for a,b in AREA:
        for m in PAT.finditer(d[a-1:b]):
            p=a-1+m.start();s=m.group(2);ic=m.group(1)[0] if m.group(1) else 0
            if p in skip: continue
            t=labels8.txt(s)
            o.append((p,ic,s,t,EX.get(t) or labels8.KO.get(t) or D.get(s)))
    b=bytes(d[0x6249:0x6268]).split(bytes(1))[0];o.append((0x6248,d[0x6248],b,'','오니마루/주작'))
    o.append((0x168,0,bytes(d[0x168:0x16b]),'','야쿠라'))
    return o
if __name__=='__main__':
    L=find(open('work/ext/GAME2/OMAKE.BIN','rb').read())
    print(len(L),sum(1 for x in L if x[4]))
    print('|'.join('%x %02x %s'%(p,c,t) for p,c,s,t,k in L if not k))
