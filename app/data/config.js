// 자동 생성 파일. 고치지 말고 config/*.json 을 고친 뒤 tools/build_data.py 를 다시 실행하세요.
window.APP_CONFIG = {
 "rules": {
  "version": "1.1.0",
  "updated": "2026-12-29",
  "note": "확정 숫자와 좌표만 담는다. 스크립트와 화면은 이 파일을 읽기만 하고, 숫자를 코드에 박지 않는다.",
  "targets": {
   "shorts": {
    "width": 1080,
    "height": 1920,
    "fps": 30
   },
   "longform": {
    "width": 1920,
    "height": 1080,
    "fps": 30
   }
  },
  "audio": {
   "lufs": -14.0,
   "lufs_tol": 0.5,
   "true_peak_max": -1.0,
   "tail_silence_s": 0.8,
   "pause_s": 0.55,
   "pause_reverse_s": 0.75,
   "pause_longform_guide": [
    0.45,
    0.65
   ]
  },
  "captions": {
   "max_lines": 2,
   "position": "bottom",
   "top_original_text": false,
   "safe_area": {
    "x": [
     0.06,
     0.94
    ],
    "y": [
     0.8,
     0.93
    ]
   }
  },
  "visual": {
   "broll_min_cuts": 2,
   "dark_frame_max_ratio": 0.05,
   "same_composition_max": 0,
   "priority": [
    "실사진",
    "B-roll",
    "스케치·AI"
   ]
  },
  "card": {
   "description": "네이비 3단 카드 고정 슬롯. 기준 프레임: 그냥 잘 늙어가자꾸나 '물건을 못 버리는 진짜 이유'(sOrw7hhG0Ik) 카드 영역을 9:16으로 잘라 좌표를 정규화했다.",
   "background_rgb": [
    9,
    19,
    31
   ],
   "background_tol": 26,
   "slots": {
    "header": {
     "x": [
      0.0,
      1.0
     ],
     "y": [
      0.0,
      0.208
     ],
     "require": "navy_band"
    },
    "badge": {
     "x": [
      0.042,
      0.3
     ],
     "y": [
      0.022,
      0.045
     ],
     "require": "fill"
    },
    "headline": {
     "x": [
      0.04,
      0.96
     ],
     "y": [
      0.06,
      0.185
     ],
     "require": "ink"
    },
    "photo": {
     "x": [
      0.035,
      0.963
     ],
     "y": [
      0.208,
      0.753
     ],
     "require": "content"
    },
    "caption": {
     "x": [
      0.067,
      0.641
     ],
     "y": [
      0.7,
      0.738
     ],
     "require": "fill"
    },
    "source": {
     "x": [
      0.78,
      0.96
     ],
     "y": [
      0.7,
      0.74
     ],
     "require": "fill"
    },
    "footer": {
     "x": [
      0.0,
      1.0
     ],
     "y": [
      0.753,
      1.0
     ],
     "require": "navy_band"
    },
    "footer_text": {
     "x": [
      0.3,
      0.7
     ],
     "y": [
      0.945,
      0.985
     ],
     "require": "ink"
    }
   },
   "thresholds": {
    "slot_tolerance": 0.012,
    "navy_band_min_ratio": 0.85,
    "content_min_ratio": 0.85,
    "content_min_stddev": 12.0,
    "ring_min_navy_ratio": 0.6,
    "ink_min_ratio": 0.004,
    "fill_min_ratio": 0.5,
    "margin_ink_max_ratio": 0.05,
    "margin_px_ratio": 0.01
   },
   "headline_color": {
    "description": "헤드라인 1줄은 노랑, 2줄은 흰색. v10 파일럿에서 순서가 뒤집혀 나왔다.",
    "yellow_rgb": [
     250,
     211,
     58
    ],
    "yellow_tol": 60,
    "line1_yellow_min": 0.08,
    "line1_white_max": 0.04,
    "line2_white_min": 0.05,
    "line2_yellow_max": 0.1,
    "optional_note": "배지 옆 회색 주제·날짜 라벨은 선택 사항이라 이 검사에 넣지 않는다."
   },
   "caption_pill": {
    "description": "캡션 필은 한 줄. 글자가 작아 두 줄로 넘치면 안 된다.",
    "max_lines": 1,
    "max_height_ratio": 0.038,
    "font_min_px": 26,
    "white_min": 225,
    "band_gap_px": 3
   },
   "subtitle_below_card": {
    "description": "자막은 사진 카드 바로 아래 네이비 띠(사진 카드 하단 ~ 채널 핸들 위)에 있어야 한다. 사진 위에만 있으면 막는다. 쇼츠 컨트롤에 가리지 않는 안전 구역 기준.",
    "band": {
     "y0": 0.753,
     "y1": 0.945
    },
    "white_min_px": 900,
    "note": "사진 영역 흰 픽셀로 막지 않는다(흰 수건처럼 밝은 사진은 오탐). 띠 안 자막 유무(흰 픽셀 900개)와 렌더 기록 subtitle_center_y 좌표로만 판정한다.",
    "render_json_key": "subtitle_center_y"
   }
  },
  "photo_template": {
   "description": "전면 사진 컷. 위 제목 바와 아래 자막의 흰 글씨 유무만 본다. 글자 모양 정밀 판정은 눈으로 한다.",
   "threshold_note": "수건 v9 실제 12컷: 제목 바 0.0077~0.0153, 자막 0.0213~0.0515, 자막 없는 컷 0.0000 → 제목 0.006, 자막 0.010. 맨 아래 띠는 대학총회 v12 실제 컷에서 밝은 사진 내용이 0.0058~0.0134까지 나와 오탐이 났고, 자막이 실제로 내려간 합성 프레임은 0.0537이었다 → 0.025로 잡았다. 이 검사는 거친 편이라 최종 판정은 눈으로 한다.",
   "slots": {
    "title_bar": {
     "x": [
      0.06,
      0.94
     ],
     "y": [
      0.02,
      0.1
     ],
     "require": "ink"
    },
    "subtitle": {
     "x": [
      0.06,
      0.94
     ],
     "y": [
      0.8,
      0.93
     ],
     "require": "ink"
    }
   },
   "thresholds": {
    "title_white_min": 0.006,
    "subtitle_white_min": 0.01,
    "bottom_strip_ratio": 0.04,
    "bottom_strip_white_max": 0.025
   }
  },
  "atempo": {
   "justagewell": 1.0,
   "돈이닿는곳": 1.1,
   "세상돌아가는꼴tv": 1.1,
   "조선야사실록": 1.1,
   "따라하며배우는AI": 1.1,
   "banned_min": 1.25
  },
  "tts_engine": "Supertonic 3 M2",
  "buffer_days": 3,
  "review_stall_bypass_hours": 2,
  "approval": {
   "source_of_truth": "team_inbox",
   "app_writes": false,
   "scope": {
    "shorts": "대표님 사전 승인",
    "longform": "대표님 사전 승인",
    "tistory": "QA 통과 후 자동 공개"
   }
  },
  "rich_template_v14": {
   "version": "v14",
   "benchmark": "짧주 채널 수준 (지시 메일 1a2c1e5a7798e59c)",
   "note": "렌더러 반영 전까지는 목표 규칙이다. 게이트로 잡을 수 있는 항목은 gate_candidates 에 하드페일 후보로 표시했다.",
   "rules": {
    "broll_min_cuts": 2,
    "sfx": {
     "use": "저볼륨 포인트 효과음",
     "db_range": [
      -24,
      -18
     ],
     "kinds": [
      "pop",
      "ding",
      "whoosh"
     ],
     "trigger": "숫자·금액·비율·반전이 나오는 순간"
    },
    "number_popup": {
     "required_when": [
      "숫자",
      "금액",
      "비율",
      "반전"
     ],
     "style": "짧은 팝업 배지"
    },
    "visual_source_order": [
     "대사 맞춤 실사",
     "B-roll",
     "필요 시에만 제작 이미지"
    ],
    "stock_model_photos_max": 0,
    "pacing": {
     "cut_seconds": [
      1.2,
      2.2
     ],
     "static_max_seconds": 3.0,
     "motion": "정지 컷마다 미세 줌인/아웃(Ken Burns) + 빠른 전환"
    },
    "hook": {
     "first_seconds": 1.5,
     "rule": "서론·인사 제거. 갈등·숫자·질문의 결론을 첫 프레임에"
    },
    "subtitle": {
     "lines": [
      1,
      2
     ],
     "color": "흰색",
     "position": "사진 아래 네이비 여백 고정",
     "emphasis": {
      "count": 1,
      "color": "노랑",
      "note": "핵심 단어 1개만 노란색"
     }
    }
   },
   "gate_candidates": [
    {
     "id": "static_over_3s",
     "item": "정지 화면 3초 이상",
     "how": "프레임 차분으로 검출",
     "status": "planned"
    },
    {
     "id": "broll_under_2",
     "item": "B-roll 2컷 미만",
     "how": "렌더 기록 broll_cuts 로 확인",
     "status": "planned"
    },
    {
     "id": "subtitle_over_2_lines",
     "item": "자막 3줄 이상",
     "how": "기존 캡션 행 검사 확장",
     "status": "planned"
    },
    {
     "id": "number_no_popup",
     "item": "숫자 등장 컷에 팝업 없음",
     "how": "렌더 기록 플래그 필요",
     "status": "planned"
    },
    {
     "id": "sfx_out_of_range",
     "item": "효과음이 -18~-24dB 범위 밖",
     "how": "오디오 트랙 분석 필요",
     "status": "planned"
    }
   ]
  },
  "tts_voice": {
   "engine": "Supertonic 3",
   "speaker": "M2",
   "speed": 1.1,
   "alias": "목소리 1호",
   "channels": "활성 4채널 단일 통일",
   "deprecated": [
    "Qwen3-TTS 1.7B",
    "F3",
    "ElevenLabs (2027-01-25 종료)"
   ]
  },
  "script_endings": {
   "eoyo_max_ratio": 0.15,
   "same_ending_warn": 2,
   "same_ending_fail": 3,
   "nida_consecutive_fail": true,
   "comma_after_ending_max": 0,
   "tts_arabic_digits_max": 0,
   "tts_english_words_max": 0,
   "sentences_per_breath": [
    4,
    5
   ]
  },
  "fast_follower_hook": {
   "formula": "[실명] + [구체 숫자/기간] + [들통난 반전]",
   "trend_window_hours": [
    24,
    48
   ],
   "original_copy_forbidden": true
  },
  "weekly_schedule": {
   "mon": "@justagewell",
   "tue": "@돈이닿는곳",
   "wed": "@세상돌아가는꼴tv",
   "thu": "@조선야사실록tv",
   "fri": "@따라하며배우는AI"
  },
  "longform_v32": {
   "resolution": [
    1920,
    1080
   ],
   "channel_label_top_left_px": 64,
   "channel_label_style": "Bold + Outline 5 (나미꼬 표기 금지)",
   "chapter_top_right_px": 56,
   "subtitle_bottom_center_px": 78,
   "subtitle_box": false,
   "source_label_px": 25,
   "real_media_min_ratio": 0.35,
   "black_slides_max": 0,
   "opening_silence_max_s": 0.3,
   "sentence_pause_s": [
    0.45,
    0.65
   ],
   "lufs": -14.0,
   "lufs_tol": 0.5,
   "true_peak_max": -1.0,
   "sheet_3x3_alone_pass": false,
   "full_review_required": true
  },
  "weekly_kaizen": {
   "cadence": "weekly_sunday",
   "benchmarks": [
    "짧주",
    "슥픽",
    "위키타카",
    "지식한잔",
    "과학드림"
   ],
   "top_n": [
    3,
    5
   ],
   "rule_delta_per_week": 1,
   "verify_with": "channel-stats",
   "actions": [
    "KEEP",
    "ROLLBACK"
   ],
   "format_note": "짧주·슥픽 공통 승리 공식: 1초 2줄 제목 + 스톡 0장 실제 캡처/실사 + 어두운 블러 배경 + 짧은 1줄 자막 (+ 해외 원문 한글 번역 카드 병기)",
   "benchmark_urls": {
    "슥픽": "https://www.youtube.com/@%EC%8A%A5-%ED%94%BD"
   },
   "scope": "개별 영상 1편이 아니라 벤치마크 채널 전체(최근 상위 3~5편 + 평균 톤/포맷/전환 호흡)"
  },
  "topic_selection_rubric": {
   "total_points": 100,
   "min_pass_score": 70,
   "below_70_action": "AUTO_DROP",
   "weights": {
    "search_demand": 30,
    "top_1_to_3_gap": 25,
    "ai_irreplaceable_proof": 20,
    "viewer_utility": 15,
    "diversity": 10
   },
   "daily_rescan_kst": "08:00",
   "trend_window_hours": [
    24,
    48
   ],
   "strategy": "Fast Follower +1 (최근 24~48h 급등 + 반드시 한 가지 다르게)",
   "hook_formula": "[실명] + [구체 숫자/기간] + [들통난 반전]",
   "auto_drop_if": [
    "70점 미만",
    "원문 복제",
    "고유 계산/캡처/경험/기한 없음",
    "선정/노출 묘사"
   ]
  }
 },
 "stages": [
  {
   "n": 1,
   "id": "topic_script",
   "name": "주제와 대본",
   "input": "최근 24~48시간 이슈, 생활 마감 정보",
   "output": "대본 txt (한 줄에 한 문장)",
   "gate": "check_tts_script.py · check_script_endings_ssot_v1.1.py 통과 + 영수증 JSON",
   "fail": "대본을 고쳐 다시 검사. 게이트 기준을 낮추지 않음",
   "human": "주제 방향 결정. AI는 작성과 검사"
  },
  {
   "n": 2,
   "id": "visual_assets",
   "name": "사진과 짧은 영상 모으기",
   "input": "컷별 대사 한 줄",
   "output": "컷별 사진·B-roll, 출처 표기",
   "gate": "파일 중복 수, 렌더 단계 해상도",
   "fail": "해당 컷만 교체",
   "human": "대사와 사진이 맞는지, 사진 속 외국 글자, 같은 구도인지는 눈으로"
  },
  {
   "n": 3,
   "id": "tts_synth",
   "name": "음성 만들기",
   "input": "검사에 통과한 대본",
   "output": "나레이션 오디오 + 자막 타이밍",
   "gate": "앞 단계 영수증 없으면 실행 거부(ssot_v11_gate.py) · 문장 끝 잘림 검사(check_sentence_tails.py)",
   "fail": "해당 문장만 다시 만들거나 표현 교체",
   "human": "들어 보는 판정. 기계 점수만으로 통과시키지 않음"
  },
  {
   "n": 4,
   "id": "video_render",
   "name": "영상 조립",
   "input": "대본·음성·컷 자산·자막",
   "output": "mp4 + 자막 srt + 규격 JSON + 매니페스트",
   "gate": "자막·규격 파일 존재, 해시 일치",
   "fail": "다시 렌더",
   "human": "자막이 두 줄을 넘는지, 카드 슬롯이 맞는지는 눈과 좌표 검사로"
  },
  {
   "n": 5,
   "id": "auto_gate",
   "name": "자동 게이트",
   "input": "완성된 mp4",
   "output": "gate_*.json (통과/실패와 측정값)",
   "gate": "해상도·프레임·음량·피크·끝여운·암전·B-roll 수·채널명·카드 좌표",
   "fail": "원인 데이터를 고침. 게이트 기준을 낮추지 않음",
   "human": "없음"
  },
  {
   "n": 6,
   "id": "qa_round1",
   "name": "1차 교차 검수",
   "input": "mp4 + 검수 지시서",
   "output": "판정 문서 (컷 번호별)",
   "gate": "자동 없음",
   "fail": "반려 사유를 컷 번호로 적어 넘김",
   "human": "전부. 컷 프레임을 눈으로, 소리를 귀로"
  },
  {
   "n": 7,
   "id": "fix_round2",
   "name": "2차 수정",
   "input": "판정 문서",
   "output": "수정본 + 반영표 + 재검수 통과(인스팅트 자체 검사 → 몽실이 반영 확인)",
   "gate": "게이트 다시 실행, 재검수 확인",
   "fail": "반영표에 안 된 항목을 남김",
   "human": "반영 확인"
  },
  {
   "n": 8,
   "id": "final_qa",
   "name": "최종 검수",
   "input": "수정본과 반영표",
   "output": "최종 판정 (통과/보류)",
   "gate": "영수증 확인",
   "fail": "보류 사유를 한 줄로",
   "human": "눈과 귀. 최종"
  },
  {
   "n": 9,
   "id": "owner_approval",
   "name": "대표님 승인",
   "input": "미리보기 링크",
   "output": "승인 또는 반려(컷 번호 + 메모)",
   "gate": "승인 전에는 게시 잠금",
   "fail": "반려 컷만 다시 만들기",
   "human": "승인 또는 반려 클릭"
  },
  {
   "n": 10,
   "id": "publish",
   "name": "게시",
   "input": "승인된 mp4, 제목, 채널",
   "output": "공개 주소, 이전 판은 비공개로",
   "gate": "업로드 후 확인",
   "fail": "이전 판을 되돌리지 않고 새 판을 다시 올림",
   "human": "게시 실행(배급 담당)과 결과 확인"
  }
 ],
 "roles": {
  "version": "1.0.0",
  "note": "단계별 담당 이름만 담는다. 코드와 화면은 이름을 읽기만 하고, 이름이 바뀌면 이 파일만 고친다.",
  "roles": {
   "topic_script": {
    "owner": "인스팅트",
    "label": "제작 공장"
   },
   "visual_assets": {
    "owner": "인스팅트",
    "label": "제작 공장"
   },
   "tts_synth": {
    "owner": "몽실이",
    "label": "음성 합성 (Supertonic 3 M2 로컬)"
   },
   "video_render": {
    "owner": "인스팅트",
    "label": "조립"
   },
   "auto_gate": {
    "owner": "스크립트",
    "label": "자동 게이트 (사람 아님)"
   },
   "qa_round1": {
    "owner": "몽실이",
    "label": "1차 교차검수"
   },
   "fix_round2": {
    "owner": "인스팅트",
    "label": "2차 수정 + 재검수"
   },
   "final_qa": {
    "owner": "어이피클",
    "label": "최종 검수"
   },
   "owner_approval": {
    "owner": "대표님",
    "label": "승인"
   },
   "publish": {
    "owner": "어이피클",
    "label": "배급"
   }
  },
  "channels": {
   "justagewell": {
    "name": "그냥 잘 늙어가자꾸나",
    "atempo": 1.0
   },
   "돈이닿는곳": {
    "name": "돈이 닿는 곳",
    "atempo": 1.1
   },
   "세상돌아가는꼴tv": {
    "name": "세상 돌아가는 꼴",
    "atempo": 1.1
   },
   "조선야사실록": {
    "name": "조선야사실록",
    "atempo": 1.1
   },
   "따라하며배우는AI": {
    "name": "따라하며 배우는 AI",
    "atempo": 1.1
   }
  }
 },
 "rulesTable": [
  {
   "item": "해상도·프레임",
   "std": "쇼츠 1080×1920 / 30fps, 롱폼 1920×1080 / 30fps",
   "src": "check_video_qa.py, gate_longform_mp4_v2.py",
   "state": "code"
  },
  {
   "item": "음량",
   "std": "-14.0±0.5 LUFS (확정)",
   "src": "gate_longform_mp4_v2.py가 -14.5~-13.5로 강제",
   "state": "code"
  },
  {
   "item": "음량 (옛 값)",
   "std": "쇼츠 증빙 -15.5~-13.0, check_video_qa.py ±0.7",
   "src": "증빙.md, check_video_qa.py",
   "state": "old"
  },
  {
   "item": "피크",
   "std": "TP ≤ -1.0 dBFS (확정)",
   "src": "gate_longform_mp4_v2.py",
   "state": "code"
  },
  {
   "item": "피크 (옛 값)",
   "std": "check_video_qa.py는 -0.9까지 통과",
   "src": "check_video_qa.py",
   "state": "old"
  },
  {
   "item": "영상 끝 여운",
   "std": "마지막 발화 뒤 0.80초 이상",
   "src": "쇼츠 단일 템플릿. gate_*.json의 tail_silence 0.842~0.863",
   "state": "code"
  },
  {
   "item": "문장 꼬리 (다른 층)",
   "std": "문장마다 뒤 무음 0.08초, 끝 감쇠 3dB. 0.28초는 경고",
   "src": "check_sentence_tails.py, check_video_qa.py",
   "state": "code"
  },
  {
   "item": "문장 사이 쉼",
   "std": "0.55초, 반전 앞 0.75초 (쇼츠 확정)",
   "src": "단일 템플릿 영구 고정(12-29)",
   "state": "eye"
  },
  {
   "item": "문장 사이 쉼 (롱폼)",
   "std": "0.45~0.65초는 롱폼 가이드",
   "src": "production_manifest_v4.json",
   "state": "doc"
  },
  {
   "item": "말투 하나",
   "std": "합쇼체 0건, 해라체 단일",
   "src": "gate_short.py의 formal_lines 필드 (기록은 확인, 차단은 미확인)",
   "state": "doc"
  },
  {
   "item": "상단 제목 바",
   "std": "제목 바 픽셀 확인 + 채널명 일치",
   "src": "gate_*.json의 title_bar.bright_px, brand",
   "state": "code"
  },
  {
   "item": "채널 워터마크",
   "std": "채널명이 화면에 박혀 있고 이름이 같아야 함",
   "src": "gate_*.json의 brand.expected 대 rendered",
   "state": "code"
  },
  {
   "item": "네이비 3단 카드 슬롯",
   "std": "머리·사진·꼬리 세 칸의 좌표 고정",
   "src": "이 앱의 config/rules.json card.slots",
   "state": "code"
  },
  {
   "item": "자막 위치",
   "std": "하단 대사 자막, 상단 원문 금지",
   "src": "12-29 AI 티 제거 헌법",
   "state": "eye"
  },
  {
   "item": "자막 두 줄",
   "std": "두 줄 이내",
   "src": "게이트에는 자막 행 수만 기록",
   "state": "eye"
  },
  {
   "item": "사진 속 외국 글자",
   "std": "0건",
   "src": "자동 검사 없음. 이번 주에 12컷 교체",
   "state": "eye"
  },
  {
   "item": "연도·숫자 노출",
   "std": "화면에 연도 표기 금지",
   "src": "판정문에 1995/1994/1992 제거 기록",
   "state": "eye"
  },
  {
   "item": "대사와 사진 1:1",
   "std": "컷마다 대사와 맞는 사진",
   "src": "자동 검사 없음",
   "state": "eye"
  },
  {
   "item": "실물 근거",
   "std": "컷마다 실제 계산·캡처·경험·기한 중 1개 이상",
   "src": "12-29 AI 티 제거 헌법",
   "state": "eye"
  },
  {
   "item": "같은 구도 반복",
   "std": "파일 중복 0",
   "src": "gate_*.json의 pictures.unique (파일 기준)",
   "state": "code"
  },
  {
   "item": "짧은 영상 2컷 이상",
   "std": "B-roll 2컷 이상",
   "src": "gate_*.json의 broll_cuts",
   "state": "code"
  },
  {
   "item": "암전",
   "std": "쇼츠 5% 미만, 롱폼 25% 미만",
   "src": "gate_short, gate_longform_mp4_v2.py",
   "state": "code"
  },
  {
   "item": "개인정보",
   "std": "이름·학교·전화·메일·주소 0건",
   "src": "tools/check_privacy.py + 비공개 목록",
   "state": "code"
  },
  {
   "item": "AI 티 나는 말",
   "std": "금지어·번역투·보고서체",
   "src": "check_ai_tone.py, check_tts_script.py",
   "state": "code"
  },
  {
   "item": "대본 숫자·영문",
   "std": "한글 표기 100%",
   "src": "check_tts_script.py",
   "state": "code"
  },
  {
   "item": "어미 반복",
   "std": "~어요 15% 이하, 같은 어미 3연속 실패(2연속 경고)",
   "src": "check_script_endings_ssot_v1.1.py",
   "state": "code"
  },
  {
   "item": "단계별 영수증",
   "std": "해시가 맞는 통과 영수증 없으면 다음 단계 거부",
   "src": "ssot_v11_gate.py (합성 입구만 확인됨)",
   "state": "code"
  },
  {
   "item": "시각 소재 우선순위",
   "std": "1순위 실사진 → 2순위 B-roll → 3순위 스케치·AI",
   "src": "통합 메일 (옛 문서는 사진 70~80% + 스케치 20~30%)",
   "state": "doc"
  },
  {
   "item": "롱폼 템플릿",
   "std": "16:9 v3.2, 앞 30초 클립, 43컷, 자막 113줄",
   "src": "롱폼 2호 조립 v3.2, 롱폼 1호 매니페스트 v4",
   "state": "doc"
  },
  {
   "item": "배속",
   "std": "늙어가자꾸나 1.0, 나머지 4채널 1.1, 1.25 금지",
   "src": "SSOT v1.8 §2, spec json, 2채널은 몽실이 확인",
   "state": "doc"
  },
  {
   "item": "3일치 버퍼",
   "std": "완성 재고 3일치 유지",
   "src": "SSOT v1.8 §11",
   "state": "doc"
  },
  {
   "item": "2시간 검수우회",
   "std": "2시간 무응답이면 검수우회로 인계. 내부까지만",
   "src": "SSOT v1.8 §11",
   "state": "doc"
  },
  {
   "item": "AI 티 제거 도구",
   "std": "ai-text-check, kiwipiepy, WhisperX, PySceneDetect",
   "src": "12-28 조사 보고서 (설치·실행 안 함)",
   "state": "doc"
  },
  {
   "item": "역할 이름 분리",
   "std": "역할 배정 JSON에서 이름 주입",
   "src": "config/role_assignments.json",
   "state": "code"
  },
  {
   "item": "게이트 미달 시 403",
   "std": "미달이면 다음 단계가 API에서 막힘",
   "src": "그런 차단은 확인되지 않음. 확인된 것은 영수증 사전 검사뿐",
   "state": "doc"
  },
  {
   "item": "헤드라인 색 순서",
   "std": "1줄 노랑 · 2줄 흰색 (뒤집히면 exit 1)",
   "src": "check_card_layout.py headline_color_order",
   "state": "code"
  },
  {
   "item": "캡션 필 한 줄",
   "std": "한 줄 · 높이 0.038 이하 · 글자 높이 26px 이상 (넘치면 exit 1)",
   "src": "check_card_layout.py caption_pill_single_line",
   "state": "code"
  },
  {
   "item": "자막 위치(카드 아래 띠)",
   "std": "사진 카드 아래 네이비 띠(0.753~0.945)에 흰 픽셀 900개 이상. 사진 위에만 있으면 exit 1",
   "src": "check_card_layout.py subtitle_below_card",
   "state": "code"
  },
  {
   "item": "v14 B-roll",
   "std": "B-roll 클립 2컷 이상",
   "src": "rules.json rich_template_v14.rules.broll_min_cuts",
   "state": "plan"
  },
  {
   "item": "v14 포인트 효과음",
   "std": "-18~-24dB, pop/ding/whoosh, 숫자·금액·비율·반전 순간",
   "src": "rules.json rich_template_v14.rules.sfx",
   "state": "doc"
  },
  {
   "item": "v14 숫자 팝업",
   "std": "숫자·금액·비율·반전 등장 시 짧은 팝업 배지",
   "src": "rules.json rich_template_v14.rules.number_popup",
   "state": "doc"
  },
  {
   "item": "v14 시각 소스 순서",
   "std": "대사 맞춤 실사 → B-roll → 필요 시에만 제작 이미지 (스톡 모델 사진 0장)",
   "src": "rules.json rich_template_v14.rules.visual_source_order",
   "state": "eye"
  },
  {
   "item": "v14 페이싱",
   "std": "컷 1.2~2.2초, 정지 3초 금지, Ken Burns 미세 줌",
   "src": "rules.json rich_template_v14.rules.pacing",
   "state": "plan"
  },
  {
   "item": "v14 첫 훅",
   "std": "첫 1.5초에 결론·숫자·질문",
   "src": "rules.json rich_template_v14.rules.hook",
   "state": "eye"
  },
  {
   "item": "v14 자막 강조",
   "std": "1~2줄 흰 자막(사진 아래 네이비 여백) + 핵심 단어 1개 노랑",
   "src": "rules.json rich_template_v14.rules.subtitle",
   "state": "code"
  },
  {
   "item": "게이트 예정: 정지 3초",
   "std": "정지 화면 3초 이상이면 exit 1 (하드페일 후보)",
   "src": "rich_template_v14.gate_candidates.static_over_3s",
   "state": "plan"
  },
  {
   "item": "게이트 예정: B-roll 부족",
   "std": "B-roll 2컷 미만이면 exit 1 (하드페일 후보)",
   "src": "rich_template_v14.gate_candidates.broll_under_2",
   "state": "plan"
  },
  {
   "item": "게이트 예정: 숫자 팝업 없음",
   "std": "숫자 등장 컷에 팝업 없으면 exit 1 (하드페일 후보)",
   "src": "rich_template_v14.gate_candidates.number_no_popup",
   "state": "plan"
  }
 ]
};
