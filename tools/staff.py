"""STAFF.BIN 스태프 롤 이미지(512x128 4bpp TIM 조각) 한글화"""
import struct,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ovl,numpy as np
from PIL import Image,ImageDraw,ImageFont
B=0x800a1f50;T=0x800dcf78-B
def load():
    d=open('work/ext/GAME2/STAFF.BIN','rb').read();L=[];a=T
    while 1:
        p,x=struct.unpack_from('<II',d,a)
        if not p: break
        o,u=ovl.dec(d[p-B:]);L.append((p-B,u,o));a+=8
    return d,L
def px(o):
    r=np.frombuffer(o[64:64+256*128],np.uint8).reshape(128,256);return np.stack([r&15,r>>4],2).reshape(128,512)

L='''플레이스테이션판 스태프
이그제큐티브 프로듀서
다케치 도모유키
사카구치 히로노부
프로듀서
히라타 유스케
디렉터
가와하라 가쓰요시
프로덕션 매니지먼트
다니가와 기요미
퍼블리시티
오후지 아키오
슈퍼바이저
다나카 히로미치
가토 마사토
트랜슬레이션
" TOSE CO., LTD "
오리지널 사운드
미쓰다 야스노리
동영상 제작 스태프
동영상 원안
가와하라 가쓰요시
오후지 아키오
동영상 사운드
(주)스퀘어 사운즈
세키토 쓰요시
애니메이션 제작
도에이 애니메이션 주식회사
프로듀서|모리시타 고조
|요시다 다쓰야
캐릭터 디자인|야마무로 다다요시
작화감독|야마무로 다다요시
미술감독|유키 신조
디지털 합성감독|히로카와 후미오
제작 담당|다카나시 요이치
작화감독 보좌|이데 다케오
|이시카와 신고
|시다 나오토시
원화|요코야마 겐지
|아오시마 가쓰미
|오쓰보 유키오
|사에키 데쓰야
|나가키 다쓰히로
|오제키 노리코
|가마타 히토시
|도미타 요시카즈
|마스다 노부히로
|야마시타 다카아키
|하마스 히데키
동화 체커|데라마에 미호
|이시즈카 가쓰미
동화|사토 교코
|시노하라 에쓰코
|고바야시 미호코
|가와이 도시에
|야마시타 메구미
색채 설정|쓰카다 쓰토무
디지털 마무리|오타니 가즈야
|오하타 시노부
|우치다 모모
|미무로 다카코
|마쓰야마 구미코
특수효과|시모카와 노부히로
디지털 마무리 진행|도이 가쓰히코
배경|요시노 미쓰오
|스와다 마코토
|하나마쓰 유고
|도야마 마리코
미술 진행|다카히사 히로시
|산코 프로덕션
디지털 합성|요시노 가즈히로
|이와사키 아쓰시
편집|고토 마사히로
기록|하라 요시코
녹음|이치카와 오사무
음향효과|아라이 히데노리
제작 진행|모리타 데쓰노부
조감독|도코로 가쓰미
녹음 스튜디오|타박
온라인 편집|TOVIC
제작 협력|도에이 애니메이션
감독|이토 나오유키
품질 관리
(주)스퀘어츠
마스다 히로미
미야케 겐이치
곤도 레이코
고이즈미 시로
시로타 유이치로
협력
나카지마 다이
아나이 다카오
미즈타 나오시
다니오카 구미
호시노 미에코
후지와라 구미코
나카무라 기요미
니시 리에
미우라 히로유키
나이토 도시아키
(주)아사쓰 디케이
(주)케이즈
SPECIAL THANKS
오카미야 미치오
노무라 다다시
이토 유키마사
구라치 도시미
이소가와 유지
기시모토 요헤이
후쿠이 겐이치로
가하라 도시미
오카모토 데쓰야
ALL SQUARE STAFF'''.split(chr(10))
F=ImageFont.truetype('NanumSquareNeo-bRg.ttf',20)     # 원본 글자 높이 20px, 획 2px
def page(lines,bg=0):
    im=Image.new('L',(512,256));d=ImageDraw.Draw(im)
    for i,t in enumerate(lines):
        y=i*24+20
        if '|' in t:
            a,b=t.split('|'); d.text((229,y),a,font=F,fill=255,anchor='rs'); d.text((276,y),b,font=F,fill=255,anchor='ls')
        else: d.text((252,y),t,font=F,fill=255,anchor='ms')
    a=np.asarray(im)
    a=np.select([a<40,a<90,a<150,a<215],[0,3,5,7],9).astype(np.uint8)
    return a
def pack(p): return (p[:,0::2]|p[:,1::2]<<4).astype(np.uint8).tobytes()
def build():
    assert len(L)==113,len(L)
    d,S=load();d=bytearray(d);P=[page(L[i:i+10]) for i in range(0,113,10)]
    # 처음 3장(고정 위치)
    for k,(a,e) in enumerate(((0x11ac,0x3574),(0x3574,0x55bc),(0x55bc,0x7948))):
        o,u=ovl.dec(d[a:]);o=bytearray(o);o[64:64+65536]=pack(P[k]);z=ovl.enc(bytes(o));assert len(z)<=e-a,(k,len(z),e-a);d[a:a+len(z)]=z
    q=S[0][0]
    for i,(a,u,o) in enumerate(S):
        pg=P[3+i//2][(i%2)*128:(i%2)*128+128];o=bytearray(o);o[64:64+32768]=pack(pg)
        z=ovl.enc(bytes(o));z+=bytes(-len(z)%4);d[q:q+len(z)]=z;struct.pack_into('<I',d,T+8*i,B+q);q+=len(z)
    end=S[-1][0]+S[-1][1];print('스태프롤 여유',end-q);assert q<=end+3
    return bytes(d)
if __name__=='__main__': build()
