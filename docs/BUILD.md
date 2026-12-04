# 직접 빌드하기

## 준비물
- 원본 디스크 이미지 (README의 해시와 일치), 저장소 폴더에 `Chrono Trigger (Japan).bin` / `.cue`
- Python 3.12 이상, `pip install pillow numpy`
- 글꼴: `docs/FONT_CREDITS.md` 참고
- 대사·부록 번역 대본 `work/tr/*.txt` (저장소 미포함)

## 순서
환경 변수 `PYTHONIOENCODING=utf8` 을 설정하고 저장소 폴더에서 실행합니다.

1. 파일 추출: `python tools/extract.py`
2. 동영상 자막: `python tools/movies.py esp1`, `esp2`, `op`, `m7` — 결과는 `work/movies_*.pkl`
3. 이전 결과 `Chrono Trigger (Korean).bin` 과 `work/sectors.txt` 를 지우고 `python tools/build.py`
4. xdelta: `xdelta3 -e -f -s 원본.bin 결과.bin 패치.xdelta`

## 검수 도구
- `tools/host.py` — 헤드리스 libretro(mednafen PSX) 호스트. 환경 변수 `GAME`·`PORT`·`CORE`(코어 DLL)·`SYSDIR`(BIOS 폴더)
- `tools/emu.py`, `tools/play.py` — 버튼 입력·스크린샷·상태저장·맵 순간이동
- `tools/saytest.py` — 모든 이벤트 대사를 실제 대사창에 띄워 화면 저장
