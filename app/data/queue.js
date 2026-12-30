// 자동 생성 파일. 고치지 말고 config/*.json 을 고친 뒤 tools/build_data.py 를 다시 실행하세요.
window.APP_QUEUE = {
 "updated_at": "2026-12-30 11:50",
 "note": "여러 영상 작업을 한 줄씩 쌓는 큐. status 는 칸(KPI) 분류, state 는 화면에 그대로 보이는 사실 문구다. 이 파일만 고치면 화면이 따라온다.",
 "jobs": [
  {
   "id": "towel_v13",
   "channel": "justagewell",
   "title": "수건, 언제 버릴까 (v13)",
   "stage": 9,
   "status": "진행 중",
   "state": "공개 승인 대기",
   "owner": "영상",
   "updated_at": "2026-12-30 11:50",
   "note": "완성·게이트 PASS. 공개는 대표님 확인 대기",
   "next": "공개 승인 후 게시 영수증 첨부",
   "link": {
    "label": "영상 보기",
    "url": "https://drive.google.com/file/d/1TtQtTx9oyV3IPlTravJ5mivELMRYXd99/view"
   },
   "file": "20261229_피클최종_쇼츠_파일럿_수건_v13_1080x1920.mp4"
  },
  {
   "id": "campus_v15",
   "channel": "세상돌아가는꼴tv",
   "title": "대학총회 (v15)",
   "stage": 9,
   "status": "진행 중",
   "state": "검수 대기(PASS)",
   "owner": "영상",
   "updated_at": "2026-12-30 11:46",
   "note": "기술 게이트 PASS · hook 첫 줄 보강본",
   "next": "최종 검수 후 공개 승인 요청",
   "link": {
    "label": "영상 보기",
    "url": "https://drive.google.com/file/d/13fKwWK6hzZjB54R2tnKeQji-bzA-fEyx/view"
   },
   "file": "20261230_피클최종_쇼츠_대학총회_v15_1080x1920.mp4"
  },
  {
   "id": "cartax_v16",
   "channel": "돈이닿는곳",
   "title": "자동차세 연납 (v16)",
   "stage": 6,
   "status": "진행 중",
   "state": "검수 대기",
   "owner": "영상",
   "updated_at": "2026-12-30 11:46",
   "note": "v15 수치 모순(5% vs 4.58%) 적발 → v16 재렌더 중",
   "next": "v16 렌더 후 좌표·수치 게이트",
   "link": {
    "label": "v15 영상(참고)",
    "url": "https://drive.google.com/file/d/1OFnrnHvmEuK5DMaZroszJ-VhBAU1oQc3/view"
   },
   "file": "20261230_피클최종_쇼츠_자동차세_v15_1080x1920.mp4"
  },
  {
   "id": "awudong_v7",
   "channel": "조선야사실록",
   "title": "조선 야사실록 (v7)",
   "stage": 6,
   "status": "막힘",
   "state": "보류",
   "owner": "영상",
   "updated_at": "2026-12-29 21:00",
   "note": "어우동 편 보류 유지 — 템플릿 미적용 지적으로 중단",
   "next": "재개 지시 대기"
  },
  {
   "id": "longform_v4",
   "channel": "",
   "badge": "롱폼",
   "title": "롱폼 1호 v4 · AI 기억 왜곡",
   "stage": 7,
   "status": "대기",
   "state": "v3.2 정밀 검수 대기",
   "owner": "영상",
   "updated_at": "2026-12-30 11:00",
   "note": "v3.2 규칙 적용 후 정밀 검수 대기",
   "next": "검수 후 승인 요청"
  }
 ],
 "topics": {
  "note": "채널별 주제 창고(초안). 확정 주제가 정해지면 status 를 '확정'으로 바꾼다.",
  "channels": [
   {
    "id": "justagewell",
    "name": "그냥 잘 늙어가자꾸나",
    "ideas": [
     {
      "text": "물건을 못 버리는 진짜 이유",
      "status": "게시"
     },
     {
      "text": "수건은 언제 버려야 할까",
      "status": "게시 준비"
     },
     {
      "text": "냉장고 정리, 3년 뒤 후회",
      "status": "초안"
     }
    ]
   },
   {
    "id": "돈이닿는곳",
    "name": "돈이 닿는 곳",
    "ideas": [
     {
      "text": "자동차세 연납, 얼마 아낄까",
      "status": "재제작"
     },
     {
      "text": "월세 세액공제 놓치는 사람",
      "status": "초안"
     }
    ]
   },
   {
    "id": "세상돌아가는꼴tv",
    "name": "세상 돌아가는 꼴",
    "ideas": [
     {
      "text": "대학 총회가 열린 이유",
      "status": "재제작"
     },
     {
      "text": "등록금 동결 발표 뒤 계산",
      "status": "초안"
     }
    ]
   },
   {
    "id": "조선야사실록",
    "name": "조선야사실록",
    "ideas": [
     {
      "text": "법이 멈춘 이유",
      "status": "보류"
     },
     {
      "text": "어우동, 기록에 남은 말",
      "status": "보류"
     }
    ]
   },
   {
    "id": "따라하며배우는AI",
    "name": "따라하며 배우는 AI",
    "ideas": [
     {
      "text": "사진 한 장으로 자막 만들기",
      "status": "초안"
     },
     {
      "text": "무료로 시작하는 음성 합성",
      "status": "초안"
     }
    ]
   }
  ]
 }
};
