/* 자동 생성 — data/kaizen.json 을 고치고 tools/build_kaizen.py 를 돌린다. */
window.APP_KAIZEN = {
 "note": "주간 품질 진화 — 일요일 21:00 루틴이 채운다. 규칙 승격·편성 변경은 제안까지만, 실제 변경은 사람이 확정한다.",
 "week_of": "2026-12-30",
 "routine": "일요일 21:00 주간 회고",
 "measured_at": "2026-12-30T12:09:34+09:00",
 "measured": false,
 "metrics": [
  {
   "name": "첫 1.5초 훅 통과율",
   "last": "",
   "now": "",
   "unit": "",
   "state": "측정 전"
  },
  {
   "name": "고유 실사·B-roll 수",
   "last": "",
   "now": "",
   "unit": "개",
   "state": "측정 전"
  },
  {
   "name": "짧주·슥픽 대비 차이",
   "last": "",
   "now": "",
   "unit": "",
   "state": "측정 전"
  },
  {
   "name": "평균 조회수",
   "last": "",
   "now": "817",
   "unit": "회",
   "state": "이번 주 실측"
  }
 ],
 "topic_ratio": {
  "rule": "1.3배 이상 확대 제안 · 0.6배 이하 축소 제안",
  "base": {
   "avg_views": 817,
   "avg_likes": 7,
   "videos": 14
  },
  "rows": [
   {
    "topic": "연예·사회 이슈·사건사고",
    "n": 6,
    "avg_views": 1052,
    "avg_likes": 13.7,
    "ratio": 1.29
   },
   {
    "topic": "은퇴·노후·생활",
    "n": 4,
    "avg_views": 703,
    "avg_likes": 2.5,
    "ratio": 0.86
   },
   {
    "topic": "세계경제·생활비·기업·투자",
    "n": 4,
    "avg_views": 579,
    "avg_likes": 1.5,
    "ratio": 0.71
   }
  ],
  "expand": {
   "topic": "연예·사회 이슈·사건사고",
   "n": 6,
   "avg_views": 1052,
   "ratio": 1.29,
   "suggest": "확대 기준(1.3배) 미달 — 제안 없음",
   "reason": "이번 주 평균 1052회로 전체 평균 817회의 1.29배",
   "met": false
  },
  "shrink": {
   "topic": "세계경제·생활비·기업·투자",
   "n": 4,
   "avg_views": 579,
   "ratio": 0.71,
   "suggest": "축소 기준(0.6배) 미달 — 제안 없음",
   "reason": "이번 주 평균 579회로 전체 평균 817회의 0.71배",
   "met": false
  }
 },
 "promotions": [],
 "hypothesis": {
  "text": "첫 1.5초에 숫자 하나와 반전 문장을 넣으면 훅 통과율이 오른다",
  "test": "다음 주 쇼츠 4편 중 2편에만 적용해 통과율 비교",
  "result": "",
  "state": "시험 전"
 },
 "lines": [
  "이번 주 영상 14편 평균 조회 817회·좋아요 7개입니다(측정 12/30 12:09).",
  "규칙 승격 제안은 아직 없습니다. 제안이 생겨도 자동 적용하지 않습니다.",
  "주제 확대·축소는 기준(1.3배·0.6배)에 든 주제가 없어 제안이 없습니다. 가장 높은 연예·사회 이슈·사건사고 1.29배, 가장 낮은 세계경제·생활비·기업·투자 0.71배입니다."
 ]
};
