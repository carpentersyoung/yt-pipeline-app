/* 화면 로직. 데이터는 window.APP_CONFIG / window.APP_EPISODES 에서만 온다. */
(function () {
  "use strict";
  var CFG = window.APP_CONFIG || {};
  var RULES = CFG.rules || {};
  var STAGES = CFG.stages || [];
  var ROLES = (CFG.roles || {}).roles || {};
  var TABLE = CFG.rulesTable || [];
  var EPS = window.APP_EPISODES || [];
  var QUEUE = window.APP_QUEUE || { jobs: [], topics: { channels: [] } };

  function el(tag, cls, txt) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    return e;
  }

  /* ---------- 탭 ---------- */
  function activate(id) {
    document.querySelectorAll(".tab").forEach(function (x) {
      x.setAttribute("aria-selected", String(x.dataset.tab === id));
    });
    document.querySelectorAll("section").forEach(function (s) {
      s.classList.toggle("on", s.id === id);
    });
  }
  document.querySelectorAll(".tab").forEach(function (t) {
    t.addEventListener("click", function () {
      activate(t.dataset.tab);
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });
  if (location.hash) {
    var h = location.hash.slice(1);
    if (document.getElementById(h)) activate(h);
  }

  /* ---------- 머리말 ---------- */
  document.getElementById("ver").textContent = RULES.version || "-";
  var stageCount = STAGES.length;
  document.getElementById("subline").textContent =
    "단계 " + stageCount + "개 · 채널 " + Object.keys((CFG.roles || {}).channels || {}).length +
    "개 · 규칙 v" + (RULES.version || "-") + " · 음량 " + (RULES.audio ? RULES.audio.lufs + "±" + RULES.audio.lufs_tol : "-") +
    " LUFS · 끝여운 " + (RULES.audio ? RULES.audio.tail_silence_s : "-") + "초";

  /* ---------- 공정 보드 ---------- */
  var sl = document.getElementById("stageList");
  var stageCards = [];
  var STATE = {
    done: { label: "완료", cls: "st-done", mark: "✓" },
    run: { label: "진행 중", cls: "st-run", mark: "▶" },
    block: { label: "반려·차단", cls: "st-block", mark: "!" },
    wait: { label: "대기", cls: "st-wait", mark: "·" }
  };
  var demo = false;
  function stateKey(i, s) {
    if (demo) return i < 4 ? "done" : (i === 4 ? "run" : (i === 5 ? "block" : "wait"));
    var v = String(s.status || "").trim();
    if (v.indexOf("완료") === 0) return "done";
    if (v.indexOf("진행") === 0) return "run";
    if (v.indexOf("반려") === 0 || v.indexOf("차단") === 0) return "block";
    return "wait";
  }
  STAGES.forEach(function (s, i) {
    var k = stateKey(i, s);
    var card = el("div", "card stage " + STATE[k].cls);
    var head = el("button", "shead");
    head.type = "button";
    head.setAttribute("aria-expanded", "false");
    head.appendChild(el("span", "sdot", STATE[k].mark));
    head.appendChild(el("span", "snum", ("0" + s.n).slice(-2)));
    head.appendChild(el("span", "sname-main", s.name));
    head.appendChild(el("span", "sbadge", STATE[k].label));
    card.appendChild(head);
    var det = el("div", "sdetail");
    var kv = el("div", "kv");
    var owner = (ROLES[s.id] && ROLES[s.id].owner) || "미지정";
    [["담당", owner + (ROLES[s.id] && ROLES[s.id].label ? " · " + ROLES[s.id].label : "")],
     ["입력", s.input], ["출력", s.output], ["자동 통과", s.gate],
     ["실패하면", s.fail], ["사람이 할 일", s.human]].forEach(function (pair) {
      var d = el("div");
      d.appendChild(el("b", null, pair[0]));
      d.appendChild(el("span", null, pair[1]));
      kv.appendChild(d);
    });
    det.appendChild(kv);
    card.appendChild(det);
    head.addEventListener("click", function () {
      var open = card.classList.toggle("open");
      head.setAttribute("aria-expanded", String(open));
    });
    sl.appendChild(card);
    stageCards.push({ card: card, det: { open: false } , openFn: function () { card.classList.add("open"); head.setAttribute("aria-expanded", "true"); } });
  });

  /* ---------- 승인 기록 만들기 (저장·게시 안 함) ---------- */
  function localStamp(d) {
    function p2(n) { return (n < 10 ? "0" : "") + n; }
    return d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate()) + " " + p2(d.getHours()) + ":" + p2(d.getMinutes());
  }
  function approvalStamp(d) {
    function p2(n) { return (n < 10 ? "0" : "") + n; }
    return d.getFullYear() + p2(d.getMonth() + 1) + p2(d.getDate()) + "-" + p2(d.getHours()) + p2(d.getMinutes());
  }
  function approvalRecord(job, action, memo) {
    var now = new Date();
    var rec = {
      episode: job.title || "",
      episode_key: job.id || "",
      action: action,
      memo: memo || "",
      actor: (ROLES.owner_approval && ROLES.owner_approval.owner) || "대표님",
      at: localStamp(now)
    };
    rec.file_name = "approval_" + (job.id || "job") + "_" + action + "_" + approvalStamp(now) + ".json";
    return rec;
  }
  function getLocalDecision(jobId) {
    try { return JSON.parse(localStorage.getItem("yt_dec_" + jobId) || "null"); } catch (e) { return null; }
  }
  function setLocalDecision(jobId, data) {
    try { localStorage.setItem("yt_dec_" + jobId, JSON.stringify(data)); } catch (e) {}
  }
  function issueUrl(job, action, memoVal) {
    var title = "[" + action + "] " + (job.title || job.id);
    var body = "영상 ID: " + job.id + "\n채널: " + (job.channel || "") + "\n링크: " + ((job.link && job.link.url) || "") + "\n결정: " + action + "\n메모: " + (memoVal || "-") + "\n시각: " + new Date().toISOString();
    return "https://github.com/carpentersyoung/yt-pipeline-app/issues/new?title=" + encodeURIComponent(title) + "&body=" + encodeURIComponent(body);
  }
  var GAS_APPROVAL_URL = "https://script.google.com/macros/s/AKfycbxGHXWyVXZfiMdxTdv-f0Yj30T092M8jlt0Ooe0rbnvxpJh8Iw94_b53QrWGUyPttYtGw/exec";
  function youtubeVideoId(job) {
    if (!job || typeof job !== "object") return "";
    var valid = function (value) { return /^[A-Za-z0-9_-]{11}$/.test(String(value || "")); };
    if (valid(job.youtube_video_id)) return String(job.youtube_video_id);
    if (valid(job.video_id)) return String(job.video_id);
    var urls = [job.preview_url, job.link && job.link.url];
    for (var i = 0; i < urls.length; i++) {
      if (!urls[i]) continue;
      try {
        var u = new URL(String(urls[i]), window.location.href);
        var host = u.hostname.toLowerCase();
        var id = "";
        if (host === "youtu.be") id = u.pathname.split("/").filter(Boolean)[0] || "";
        else if (host === "youtube.com" || host === "www.youtube.com" || host === "m.youtube.com") {
          var parts = u.pathname.split("/").filter(Boolean);
          if (parts[0] === "shorts" || parts[0] === "embed" || parts[0] === "live") id = parts[1] || "";
          else if (parts[0] === "watch") id = u.searchParams.get("v") || "";
        }
        if (valid(id)) return id;
      } catch (e) {}
    }
    return "";
  }
  function postApprovalToSheet(job, action, memoVal) {
    var statusMap = { "승인": "approved", "반려": "rejected", "보류": "hold" };
    var payload = {
      channel: (job && job.channel) || "",
      video_id: (job && job.id) || "",
      youtube_video_id: youtubeVideoId(job),
      title: (job && job.title) || "",
      status: statusMap[action] || "hold",
      memo: memoVal || ""
    };
    return fetch(GAS_APPROVAL_URL, {
      method: "POST",
      headers: { "Content-Type": "text/plain;charset=utf-8" },
      body: JSON.stringify(payload)
    }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    }).then(function (data) {
      if (!data || !data.ok) throw new Error((data && data.error) || "server_error");
      return data;
    });
  }
  function approvalBox(job, onDecide) {
    var wrap = el("div", "qappr");
    var note = el("span", "qappr-note", "");
    var memo = el("input", "qmemo");
    memo.type = "text";
    memo.placeholder = "메모(반려할 때는 꼭)";
    var btnOk = el("button", "qbtn ok", "승인");
    var btnNo = el("button", "qbtn bad", "반려");
    var done = el("div", "qappr-done");
    done.hidden = true;
    var ghLink = el("a", "qbtn video wide", "");
    ghLink.hidden = true;
    ghLink.target = "_blank";
    ghLink.rel = "noopener";
    function make(action) {
      var memoVal = (memo.value || "").trim();
      if (action === "반려" && !memoVal) {
        note.textContent = "반려할 때는 메모가 있어야 합니다.";
        memo.focus();
        return;
      }
      btnOk.disabled = true;
      btnNo.disabled = true;
      note.textContent = "구글 시트로 " + action + " 전송 중…";
      var rec = { action: action, memo: memoVal, at: new Date().toISOString(), url: issueUrl(job, action, memoVal), synced: false };
      postApprovalToSheet(job, action, memoVal).then(function () {
        rec.synced = true;
        setLocalDecision(job.id, rec);
        done.textContent = "✅ " + action + "됨 · 시트 전송 완료 (" + (memoVal || "메모 없음") + ")";
        done.hidden = false;
        note.textContent = "구글 시트에 바로 기록됐습니다. 추가 조작 필요 없습니다.";
        if (onDecide) setTimeout(function () { onDecide(rec); }, 700);
      }).catch(function (err) {
        rec.synced = false;
        setLocalDecision(job.id, rec);
        btnOk.disabled = false;
        btnNo.disabled = false;
        done.textContent = "⚠️ 시트 전송 실패 (" + (err && err.message ? err.message : "network") + ") · 로컬 임시 저장";
        done.hidden = false;
        ghLink.href = rec.url;
        ghLink.textContent = "백업: GitHub에 " + action + " 기록 (1탭)";
        ghLink.hidden = false;
        note.textContent = "네트워크 오류로 서버 기록에 실패했습니다. 다시 누르거나 백업 버튼을 써 주세요.";
      });
    }
    btnOk.type = "button"; btnNo.type = "button";
    btnOk.addEventListener("click", function () { make("승인"); });
    btnNo.addEventListener("click", function () { make("반려"); });
    var row = el("div", "qappr-row");
    row.appendChild(memo); row.appendChild(btnOk); row.appendChild(btnNo);
    wrap.appendChild(row);
    wrap.appendChild(note);
    wrap.appendChild(done);
    wrap.appendChild(ghLink);
    return wrap;
  }
  function videoButton(job, cls) {
    if (!job.link || !job.link.url) return null;
    var a = el("a", cls || "qbtn video", "▶ " + (job.link.label || "영상 보기"));
    a.href = job.link.url;
    a.target = "_blank";
    a.rel = "noopener";
    return a;
  }
  function linkLine(job) {
    if (!job.link || !job.link.url) return null;
    var d = el("div", "qlink");
    d.appendChild(el("span", "qlink-label", "드라이브 링크 "));
    var a = el("a", null, job.link.url);
    a.href = job.link.url; a.target = "_blank"; a.rel = "noopener";
    d.appendChild(a);
    if (job.file) d.appendChild(el("div", "qfile", "파일: " + job.file));
    return d;
  }

  /* ---------- 큐 합산 진행률 (NaN 방지 · 사람 기준) ---------- */
  function drawQueueProgress() {
    var pctEl = document.getElementById("sumPct");
    var subEl = document.getElementById("sumSub");
    var fill = document.getElementById("progFill");
    var jobs = QUEUE.jobs || [];
    if (!jobs.length) return;
    var done = 0;
    var sum = 0;
    jobs.forEach(function (j) {
      var st = String(j.status || "").toLowerCase();
      var v = Number(j.stage);
      if (!Number.isFinite(v)) {
        v = (st === "published" || st === "approved" || st === "done") ? 10 : 0;
      }
      if (v >= 10 || st === "published" || st === "approved" || st === "done") done += 1;
      sum += Math.max(0, Math.min(10, v));
    });
    var pct = Math.round((done / jobs.length) * 100);
    if (pctEl) pctEl.textContent = pct + "%";
    if (subEl) subEl.textContent = "완료·승인 " + done + " / " + jobs.length + "편 (진행 평균 " + (Math.round((sum / jobs.length) * 10) / 10) + "/10)";
    if (fill) fill.style.width = pct + "%";
  }
  drawQueueProgress();

  /* ---------- KPI 4칸 ---------- */
  (function renderKpi() {
    var pubTitle = document.getElementById("publishSummaryTitle");
    if (pubTitle) {
      var kstStr = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(5, 10).replace("-", "/");
      pubTitle.textContent = "쇼츠 공개 집계 (오늘 " + kstStr + " 기준)";
    }
    var box = document.getElementById("kpiRow");
    if (!box) return;
    var jobs = QUEUE.jobs || [];
    function count(st) { return jobs.filter(function (j) { return j.status === st; }).length; }
    var nowKst = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
    var todayDone = jobs.filter(function (j) { return j.status === "완료" && String(j.updated_at || "").slice(0, 10) === nowKst; }).length;
    var items = [
      { label: "제작·진행", value: jobs.filter(function (j) { return j.status === "진행 중" || j.status === "제작 중" || j.status === "대기"; }).length, cls: "k-run" },
      { label: "승인 대기", value: jobs.filter(function (j) { return j.status === "승인 대기" || (j.status !== "완료" && String(j.state || "").indexOf("승인 대기") >= 0); }).length, cls: "k-wait" },
      { label: "수정 중", value: count("막힘") + count("보류") + count("수정 중"), cls: "k-block" },
      { label: "오늘 공개", value: todayDone, cls: "k-done" }
    ];
    items.forEach(function (it) {
      var d = el("div", "kpi " + it.cls);
      d.appendChild(el("span", "knum", String(it.value)));
      d.appendChild(el("span", "klabel", it.label));
      box.appendChild(d);
    });
  })();

  /* ---------- 최근 완성·승인 대기 ---------- */
  (function renderRecent() {
    var box = document.getElementById("recentList");
    if (!box) return;
    var allJobs = (QUEUE.jobs || []).filter(function (j) { return j.link && (j.link.url || typeof j.link === 'string'); });
    var jobs = allJobs.filter(function (j) { return j.status !== "완료"; });
    var doneJobs = allJobs.filter(function (j) { return j.status === "완료"; });
    if (!jobs.length) {
      box.appendChild(el("p", "lead", "새로 승인할 영상이 없습니다."));
    }
    jobs.forEach(function (j) {
      var card = el("div", "rcard");
      var top = el("div", "rcard-top");
      top.appendChild(el("span", "rcard-title", j.title || j.id));
      var stCls = j.status === "막힘" ? "st-block" : (j.status === "완료" ? "st-done" : (j.status === "진행 중" ? "st-run" : "st-wait"));
      top.appendChild(el("span", "qbadge " + stCls, j.state || j.status || ""));
      card.appendChild(top);
      if (j.note) card.appendChild(el("p", "rcard-note", j.note));
      if (j.link && j.link.url) {
        var m = String(j.link.url).match(/youtube\.com\/shorts\/([A-Za-z0-9_-]{6,})|youtu\.be\/([A-Za-z0-9_-]{6,})/);
        var vid = m && (m[1] || m[2]);
        if (vid) {
          var box916 = el("div", "embed-916");
          box916.style.cssText = "width:100%;max-width:260px;aspect-ratio:9/16;margin:10px auto 12px;border-radius:12px;overflow:hidden;background:#000;border:1px solid rgba(255,255,255,0.12);";
          var ifr = document.createElement("iframe");
          ifr.src = "https://www.youtube.com/embed/" + vid + "?rel=0&playsinline=1";
          ifr.style.cssText = "width:100%;height:100%;border:0;";
          ifr.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
          ifr.allowFullscreen = true;
          box916.appendChild(ifr);
          card.appendChild(box916);
        }
      }
      var btns = el("div", "rbtns");
      var v = videoButton(j, "qbtn video wide");
      if (v) btns.appendChild(v);
      card.appendChild(btns);
      var ll = linkLine(j);
      if (ll) card.appendChild(ll);
      var dec = getLocalDecision(j.id);
      if (dec) {
        var fold = el("details", "done-fold");
        fold.style.cssText = "margin-bottom:10px;padding:10px 12px;border-radius:10px;background:" + (dec.action === "반려" ? "rgba(248,113,113,0.08)" : "rgba(52,211,153,0.08)") + ";border:1px solid " + (dec.action === "반려" ? "rgba(248,113,113,0.35)" : "rgba(52,211,153,0.35)") + ";";
        var sum = el("summary", "", (dec.action === "반려" ? "반려됨 · " : "승인됨 · ") + (j.title || j.id));
        sum.style.cssText = "cursor:pointer;font-size:13px;font-weight:700;color:" + (dec.action === "반려" ? "#fca5a5" : "#6ee7b7") + ";";
        fold.appendChild(sum);
        var info = el("div", "", "사유: " + (dec.memo || "-"));
        info.style.cssText = "font-size:12px;color:#d6e2ee;margin:8px 0;";
        fold.appendChild(info);
        var saveA = el("a", "qbtn video wide", "GitHub에 " + dec.action + " 영구 기록 (1탭)");
        saveA.href = dec.url || issueUrl(j, dec.action, dec.memo);
        saveA.target = "_blank"; saveA.rel = "noopener";
        fold.appendChild(saveA);
        var resetBtn = el("button", "qbtn", "다시 열기");
        resetBtn.type = "button";
        resetBtn.style.cssText = "margin-top:8px;width:100%;";
        resetBtn.addEventListener("click", function () { try { localStorage.removeItem("yt_dec_" + j.id); } catch (e) {} location.reload(); });
        fold.appendChild(resetBtn);
        box.appendChild(fold);
      } else {
        card.appendChild(approvalBox(j, function () { setTimeout(function () { location.reload(); }, 150); }));
        box.appendChild(card);
      }
    });
    if (doneJobs.length) {
      var wrap = el("details", "done-fold");
      wrap.style.cssText = "margin-top:10px;padding:10px 12px;border-radius:10px;background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.08);";
      var sum = el("summary", "", "✅ 게시 완료 " + doneJobs.length + "건 (제목만 보기)");
      sum.style.cssText = "cursor:pointer;font-size:13px;color:#8fa6bd;";
      wrap.appendChild(sum);
      doneJobs.forEach(function (j) {
        var row = el("div", "");
        row.style.cssText = "font-size:12px;color:#b8c7d8;padding:6px 0 0;border-top:1px solid rgba(255,255,255,0.05);margin-top:6px;";
        row.textContent = "· " + (j.title || j.id) + " (" + (j.state || "게시 완료") + ")";
        wrap.appendChild(row);
      });
      box.appendChild(wrap);
    }
  })();

  /* ---------- 작업 큐 아코디언 ---------- */
  (function renderQueue() {
    var box = document.getElementById("queueList");
    if (!box) return;
    var meta = document.getElementById("queueMeta");
    var jobs = QUEUE.jobs || [];
    var chans = (CFG.roles || {}).channels || {};
    function isDone(j) {
      var st = String(j.state || j.status || "");
      return j.status === "완료" || st.indexOf("공개 완료") >= 0 || st.indexOf("공개완료") >= 0;
    }
    function needsEye(j) {
      var st = String(j.state || j.status || "");
      return st.indexOf("승인 대기") >= 0 || st.indexOf("승인대기") >= 0;
    }
    var active = jobs.filter(function (j) { return !isDone(j); });
    var done = jobs.filter(isDone);
    if (meta) {
      var eye = active.filter(needsEye).length;
      meta.textContent = "지금 볼 것 " + active.length + "건(승인 대기 " + eye + "건)" +
        (done.length ? " · 완료 " + done.length + "편은 접어 뒀습니다" : "") +
        " · 마지막 갱신 " + (QUEUE.updated_at || "-") + " · 줄을 누르면 자세히 열립니다.";
    }
    var doneBox = null;
    var doneFold = null;
    if (done.length) {
      var fold = el("details", "qdone");
      fold.appendChild(el("summary", null, "완료된 영상 " + done.length + "편 접어서 보기"));
      doneBox = el("div", "qdone-body");
      fold.appendChild(doneBox);
      doneFold = fold;
    }
    function renderJob(j, into) {
      var chName = j.badge || (chans[j.channel] && chans[j.channel].name) || j.channel || "";
      var item = el("div", "qitem" + (needsEye(j) ? " attn" : ""));
      var head = el("button", "qhead-btn");
      head.type = "button";
      head.setAttribute("aria-expanded", "false");
      var top = el("div", "qhead-top");
      top.appendChild(el("span", "qch", chName));
      top.appendChild(el("span", "qstage", (j.stage ? j.stage + "단계" : "")));
      var stCls = j.status === "막힘" ? "st-block" : (j.status === "완료" ? "st-done" : (j.status === "진행 중" ? "st-run" : "st-wait"));
      top.appendChild(el("span", "qbadge " + stCls, j.state || j.status || "대기"));
      head.appendChild(top);
      head.appendChild(el("div", "qtitle", j.title || j.id));
      item.appendChild(head);
      var body = el("div", "qbody");
      var kv = el("div", "kv");
      [["담당", j.owner || "-"], ["갱신", j.updated_at || "-"], ["메모", j.note || "-"], ["다음", j.next || "-"]].forEach(function (p) {
        var d = el("div");
        d.appendChild(el("b", null, p[0]));
        d.appendChild(el("span", null, p[1]));
        kv.appendChild(d);
      });
      body.appendChild(kv);
      var row = el("div", "qbtns");
      var v = videoButton(j);
      if (v) row.appendChild(v);
      if (j.stage) {
        var go = el("button", "qbtn", "그 단계 카드 열기");
        go.type = "button";
        go.addEventListener("click", function () {
          var idx = Math.max(0, Math.min(stageCards.length - 1, j.stage - 1));
          var card = stageCards[idx];
          if (!card) return;
          card.classList.add("open");
          card.scrollIntoView({ behavior: "smooth", block: "center" });
        });
        row.appendChild(go);
      }
      body.appendChild(row);
      var ll = linkLine(j);
      if (ll) body.appendChild(ll);
      body.appendChild(approvalBox(j));
      item.appendChild(body);
      head.addEventListener("click", function () {
        var open = item.classList.toggle("open");
        head.setAttribute("aria-expanded", String(open));
      });
      into.appendChild(item);
    }
    active.forEach(function (j) { renderJob(j, box); });
    if (doneBox) {
      box.appendChild(doneFold);
      done.forEach(function (j) { renderJob(j, doneBox); });
    }
  })();

  /* ---------- 활성 4채널 주제 요약 ---------- */
  (function renderTopics() {
    var box = document.getElementById("topicGrid");
    if (!box) return;
    var chans = ((QUEUE.topics || {}).channels) || [];
    chans.forEach(function (c) {
      var card = el("div", "topic");
      card.appendChild(el("p", "tname", c.name || c.id));
      var list = el("div", "tlist");
      (c.ideas || []).forEach(function (i) {
        var row = el("div", "trow");
        row.appendChild(el("span", "ttext", i.text));
        var st = i.status || "초안";
        var cls = st === "게시" ? "st-done" : (st === "보류" ? "st-block" : (st === "초안" ? "st-wait" : "st-run"));
        row.appendChild(el("span", "tstat " + cls, st));
        list.appendChild(row);
      });
      card.appendChild(list);
      box.appendChild(card);
    });
  })();

  /* ---------- 10단계 스테퍼 ---------- */
  function drawStepper() {
    var box = document.getElementById("stepper");
    box.innerHTML = "";
    var done = 0;
    STAGES.forEach(function (s, i) {
      var k = stateKey(i, s);
      if (k === "done") done += 1;
      var li = el("li");
      var b = el("button", "node " + STATE[k].cls);
      b.type = "button";
      b.setAttribute("aria-label", s.n + "단계 " + s.name + " " + STATE[k].label);
      b.appendChild(el("span", "dot", STATE[k].mark));
      b.appendChild(el("span", "nn", String(s.n)));
      b.appendChild(el("span", "nm", s.name));
      b.appendChild(el("span", "sl", STATE[k].label));
      b.addEventListener("click", function () {
        var t = stageCards[i];
        if (!t) return;
        t.openFn();
        t.card.scrollIntoView({ behavior: "smooth", block: "center" });
      });
      li.appendChild(b);
      box.appendChild(li);
    });
    // 위쪽 진행 바는 편별 큐 합산 진행률을 쓴다(단일 0/10 막대는 중복이라 뺐다).
    drawQueueProgress();
  }
  drawStepper();
  document.getElementById("demoChip").addEventListener("click", function () {
    demo = !demo;
    this.setAttribute("aria-pressed", String(demo));
    this.textContent = demo ? "예시 끄기" : "상태 예시 보기";
    drawStepper();
  });

  /* ---------- 컷 보기 ---------- */
  var chips = document.getElementById("epChips");
  var grid = document.getElementById("cutGrid");
  var gateBox = document.getElementById("gateBox");
  var curEp = EPS[0];

  EPS.forEach(function (e) {
    var b = el("button", "chip", e.brand + " · " + (e.duration ? Number(e.duration).toFixed(1) : "?") + "초");
    b.setAttribute("aria-pressed", String(e === curEp));
    b.addEventListener("click", function () {
      curEp = e;
      renderChips();
      renderCuts();
    });
    chips.appendChild(b);
  });
  function renderChips() {
    Array.prototype.forEach.call(chips.children, function (b, i) {
      b.setAttribute("aria-pressed", String(EPS[i] === curEp));
    });
  }
  function renderCuts() {
    grid.innerHTML = "";
    (curEp.cuts || []).forEach(function (c) {
      var b = el("button", "cut");
      var f = el("div", "frame");
      f.appendChild(el("span", null, String(c.n)));
      if (c.kind === "broll") f.appendChild(el("div", "vid", "영상"));
      b.appendChild(f);
      b.appendChild(el("p", "fname", c.asset));
      b.addEventListener("click", function () {
        gateBox.innerHTML = "";
        var box = el("div", "card");
        box.appendChild(el("h2", null, curEp.brand + " " + c.n + "번 컷"));
        var kv = el("div", "kv");
        [["자산", c.asset], ["종류", c.kind === "broll" ? "짧은 영상(B-roll)" : "실사진"],
         ["편 상태", curEp.status], ["길이", (curEp.duration ? Number(curEp.duration).toFixed(1) : "?") + "초"],
         ["게이트 음량", curEp.gate.lufs + " LUFS / TP " + curEp.gate.tp],
         ["끝여운", curEp.gate.tail_silence + "초"], ["암전", (curEp.gate.dark_ratio * 100).toFixed(1) + "%"],
         ["자막 행", curEp.gate.caption_rows + "개"], ["합쇼체", curEp.gate.formal_lines + "건"]
        ].forEach(function (p) {
          var d = el("div");
          d.appendChild(el("b", null, p[0]));
          d.appendChild(el("span", null, String(p[1])));
          kv.appendChild(d);
        });
        box.appendChild(kv);
        var note = el("div", "note", "사진 자리는 이 화면에 넣지 않았습니다. 실제 프레임은 team_inbox의 mp4에서 뽑아 '기준 프레임 비교' 칸에 넣으면 슬롯 좌표로 확인할 수 있습니다.");
        note.style.marginTop = "10px";
        box.appendChild(note);
        gateBox.appendChild(box);
      });
      grid.appendChild(b);
    });
  }
  renderCuts();

  /* ---------- 주간 품질 진화 ---------- */
  (function kaizen() {
    var box = document.getElementById("kaizenCard");
    if (!box) return;
    var K = window.APP_KAIZEN || {};
    var lead = document.getElementById("kaizenLead");
    if (lead) {
      lead.textContent = (K.routine || "일요일 21:00 회고") + "가 채우는 카드입니다. 규칙 승격과 편성 변경은 제안까지만 하고 자동 적용하지 않습니다.";
    }
    (K.lines || []).forEach(function (t) {
      box.appendChild(el("p", "kline", t));
    });
    var ms = K.metrics || [];
    if (ms.length) {
      var tb = el("div", "ktable");
      ms.forEach(function (m) {
        var row = el("div", "krow");
        row.appendChild(el("span", "kname", m.name));
        var val = (m.now === "" || m.now === undefined || m.now === null)
          ? (m.state || "측정 전")
          : (m.now + (m.unit || "") + (m.state ? " · " + m.state : ""));
        row.appendChild(el("span", "kval" + (m.now === "" || m.now === undefined ? " muted" : ""), val));
        tb.appendChild(row);
      });
      box.appendChild(tb);
    }
    var tr = K.topic_ratio;
    if (tr) {
      box.appendChild(el("h3", null, "주제별 이번 주 평균 (확대 1.3배 · 축소 0.6배 기준)"));
      var list = el("div", "ktable");
      (tr.rows || []).forEach(function (r) {
        var row = el("div", "krow");
        row.appendChild(el("span", "kname", r.topic + " (" + r.n + "편)"));
        row.appendChild(el("span", "kval", "평균 " + r.avg_views + "회 · 전체의 " + r.ratio + "배"));
        list.appendChild(row);
      });
      box.appendChild(list);
      [tr.expand, tr.shrink].forEach(function (x) {
        if (!x) return;
        box.appendChild(el("p", "kline", (x.met ? "제안 · " : "제안 없음 · ") + x.suggest + " — " + x.reason));
      });
    }
    box.appendChild(el("h3", null, "규칙 승격 제안"));
    var pr = K.promotions || [];
    if (!pr.length) box.appendChild(el("p", "kline muted", "이번 주 승격 제안은 없습니다."));
    pr.forEach(function (p) {
      box.appendChild(el("p", "kline", p.rule + " — " + (p.why || "") + " (제안 · 자동 적용 안 함)"));
    });
    var hy = K.hypothesis;
    if (hy) {
      box.appendChild(el("h3", null, "다음 주 시험할 가설"));
      box.appendChild(el("p", "kline", hy.text + " · " + (hy.test || "")));
      box.appendChild(el("p", "kline muted", "결과: " + (hy.result || hy.state || "시험 전") + " — 실패하면 폐기합니다."));
    }
    var when = String(K.measured_at || "");
    var m = when.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/);
    var nice = m ? (m[2] + "/" + m[3] + " " + m[4] + ":" + m[5]) : "-";
    var note = el("p", "note", "숫자는 Drive live_stats.json 실측입니다. 측정 " + nice);
    box.appendChild(note);
  })();

  /* ---------- 규칙표 ---------- */
  var rc = document.getElementById("ruleChips");
  var tbody = document.querySelector("#ruleTable tbody");
  var LABEL = { code: ["코드", "code"], eye: ["눈", "eye"], doc: ["문서", "warn"], plan: ["게이트 예정", "plan"], old: ["폐기", "bad"] };
  var FILTERS = [["all", "전체"], ["code", "코드"], ["eye", "눈"], ["doc", "문서"], ["plan", "게이트 예정"], ["old", "폐기"]];
  var curF = "all";
  FILTERS.forEach(function (f) {
    var b = el("button", "chip", f[1]);
    b.setAttribute("aria-pressed", String(f[0] === curF));
    b.addEventListener("click", function () {
      curF = f[0];
      Array.prototype.forEach.call(rc.children, function (x, i) {
        x.setAttribute("aria-pressed", String(FILTERS[i][0] === curF));
      });
      renderRules();
    });
    rc.appendChild(b);
  });
  function renderRules() {
    tbody.innerHTML = "";
    TABLE.filter(function (r) { return curF === "all" || r.state === curF; }).forEach(function (r) {
      var tr = el("tr");
      var td1 = el("td");
      td1.appendChild(el("b", null, r.item));
      tr.appendChild(td1);
      tr.appendChild(el("td", null, r.std));
      tr.appendChild(el("td", "mono", r.src));
      var td4 = el("td");
      var lb = LABEL[r.state] || ["?", ""];
      td4.appendChild(el("span", "b " + lb[1], lb[0]));
      tr.appendChild(td4);
      tbody.appendChild(tr);
    });
  }
  renderRules();

  /* ---------- 기준 프레임 비교 ---------- */
  var tpl = "card";
  var slotsSpec = function () {
    return tpl === "card" ? (RULES.card ? RULES.card.slots : {}) : (RULES.photo_template ? RULES.photo_template.slots : {});
  };
  function drawSlots(container) {
    container.innerHTML = "";
    var slots = slotsSpec();
    Object.keys(slots).forEach(function (name) {
      var s = slots[name];
      var d = el("div", "slot");
      d.style.left = (s.x[0] * 100) + "%";
      d.style.width = ((s.x[1] - s.x[0]) * 100) + "%";
      d.style.top = (s.y[0] * 100) + "%";
      d.style.height = ((s.y[1] - s.y[0]) * 100) + "%";
      var em = el("em", null, name);
      d.appendChild(em);
      container.appendChild(d);
    });
  }
  drawSlots(document.getElementById("refSlots"));

  // 기준 프레임 그림은 개인 채널 화면 캡처라 공개 저장소에 넣지 않았다. 없으면 그 사실을 화면에 적는다.
  var refImg = document.getElementById("refImg");
  if (refImg) {
    var refFailed = function () {
      refImg.style.display = "none";
      var box = document.getElementById("refFrame");
      if (box && !document.getElementById("refMissing")) {
        var m = el("div", "empty", "기준 프레임 그림은 공개 저장소에 넣지 않았습니다(내부 방침). 로컬 reference/reference-card.png 를 두면 여기에 보입니다. 아래 초록 슬롯 좌표는 config/rules.json 값이라 그림이 없어도 그대로 그립니다.");
        m.id = "refMissing";
        box.appendChild(m);
      }
    };
    refImg.addEventListener("error", refFailed);
    // 이미 실패한 뒤에 스크립트가 붙는 경우가 있어 상태를 직접 확인한다
    if (refImg.complete && refImg.naturalWidth === 0) { refFailed(); }
  }

  document.querySelectorAll("#tplChips .chip").forEach(function (b) {
    b.addEventListener("click", function () {
      tpl = b.dataset.tpl;
      document.querySelectorAll("#tplChips .chip").forEach(function (x) {
        x.setAttribute("aria-pressed", String(x === b));
      });
      drawSlots(document.getElementById("refSlots"));

  // 기준 프레임 그림은 개인 채널 화면 캡처라 공개 저장소에 넣지 않았다. 없으면 그 사실을 화면에 적는다.
  var refImg = document.getElementById("refImg");
  if (refImg) {
    var refFailed = function () {
      refImg.style.display = "none";
      var box = document.getElementById("refFrame");
      if (box && !document.getElementById("refMissing")) {
        var m = el("div", "empty", "기준 프레임 그림은 공개 저장소에 넣지 않았습니다(내부 방침). 로컬 reference/reference-card.png 를 두면 여기에 보입니다. 아래 초록 슬롯 좌표는 config/rules.json 값이라 그림이 없어도 그대로 그립니다.");
        m.id = "refMissing";
        box.appendChild(m);
      }
    };
    refImg.addEventListener("error", refFailed);
    // 이미 실패한 뒤에 스크립트가 붙는 경우가 있어 상태를 직접 확인한다
    if (refImg.complete && refImg.naturalWidth === 0) { refFailed(); }
  }
      drawSlots(document.getElementById("cmpSlots"));
      if (cmpImage) measure();
    });
  });

  var cmpImage = null;
  var fileIn = document.getElementById("fileIn");
  var cmpImg = document.getElementById("cmpImg");
  var cmpEmpty = document.getElementById("cmpEmpty");
  function loadFrame(url) {
    var img = new Image();
    img.onload = function () {
      cmpImage = img;
      cmpImg.src = url;
      cmpEmpty.style.display = "none";
      drawSlots(document.getElementById("cmpSlots"));
      measure();
    };
    img.src = url;
  }
  fileIn.addEventListener("change", function () {
    var f = fileIn.files && fileIn.files[0];
    if (!f) return;
    loadFrame(URL.createObjectURL(f));
  });
  // 링크로 프레임을 바로 열 수 있게 (예: app/index.html?frame=../tests/frames/good_card.png#compare)
  var qFrame = new URLSearchParams(location.search).get("frame");
  if (qFrame) loadFrame(qFrame);

  function metrics(data, W, H, slot, bg, tol) {
    var x0 = Math.round(slot.x[0] * W), x1 = Math.round(slot.x[1] * W);
    var y0 = Math.round(slot.y[0] * H), y1 = Math.round(slot.y[1] * H);
    var navy = 0, fill = 0, ink = 0, white = 0, n = 0;
    var lum = [];
    for (var y = y0; y < y1; y++) {
      for (var x = x0; x < x1; x++) {
        var i = (y * W + x) * 4;
        var r = data[i], g = data[i + 1], b = data[i + 2];
        var d = Math.abs(r - bg[0]) + Math.abs(g - bg[1]) + Math.abs(b - bg[2]);
        var L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
        n++;
        lum.push(L);
        if (d <= tol * 3) { navy++; }
        else { fill++; if (L > 60) ink++; }
        if (Math.min(r, g, b) > 200) white++;
      }
    }
    var mean = lum.reduce(function (a, b) { return a + b; }, 0) / Math.max(1, lum.length);
    var vr = lum.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / Math.max(1, lum.length);
    return { n: n, navy: navy / n, fill: fill / n, ink: ink / n, white: white / n, stddev: Math.sqrt(vr) };
  }

  function measure() {
    var out = document.getElementById("cmpResult");
    out.innerHTML = "";
    try {
      measureInner(out);
    } catch (err) {
      var box = el("div", "card");
      box.appendChild(el("h2", null, "슬롯 측정을 못 했습니다"));
      box.appendChild(el("p", "warnline", String(err && err.name) + ": 브라우저가 이 파일의 픽셀 읽기를 막았습니다."));
      box.appendChild(el("div", "note", "file:// 로 열면 캔버스가 막힙니다. 폴더에서 python3 -m http.server 8000 을 실행하고 http://localhost:8000/app/ 로 열어 주세요. GitHub Pages에 올리면 그냥 됩니다."));
      out.appendChild(box);
    }
  }

  function measureInner(out) {
    var img = cmpImage;
    if (!img) return;
    var W = RULES.targets && RULES.targets.shorts ? RULES.targets.shorts.width : 1080;
    var H = RULES.targets && RULES.targets.shorts ? RULES.targets.shorts.height : 1920;
    var cv = document.createElement("canvas");
    cv.width = W; cv.height = H;
    var ctx = cv.getContext("2d");
    ctx.drawImage(img, 0, 0, W, H);
    var data = ctx.getImageData(0, 0, W, H).data;
    var bg = (RULES.card && RULES.card.background_rgb) || [9, 19, 31];
    var tol = (RULES.card && RULES.card.background_tol) || 26;
    var th = tpl === "card" ? RULES.card.thresholds : RULES.photo_template.thresholds;
    var slots = slotsSpec();
    var box = el("div", "card");
    box.appendChild(el("h2", null, "슬롯 측정 (참고용)"));
    var tbl = el("table");
    var thead = el("thead");
    var hr = el("tr");
    ["슬롯", "요구", "측정", "판정"].forEach(function (t) { hr.appendChild(el("th", null, t)); });
    thead.appendChild(hr);
    tbl.appendChild(thead);
    var tb = el("tbody");
    var fail = 0;
    Object.keys(slots).forEach(function (name) {
      var s = slots[name];
      var m = metrics(data, W, H, s, bg, tol);
      var req = s.require;
      var ok, detail;
      if (tpl === "card") {
        if (req === "navy_band") { ok = m.navy >= th.navy_band_min_ratio; detail = "navy " + m.navy.toFixed(2); }
        else if (req === "content") { ok = m.fill >= th.content_min_ratio && m.stddev >= th.content_min_stddev; detail = "fill " + m.fill.toFixed(2) + " / stddev " + m.stddev.toFixed(1); }
        else if (req === "fill") { ok = m.fill >= th.fill_min_ratio; detail = "fill " + m.fill.toFixed(2); }
        else { ok = m.ink >= th.ink_min_ratio; detail = "ink " + m.ink.toFixed(3); }
      } else {
        var need = name === "title_bar" ? th.title_white_min : th.subtitle_white_min;
        ok = m.white >= need;
        detail = "white " + m.white.toFixed(4);
        if (name === "subtitle" && !ok && !(RULES.photo_template.subtitle_required)) { detail += " (자막 없는 컷으로 봄)"; ok = true; }
      }
      if (!ok) fail++;
      var tr = el("tr");
      tr.appendChild(el("td", null, name));
      tr.appendChild(el("td", null, req));
      tr.appendChild(el("td", "mono", detail));
      var td = el("td");
      td.appendChild(el("span", "b " + (ok ? "ok" : "bad"), ok ? "통과" : "어긋남"));
      tr.appendChild(td);
      tb.appendChild(tr);
    });
    tbl.appendChild(tb);
    var tw = el("div", "tablewrap");
    tw.appendChild(tbl);
    box.appendChild(tw);
    var note = el("div", "note", "이 표는 브라우저에서 같은 좌표로 다시 잰 값입니다. 막는 판정은 tools/check_card_layout.py 가 하고, 이 화면은 눈으로 확인하는 보조입니다.");
    note.style.marginTop = "10px";
    box.appendChild(note);
    if (fail) {
      var w = el("p", "warnline", "어긋난 슬롯 " + fail + "개. 게이트를 돌려 확정하세요.");
      box.appendChild(w);
    }
    out.appendChild(box);
  }

  /* ---------- 영상별 승인·반려 초안 (게시·큐 변경 안 함) ---------- */
  var reviewSelect = document.getElementById("approvalJob");
  var reviewPreview = document.getElementById("approvalPreview");
  var reviewTitle = document.getElementById("approvalTitle");
  var reviewMeta = document.getElementById("approvalMeta");
  var reviewOpen = document.getElementById("approvalOpen");
  var decisionReason = document.getElementById("decisionReason");
  var out = document.getElementById("out");
  var apprNote = document.getElementById("apprNote");
  var REVIEW_JOBS = (QUEUE.jobs || []).filter(function (job) {
    return job.status === "승인 대기" || /승인 대기/.test(String(job.state || ""));
  });
  REVIEW_JOBS.forEach(function (job) {
    var option = document.createElement("option");
    option.value = job.id || "";
    option.textContent = (job.channel ? job.channel + " · " : "") + (job.title || job.id || "제목 없음");
    reviewSelect.appendChild(option);
  });
  if (!REVIEW_JOBS.length) {
    var emptyOption = document.createElement("option");
    emptyOption.value = "";
    emptyOption.textContent = "현재 승인 대기 항목 없음";
    reviewSelect.appendChild(emptyOption);
    reviewSelect.disabled = true;
  }
  function selectedReviewJob() {
    return REVIEW_JOBS.filter(function (job) { return job.id === reviewSelect.value; })[0] || null;
  }
  function videoEmbedUrl(raw) {
    try {
      var url = new URL(raw);
      var host = url.hostname.toLowerCase();
      if (host === "youtu.be") {
        var shortId = url.pathname.split("/").filter(Boolean)[0];
        return shortId ? "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(shortId) : "";
      }
      if (host === "youtube.com" || host === "www.youtube.com" || host === "m.youtube.com") {
        var id = "";
        if (url.pathname.indexOf("/shorts/") === 0) id = url.pathname.split("/")[2] || "";
        if (url.pathname === "/watch") id = url.searchParams.get("v") || "";
        return id ? "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(id) : "";
      }
      if (host === "drive.google.com") {
        var match = url.pathname.match(/^\/file\/d\/([A-Za-z0-9_-]+)/);
        return match ? "https://drive.google.com/file/d/" + match[1] + "/preview" : "";
      }
    } catch (e) {}
    return "";
  }
  function renderReview() {
    var job = selectedReviewJob();
    reviewPreview.innerHTML = "";
    reviewOpen.hidden = true;
    if (!job) {
      reviewTitle.textContent = "검토할 항목을 선택하세요";
      reviewMeta.textContent = "현재 승인 대기 중인 항목이 없습니다.";
      reviewPreview.appendChild(el("div", "review-empty", "승인 대기 영상 없음"));
      return;
    }
    reviewTitle.textContent = job.title || "제목 없음";
    reviewMeta.textContent = [job.channel || "채널 미기재", job.state || job.status || "상태 미기재", job.updated_at || ""].filter(Boolean).join(" · ");
    var mediaUrl = job.link && job.link.url ? String(job.link.url) : "";
    var embed = videoEmbedUrl(mediaUrl);
    if (embed) {
      var frame = document.createElement("iframe");
      frame.src = embed;
      frame.title = (job.title || "영상") + " 9:16 미리보기";
      frame.loading = "lazy";
      frame.referrerPolicy = "strict-origin-when-cross-origin";
      frame.allow = "accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; web-share";
      frame.allowFullscreen = true;
      reviewPreview.appendChild(frame);
    } else {
      reviewPreview.appendChild(el("div", "review-empty", mediaUrl ? "이 링크는 미리보기를 지원하지 않습니다. 영상 링크를 열어 확인하세요." : "영상 링크가 없어 미리보기를 표시할 수 없습니다."));
    }
    if (mediaUrl) {
      reviewOpen.href = mediaUrl;
      reviewOpen.hidden = false;
    }
  }
  reviewSelect.addEventListener("change", renderReview);
  renderReview();

  function localStamp(d) {
    function p2(n) { return (n < 10 ? "0" : "") + n; }
    return d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate()) + " " + p2(d.getHours()) + ":" + p2(d.getMinutes());
  }
  function recFileName(rec) {
    var at = String(rec.at || "");
    var stamp = at.slice(0, 10).replace(/-/g, "") + "-" + at.slice(11, 16).replace(":", "");
    return "approval_" + (rec.episode_key || "episode") + "_" + rec.action + "_" + stamp + ".json";
  }
  function makeReviewRecord(action) {
    var job = selectedReviewJob();
    var reason = decisionReason.value.trim();
    if (!job) { apprNote.textContent = "검토할 승인 대기 영상을 선택해 주세요."; return; }
    if (action === "반려" && !reason) {
      apprNote.textContent = "반려 사유를 입력해야 반려 기록을 만들 수 있습니다.";
      decisionReason.focus();
      return;
    }
    var rec = {
      episode: job.title || "",
      episode_key: job.id || "",
      channel: job.channel || "",
      action: action,
      reason: reason,
      actor: (ROLES.owner_approval && ROLES.owner_approval.owner) || "대표님",
      at: localStamp(new Date())
    };
    out.value = JSON.stringify(rec, null, 2);
    var doneLine = document.getElementById("apprDone");
    doneLine.textContent = action + " 기록 초안이 만들어졌습니다 · " + recFileName(rec);
    doneLine.classList.toggle("bad", action === "반려");
    doneLine.hidden = false;
    var fold = document.getElementById("apprFold");
    fold.hidden = false;
    fold.open = false;
    apprNote.textContent = "구글 시트로 " + action + " 전송 중…";
    postApprovalToSheet(job, action, reason).then(function () {
      doneLine.textContent = "✅ " + action + " 시트 전송 완료 · " + recFileName(rec);
      apprNote.textContent = "구글 시트에 바로 기록됐습니다.";
    }).catch(function (err) {
      doneLine.textContent = "⚠️ 시트 전송 실패 (" + (err && err.message ? err.message : "network") + ") · 로컬 초안만 생성됨";
      doneLine.classList.add("bad");
      apprNote.textContent = "서버 전송에 실패했습니다. 네트워크 상태를 확인하고 다시 눌러 주세요.";
    });
  }
  document.getElementById("decisionApprove").addEventListener("click", function () { makeReviewRecord("승인"); });
  document.getElementById("decisionReject").addEventListener("click", function () { makeReviewRecord("반려"); });
  var APPR = window.APP_APPROVALS || [];
  (function renderApprovals() {
    var tb = document.querySelector("#apprTable tbody");
    if (!APPR.length) {
      var tr = el("tr");
      var td = el("td", null, "아직 가져온 기록이 없습니다.");
      td.colSpan = 6;
      td.style.color = "var(--muted)";
      tr.appendChild(td);
      tb.appendChild(tr);
      return;
    }
    APPR.slice().reverse().forEach(function (r) {
      var tr = el("tr");
      [r.episode, r.cut, r.action, r.memo || "", r.actor, r.at].forEach(function (v, i) {
        var td = el("td", i === 5 ? "mono" : null, String(v));
        if (i === 2) {
          td.innerHTML = "";
          td.appendChild(el("span", "b " + (r.action === "승인" ? "ok" : "bad"), r.action));
        }
        tr.appendChild(td);
      });
      tb.appendChild(tr);
    });
  })();

  document.getElementById("btnCopy").addEventListener("click", function () {
    if (!out.value) return;
    navigator.clipboard.writeText(out.value).then(function () {
      apprNote.textContent = "복사했습니다. team_inbox 파일에 붙여 넣으세요.";
    }, function () {
      out.select();
      apprNote.textContent = "복사 권한이 없어 글자를 선택해 두었습니다. 직접 복사해 주세요.";
    });
  });
  document.getElementById("btnDl").addEventListener("click", function () {
    if (!out.value) return;
    var blob = new Blob([out.value], { type: "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = recFileName(JSON.parse(out.value));
    a.click();
    apprNote.textContent = "파일로 내려받았습니다. team_inbox에 올리면 원본이 됩니다.";
  });

  /* ---------- 본인 인증 · 업로드 대기 상단 배너 + 앱 아이콘 배지 ---------- */
  (function renderAuthAlert() {
    var alertEl = document.getElementById("authAlert");
    var data = (QUEUE && QUEUE.upload_auth_alert) || {
      pending_count: 0,
      message: ""
    };
    var cnt = Number(data.pending_count || 0);
    if (alertEl) {
      if (cnt > 0) {
        alertEl.textContent = "⚠️ " + data.message;
        alertEl.hidden = false;

    var clearedKey = "yt_auth_cleared_" + String(data.updated_at || data.message || "1").slice(0, 24);
    var alreadyCleared = false;
    try { alreadyCleared = localStorage.getItem(clearedKey) === "1"; } catch (e) {}
    if (alreadyCleared) {
      alertEl.hidden = true;
      document.body.classList.remove("auth-alert-active");
      document.title = "유튜브 제작 파이프라인";
      if (navigator.clearAppBadge) navigator.clearAppBadge().catch(function () {});
      return;
    }
    if (cnt > 0 && !document.getElementById("authModal")) {
      var ov = document.createElement("div");
      ov.id = "authModal";
      ov.style.cssText = "position:fixed;inset:0;z-index:10000;background:rgba(4,9,18,0.78);display:flex;align-items:center;justify-content:center;padding:20px;";
      ov.innerHTML = '<div style="max-width:340px;width:100%;background:#11243c;border:2px solid #ef4444;border-radius:16px;padding:20px;box-shadow:0 0 32px rgba(239,68,68,0.5);text-align:center;color:#f8fafc;">'
        + '<div style="font-size:28px;margin-bottom:6px;">🚨</div>'
        + '<div style="font-size:15px;font-weight:800;color:#fca5a5;margin-bottom:8px;">대표님 본인 인증 대기 중</div>'
        + '<div style="font-size:13px;line-height:1.5;color:#e2e8f0;margin-bottom:16px;">' + (data.message || "") + '</div>'
        + '<button type="button" id="authModalClear" style="width:100%;padding:11px;border:none;border-radius:10px;background:#10b981;color:#fff;font-size:14px;font-weight:800;cursor:pointer;margin-bottom:8px;">✅ 인증 완료 (경고 해제)</button>'
        + '<button type="button" id="authModalOk" style="width:100%;padding:10px;border:1px solid rgba(148,163,184,0.35);border-radius:10px;background:rgba(255,255,255,0.06);color:#cbd5e1;font-size:13px;font-weight:700;cursor:pointer;">나중에 (화면만 보기)</button>'
        + '</div>';
      document.body.appendChild(ov);
      document.getElementById("authModalOk").onclick = function () { ov.remove(); };
      document.getElementById("authModalClear").onclick = function () {
        try { localStorage.setItem(clearedKey, "1"); } catch (e) {}
        ov.remove();
        alertEl.hidden = true;
        document.body.classList.remove("auth-alert-active");
        document.title = "유튜브 제작 파이프라인";
        if (navigator.clearAppBadge) navigator.clearAppBadge().catch(function () {});
        postApprovalToSheet({ channel: "SYSTEM", id: "yt_auth_cleared", title: "[인증 해제] YouTube Studio 본인 인증 완료" }, "보류", "대표님 팝업 1탭 해제").catch(function () {});
      };
    }

      } else {
        alertEl.hidden = true;
      }
    }
    if (cnt > 0) {
      document.body.classList.add("auth-alert-active");
      document.title = "(" + cnt + ") 유튜브 제작 파이프라인";
      if (navigator.setAppBadge) navigator.setAppBadge(cnt).catch(function () {});
    } else {
      document.body.classList.remove("auth-alert-active");
      document.title = "유튜브 제작 파이프라인";
      if (navigator.clearAppBadge) navigator.clearAppBadge().catch(function () {});
    }
  })();
})();
