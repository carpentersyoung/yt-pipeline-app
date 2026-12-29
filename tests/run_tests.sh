#!/usr/bin/env bash
# 좌표 게이트와 개인정보 게이트가 실제로 막는지 확인한다.
# 기대: 통과 2건은 exit 0, 막아야 하는 3건은 exit 1, 설정 없는 경우 exit 2.
set -u
cd "$(dirname "$0")/.."
fail=0

check() { # 이름, 기대코드, 실제코드
  if [ "$2" = "$3" ]; then echo "  OK   $1 (exit $3)"; else echo "  FAIL $1 (기대 $2, 실제 $3)"; fail=$((fail+1)); fi
}

echo "[1] 설정에서 화면 데이터 만들기"
python3 tools/build_data.py >/dev/null && echo "  OK   build_data" || { echo "  FAIL build_data"; fail=$((fail+1)); }

echo "[2] 테스트 프레임 만들기"
python3 tools/make_test_frames.py >/dev/null && echo "  OK   make_test_frames" || { echo "  FAIL make_test_frames"; fail=$((fail+1)); }

echo "[3] 좌표 게이트"
python3 tools/check_card_layout.py --frame tests/frames/good_card.png --template card >/dev/null; check "카드 정상" 0 $?
python3 tools/check_card_layout.py --frame tests/frames/bad_card_no_photo.png --template card >/dev/null; check "카드 사진 없음" 1 $?
python3 tools/check_card_layout.py --frame tests/frames/bad_card_shifted.png --template card >/dev/null; check "카드 사진 밀림" 1 $?
python3 tools/check_card_layout.py --frame tests/frames/good_photo.png --template photo >/dev/null; check "사진 정상" 0 $?
python3 tools/check_card_layout.py --frame tests/frames/bad_photo_subtitle_low.png --template photo >/dev/null; check "자막 안전구역 밖" 1 $?
# v10 파일럿 결함 2건: 헤드라인 색 순서 뒤집힘, 캡션 필 두 줄
python3 tools/check_card_layout.py --frame tests/frames/bad_card_headline_swapped.png --template card >/dev/null; check "헤드라인 색 순서 뒤집힘" 1 $?
python3 tools/check_card_layout.py --frame tests/frames/bad_card_caption_two_lines.png --template card >/dev/null; check "캡션 필 두 줄" 1 $?
# 자막 위치: 카드 아래 띠에 있어야 하고, 사진 위에만 있으면 막는다
python3 tools/check_card_layout.py --frame tests/frames/good_card_sub.png --template card_sub >/dev/null; check "카드 아래 자막 정상" 0 $?
python3 tools/check_card_layout.py --frame tests/frames/bad_card_sub_on_photo.png --template card_sub >/dev/null; check "자막이 사진 위에만" 1 $?
# 렌더 기록의 자막 좌표 검사(v13은 subtitle_center_y 0.855 고정)
cat > /tmp/_render_ok.json <<'J'
{"subtitle_center_y": 0.855}
J
cat > /tmp/_render_bad.json <<'J'
{"subtitle_center_y": 0.60}
J
python3 tools/check_card_layout.py --frame tests/frames/good_card_sub.png --template card_sub --render-json /tmp/_render_ok.json >/dev/null; check "자막 좌표 띠 안" 0 $?
python3 tools/check_card_layout.py --frame tests/frames/good_card_sub.png --template card_sub --render-json /tmp/_render_bad.json >/dev/null; check "자막 좌표 띠 밖" 1 $?
python3 tools/check_card_layout.py --frame tests/frames/good_card.png --template card --render-json /tmp/_render_bad.json >/dev/null; check "카드 템플릿도 좌표 검사" 1 $?

echo "[4] 실제 기준 프레임 (대표님 채널 카드)"
if [ -f reference/reference-card.png ]; then
  python3 tools/check_card_layout.py --frame reference/reference-card.png --template card >/dev/null; check "기준 카드" 0 $?
else
  echo "  SKIP 기준 카드 (reference/reference-card.png 없음)"
fi

