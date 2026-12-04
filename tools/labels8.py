"""32바이트 슬롯 8x8 라벨 추출"""
import re,sys,os,struct
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ctxt import C
def slots(n):
    d=open('work/ext/GAME2/%s.BIN'%n,'rb').read();o={}
    # 기준: 'ニューゲーム' 또는 'なし' 위치의 32바이트 격자
    anchor=d.find(bytes.fromhex('b397')+b'\0'*20)
    if anchor<0: return o
    for dr in(-32,32):
        a=anchor if dr>0 else anchor-32
        gap=0
        while 0<=a<len(d)-32 and gap<24:
            s=d[a:a+32];b=s.split(b'\0')[0]
            ok=len(b)<32 and not any(s[len(b):]) and all(x>=0x40 or x in range(0x20,0x40) for x in b)
            if not ok: break
            if b: o[a]=b;gap=0
            else: gap+=1
            a+=dr
    return dict(sorted(o.items()))
def txt(b): return ''.join(C.get(x,'<%02x>'%x) if x>=0x40 else '<%02x>'%x for x in b)
if __name__=='__main__':
    al={}
    for n in('MC_READ','MC_WRITE','MC_SYSTM','SYSDEMO','OMAKE'):
        s=slots(n);print(n,len(s),hex(min(s)) if s else '',hex(max(s)) if s else '')
        for a,b in s.items(): al.setdefault(txt(b),[]).append(n[:5])
    print(len(al))
    print(' '.join('%s'%k for k in al))
KO={'なし':'없음','たいこのけん':'태고의 검','きば、つの、はね　／　2':'송곳니, 뿔, 깃털 /2','はね、はなびら　／　2':'깃털, 꽃잎 /2','くすり':'약','ぶき':'무기','ぼうぐ':'방어구','アクセサリー':'액세서리','そのほか':'기타','なまえ':'이름','ちから':'힘','まもり':'방어','ねだん':'가격','かいね':'구입가','つぎへ':'다음','もどる':'뒤로','タイトルへもどる':'타이틀로','けってい':'결정','キャンセル':'취소','わざいちらん':'기술 목록','こうりゃく':'공략','みる':'보기','じょうけん':'조건','コメント':'코멘트','えんそう':'연주','ていし':'정지','ぜんたい':'전체','さいせい':'재생','ステータス':'능력치','かくだい':'확대','ヘルプ':'도움말','エンディング':'엔딩','モンスター':'몬스터','ボス':'보스','アイテム':'아이템','わざ':'기술','ムービー':'동영상','イラスト':'그림','マップ':'지도','クロノ':'크로노','マール':'마르','ルッカ':'루카','ロボ':'로보','カエル':'개구리','エイラ':'에이라','魔王':'마왕','クロノ／魔王':'크로노/마왕','マール／魔王':'마르/마왕','マール／カエル':'마르/개구리','ルッカ／魔王':'루카/마왕','ニューゲーム':'새 게임','スロット1':'슬롯 1','スロット2':'슬롯 2','おまけ':'부록','すすむ':'진행','ワールドマップへ':'월드맵으로','タイトルへ':'타이틀로','アイテムいちらんへ':'아이템 목록으로','ロードしないでみる':'그냥 보기','システムファイルってなに？':'시스템 파일이 뭐지?','つよくてニューゲーム':'강한 채로 새 게임','セーブかいすう':'저장','ーーーー':None,'ーーーーー':None}
def ko(t):
    if t in KO: return KO[t]
    import names
    from ctxt import rom
    for i in range(1,242):
        b=rom[0xc0b5e+9*i+1:0xc0b5e+9*i+9].rstrip(b'\xff')
        if txt(b)==t and names.ITEM[i]: return names.ITEM[i]
    return None
CORE=['ニューゲーム','スロット1','スロット2','おまけ','すすむ','もどる','ロードしないでみる','システムファイルってなに？','けってい','キャンセル','つぎへ','なし']
