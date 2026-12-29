# 유튜브 제작 파이프라인 웹앱

한 편이 10단계를 지나가는 과정을 한 화면에서 보고, 컷마다 기준 프레임과 비교하고, 승인·반려 기록을 만들 수 있는 정적 웹앱입니다. 서버가 없어도 돌아가고, GitHub Pages에 그대로 올릴 수 있습니다.

- 화면 5칸: 공정 보드 / 컷 보기 / 기준 프레임 좌우 비교 / 규칙표 / 승인·반려
- 숫자와 좌표는 `config/rules.json` 한 곳에만 있습니다. 코드와 화면은 읽기만 합니다.
- 담당 이름은 `config/role_assignments.json` 에만 있습니다.
- 승인 원본은 `team_inbox` 입니다. 이 앱은 기록을 만들기만 하고 저장하지 않습니다.

## 폴더

```
config/            규칙·역할·단계·규칙표·개인정보 목록(비공개)
data/episodes/     실제 렌더·게이트 결과 JSON (컷 수와 측정값의 근거)
app/               화면 (index.html, app.js, styles.css, data/*.js 자동 생성)
tools/             build_data.py, check_card_layout.py, extract_cut_frames.py,
                   check_privacy.py, import_approvals.py, make_test_frames.py
tests/             run_tests.sh (게이트가 실제로 막는지 확인)
reference/         기준 프레임 (대표님 채널 '물건을 못 버리는 진짜 이유' 카드 영역)
```

## 실행

```bash
python3 tools/build_data.py                 # config/*.json → app/data/*.js
python3 -m http.server 8000                 # 그냥 열려면 http://localhost:8000/app/
bash tests/run_tests.sh                     # 게이트가 막는지 확인
```

`file://` 로 열면 브라우저가 캔버스 픽셀 읽기를 막아 비교 화면의 측정표가 나오지 않습니다. 화면 자체는 보이지만 측정은 안 됩니다. 위처럼 로컬 서버로 열거나 GitHub Pages에 올려 쓰세요.

## 좌표 게이트

네이비 3단 카드의 고정 슬롯(머리·사진·꼬리) 좌표는 `config/rules.json` 의 `card.slots` 입니다. 기준은 대표님 채널 영상 '물건을 못 버리는 진짜 이유'(sOrw7hhG0Ik)의 카드 영역을 9:16으로 잘라 정규화한 값입니다.

```bash
python3 tools/check_card_layout.py --frame frame.png --template card
python3 tools/check_card_layout.py --frame frame.png --template photo --json
```

- `card`: 배경 띠가 네이비인지, 사진 패널이 슬롯을 채우고 밖으로 넘치지 않는지, 배지·캡션·출처·꼬리글이 제자리에 있는지 봅니다.
- `photo`: 위 제목 바와 아래 자막 자리에 테두리 있는 흰 글씨가 있는지 봅니다. 자막이 맨 아래 띠로 내려가면 실패합니다. 자막이 아예 없는 컷은 경고로 두고, 필요하면 `photo_template.subtitle_required` 를 `true` 로 바꿉니다.
- 종료 코드: `0` 통과, `1` 어긋남, `2` 사용법·설정 오류. 어긋나면 다음 단계로 넘기지 않습니다.

## mp4에서 컷 프레임 뽑아 게이트 걸기

```bash
python3 tools/extract_cut_frames.py --video a.mp4 --srt a.srt --template auto
python3 tools/extract_cut_frames.py --video a.mp4 --every 3 --template photo --json
```

- `--srt` 가 있으면 자막 한 줄의 가운데 시각을 그 컷의 대표 시각으로 씁니다. 없으면 `--times` 나 `--every` 로 정합니다.
- `--template auto` 는 위 10% 띠와 아래 15% 띠가 모두 네이비면 카드 컷, 아니면 사진 컷으로 봅니다. 애매하면 직접 지정하세요.
- 어긋난 컷이 하나라도 있으면 종료 코드 1입니다. 프레임은 `cut_frames/` 에 남습니다.

측정값으로 잡은 기준(수건 v9 12컷, 대학총회 v12 12컷 실측): 제목 바 흰글씨 0.0077~0.0153 → 기준 0.006, 자막 0.0213~0.0515 → 기준 0.010, 자막 없는 컷 0.0000. 맨 아래 띠는 밝은 사진 내용이 0.0058~0.0134까지 나와 오탐이 있어 0.025로 두었습니다. 이 검사는 거친 편이라 최종 판정은 눈으로 합니다.

## 승인 기록 모으기

```bash
python3 tools/import_approvals.py --in <team_inbox에서 받은 파일 또는 폴더> --dry-run
python3 tools/import_approvals.py --in <경로>
```

형식이 틀린 기록은 따로 모아 보여 주고 종료 코드 1로 끝납니다. 모은 사본은 `data/approvals.json` 이고 화면 ⑤에 표로 나옵니다. 원본은 언제나 `team_inbox` 입니다.

## 개인정보 분리

차단 목록은 코드에 두지 않습니다.

1. `config/privacy.example.json` 을 `config/privacy.private.json` 으로 복사합니다.
2. 실제 목록은 그 비공개 파일에만 넣습니다. 이 파일은 `.gitignore` 에 있어 저장소에 올라가지 않습니다.
3. 목록 파일이 없거나 비어 있으면 `tools/check_privacy.py` 는 통과시키지 않고 `2` 로 끝납니다.
4. 목록은 공개 저장소에도, 공유 폴더에도 두지 않습니다. 각 운영자가 자기 로컬에만 보관합니다.

```bash
python3 tools/check_privacy.py <검사할 파일...>
python3 tools/check_privacy.py --text "확인할 문장"
```

로그에는 어떤 항목이 걸렸는지(이름)만 찍고 실제 값은 찍지 않습니다.

## GitHub Pages에 올리기

1. 저장소를 만듭니다. `config/privacy.private.json` 과 `reference/*.png` 는 올리지 마세요(`.gitignore` 에 있음).
2. `Settings → Pages` 에서 브랜치를 고르고 폴더를 `/` 로 둡니다.
3. 주소는 `https://<계정>.github.io/<저장소>/app/` 입니다.
4. 포크해서 쓰는 사람은 `config/rules.json` 과 `config/role_assignments.json` 만 고치면 됩니다.

## 이 게이트가 못 잡는 것

- 자막이 두 줄을 넘는지, 사진 속 외국 글자, 대사와 사진이 맞는지, 같은 구도가 반복되는지
- 목소리 억양·호흡·끝 처리
- 차단 목록에 없는 이름·주소

이 항목은 지금처럼 사람이 눈과 귀로 봐야 합니다. 화면 5칸의 '한계' 안내에도 같은 내용을 적어 두었습니다.
