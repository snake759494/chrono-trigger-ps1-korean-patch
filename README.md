# 크로노 트리거 (PS1) 비공식 한글패치

PS1 일본판 **クロノ・トリガー (Chrono Trigger, SLPS-02430)** 비공식 한국어 패치입니다. 이 저장소에는 제작 도구와 기술 문서만 있고, 패치 파일(xdelta)은 [Releases](../../releases)에서 받을 수 있습니다. 게임 원본·일본어 대사 원문·대사 번역 대본은 포함하지 않습니다.

![오프닝](docs/images/01_opening.png)

## 게임 소개

『크로노 트리거』는 스퀘어가 1995년 슈퍼 패미컴으로 내고, 1999년 PS1으로 이식한 RPG입니다. 건국 천 년 축제에서 일어난 텔레포트 장치 사고를 계기로 소년 **크로노**와 동료들이 원시·고대·중세·현대·미래를 오가며, 별을 멸망시키는 **라보스**에 맞섭니다. PS1판에는 토리야마 아키라의 캐릭터가 움직이는 애니메이션 동영상과 영화관·음악실·도감 등 부록 모드가 추가되었습니다.

## 적용 방법
1. 아래 해시와 일치하는 **원본 `.bin`/`.cue`** (데이터 트랙 1개, MODE2/2352)를 준비합니다. (CHD·PBP·ECM 등으로 변환한 이미지에는 적용할 수 없습니다.)
   - PowerShell: `Get-FileHash -Algorithm MD5 -LiteralPath '.\Chrono Trigger (Japan).bin'`
2. xdeltaUI 같은 도구로 xdelta를 적용합니다. (Patch = xdelta, Source File = 원본 BIN, Output File = 새 파일명)
   - 명령줄:
     ```
     xdelta3 -d -s "Chrono Trigger (Japan).bin" ChronoTrigger_PS1_KO_v1.7.xdelta "Chrono Trigger (Korean).bin"
     ```
3. 원본 `.cue` 를 복사해 이름을 바꾸고 `FILE "..."` 줄을 새 `.bin` 파일명으로 고칩니다.
4. 만들어진 `.cue` 를 DuckStation 등 PS1 에뮬레이터에서 실행합니다.

| 항목 | 값 |
| --- | --- |
| 원본 BIN 크기 | 610,367,520 바이트 |
| 원본 BIN MD5 | `0be6248b5164491a4c3c44dd4beba78e` |
| 원본 BIN SHA-1 | `af9a47c3aaf72581c1d57eb23b52b7124e47d429` |
| xdelta 크기 | 22,103,659 바이트 |
| xdelta SHA-256 | `a4b9f006e06fcc1f3330491d1088422de9ffdfa6ad95b3a2498c1c5ced5d9d73` |
| 결과 BIN MD5 | `d5ac4dd0776573b65bcc09ef93d34875` |
| 결과 BIN SHA-256 | `4ed3702376be8bb5e8c4b6475e4c6d9d826e7bb1677cb85fd61594ca26221de1` |

## 주의
- 원본에서 만든 **상태저장(세이브 스테이트)** 은 불러오지 마세요. 글꼴과 문자열 배치가 달라 글자가 깨집니다.
- 일본판 메모리 카드 세이브를 이어서 쓰면 동료 이름이 깨져 보일 수 있습니다. 새 게임으로 시작하는 것을 권합니다.
- xdelta는 압축하지 않은 형식이라 파일이 큽니다.

## 한글화 내용
- 이벤트 대사 약 4,400개 직접 번역
- 메뉴·전투·상점·저장 화면, 아이템·장비·기술·몬스터 이름과 설명, 이름 입력판
- 필드·△ 메뉴에서 셀렉트 버튼으로 여는 게임 안 치트 메뉴
- 부록 모드의 메뉴·설명·도감 이름, 엔딩 그림 속 대사, 스태프 롤
- 전투 모드 선택, 시대 선택, 한자 아이콘 등 그림 글자 (원본 위치·크기 측정 후 맞춤)
- 동영상 한글 자막, 타이틀·오프닝 로고 곁의 작은 「크로노 트리거」 표기
- 글꼴: 갈무리(대사·메뉴), 나눔스퀘어 네오(그림 글자·스태프 롤·자막), 서울한강체(로고 곁 표기 등)

## 그대로 둔 것
- 원래 영문인 로고·간판·The End, HP/MP/LV/EXP 같은 약어
- 음성·음악

## 검증 범위
mednafen PSX 코어에서 확인했습니다. 이벤트 대사 4,370개를 실제 대사창에 띄워 넘침·깨짐이 없는지 검사했고, 맵 전체를 순간이동으로 돌며 메뉴·상점·전투·부록 화면을 점검했습니다. 처음부터 엔딩까지 정상적인 순서로 완주하지는 않았고, 실기에서는 확인하지 못했습니다. 문제를 발견하면 Issues에 알려 주세요.

## 스크린샷
| | |
| --- | --- |
| ![타이틀](docs/images/02_title.png) | ![전투 모드](docs/images/03_mode.png) |
| ![대사](docs/images/04_dialogue.png) | ![대사](docs/images/05_dialogue2.png) |
| ![전투](docs/images/06_battle.png) | ![전투 커맨드](docs/images/07_battle2.png) |
| ![상태](docs/images/08_status.png) | ![상점](docs/images/09_shop.png) |
| ![부록](docs/images/10_extra.png) | |

## 문서
- [CHANGELOG.md](CHANGELOG.md) — 변경 기록
- [docs/TECHNICAL.md](docs/TECHNICAL.md) — 파일 형식과 한글화 방법
- [docs/BUILD.md](docs/BUILD.md) — 직접 빌드하는 방법
- [docs/FONT_CREDITS.md](docs/FONT_CREDITS.md) — 글꼴
- [RIGHTS.md](RIGHTS.md) — 권리 및 외부 자료