echo "[5] 개인정보 게이트"
python3 tools/check_privacy.py --text "이 문장은 안전합니다" >/dev/null; check "위반 없음" 0 $?
# 실제 개인정보를 테스트 파일에 넣지 않는다. 임시 목록을 만들어 게이트가 막는지만 본다.
cat > /tmp/_pp_test.json <<'J'
{"patterns":[{"name":"테스트_전화","pattern":"010-?1234-?5678"}]}
J
python3 tools/check_privacy.py --private /tmp/_pp_test.json --text "연락처 010-1234-5678" >/dev/null; check "전화번호 차단" 1 $?
python3 tools/check_privacy.py --private /tmp/_pp_test.json --text "연락처 010-9999-9999" >/dev/null; check "다른 번호 통과" 0 $?
if [ -f config/privacy.private.json ]; then
  mv config/privacy.private.json /tmp/_pp.json
  python3 tools/check_privacy.py --text "아무거나" >/dev/null; check "목록 없으면 막힘" 2 $?
  mv /tmp/_pp.json config/privacy.private.json
else
  echo "  SKIP 목록 없음 케이스 (이미 목록이 없음)"
fi

echo "[6] 승인 기록 모으기 (파일 이름 규칙 포함)"
rm -rf /tmp/appr_test /tmp/appr_out.json
mkdir -p /tmp/appr_test
cat > "/tmp/appr_test/approval_towel_v9_2_반려_20261229-1658.json" <<'J'
{"episode":"수건 그냥 잘 늙어가자꾸나","episode_key":"towel_v9","cut":2,"action":"반려","memo":"자막 3줄","actor":"대표님","at":"2026-12-29 16:58"}
J
cat > /tmp/appr_test/bad.json <<'J'
{"episode":"X","cut":0,"action":"보류","actor":"","at":""}
J
python3 tools/import_approvals.py --in "/tmp/appr_test/approval_towel_v9_2_반려_20261229-1658.json" --out /tmp/appr_out.json >/dev/null; check "규칙에 맞는 이름" 0 $?
python3 tools/import_approvals.py --in /tmp/appr_test/bad.json --out /tmp/appr_out.json >/dev/null; check "형식 오류 기록" 1 $?
# 내용은 맞지만 이름이 규칙과 다른 경우도 막는다
cp "/tmp/appr_test/approval_towel_v9_2_반려_20261229-1658.json" /tmp/appr_test/wrong_name.json
python3 tools/import_approvals.py --in /tmp/appr_test/wrong_name.json --out /tmp/appr_out.json >/dev/null; check "이름 규칙 위반" 1 $?

echo "[7] mp4에서 컷 프레임 뽑아 게이트 걸기"
if command -v ffmpeg >/dev/null 2>&1; then
  ffmpeg -v error -y -loop 1 -i tests/frames/good_card.png -t 2 -r 30 -pix_fmt yuv420p /tmp/good_card.mp4 2>/dev/null
  ffmpeg -v error -y -loop 1 -i tests/frames/bad_card_no_photo.png -t 2 -r 30 -pix_fmt yuv420p /tmp/bad_card.mp4 2>/dev/null
  python3 tools/extract_cut_frames.py --video /tmp/good_card.mp4 --times 1.0 --template card --out /tmp/cf_good >/dev/null; check "카드 컷 통과" 0 $?
  python3 tools/extract_cut_frames.py --video /tmp/bad_card.mp4 --times 1.0 --template card --out /tmp/cf_bad >/dev/null; check "카드 컷 막힘" 1 $?
else
  echo "  SKIP ffmpeg 없음"
fi

echo "[8] v14 리치 템플릿 규칙"
python3 - <<'PY'
import json, sys
r = json.load(open('config/rules.json', encoding='utf-8'))
v = r.get('rich_template_v14', {}).get('rules', {})
need = ['broll_min_cuts', 'sfx', 'number_popup', 'visual_source_order', 'pacing', 'hook', 'subtitle']
missing = [k for k in need if k not in v]
gc = r.get('rich_template_v14', {}).get('gate_candidates', [])
if missing:
    print("  FAIL v14 규칙 없음:", ", ".join(missing))
else:
    print("  OK   v14 규칙 7항목 있음")
if not gc:
    print("  FAIL 게이트 후보 없음")
else:
    print(f"  OK   게이트 후보 {len(gc)}개 (하드페일 예정)")
sys.exit(0 if not missing and gc else 1)
PY
[ $? -eq 0 ] || fail=$((fail+1))

echo
if [ "$fail" -eq 0 ]; then echo "전체 통과"; exit 0; else echo "실패 $fail 건"; exit 1; fi
