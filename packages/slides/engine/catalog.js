/* 템플릿 모음: 기본 템플릿(틀) × 색 묶음 × 글꼴로 만든 약 1000개의 템플릿과 그 분류.
   - 템플릿은 저장하지 않고 id에서 그때그때 만든다. id = "v-<분류>-<색 번호><틀 번호>" (예: v-kor-03).
     표의 순서를 바꾸면 이미 만든 슬라이드의 모양이 바뀌므로, 새 색·틀은 항상 표의 끝에 더한다.
   - 결과는 사용자 양식과 같은 꼴 { id, base, vars, fonts } 이라 themes.js의 resolve가 그대로 그린다.
   - 브라우저(window.DeckCatalog)와 서버(require) 양쪽에서 쓴다. */
(function (g) {
  "use strict";

  /* ---------- 색 계산 ---------- */
  function rgb(hex) { var n = parseInt(String(hex).replace("#", ""), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
  function toHex(r, gg, b) { return "#" + [r, gg, b].map(function (v) { var s = Math.round(Math.max(0, Math.min(255, v))).toString(16); return s.length < 2 ? "0" + s : s; }).join(""); }
  function hsl(hex) {
    var c = rgb(hex).map(function (v) { return v / 255; }), mx = Math.max.apply(0, c), mn = Math.min.apply(0, c), l = (mx + mn) / 2, h = 0, s = 0, d = mx - mn;
    if (d) {
      s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
      h = mx === c[0] ? (c[1] - c[2]) / d + (c[1] < c[2] ? 6 : 0) : mx === c[1] ? (c[2] - c[0]) / d + 2 : (c[0] - c[1]) / d + 4;
      h *= 60;
    }
    return [h, s * 100, l * 100];
  }
  function fromHsl(h, s, l) {
    s /= 100; l /= 100;
    var k = function (n) { return (n + h / 30) % 12; }, a = s * Math.min(l, 1 - l);
    var f = function (n) { return l - a * Math.max(-1, Math.min(k(n) - 3, 9 - k(n), 1)); };
    return toHex(f(0) * 255, f(8) * 255, f(4) * 255);
  }
  function lum(hex) {
    var c = rgb(hex).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function contrast(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  /* 밝은 지면: 흰 글자가 얹혀도 읽히도록(4.5:1) 강조색을 어둡게 누른다 */
  function forLight(hex) {
    var c = hsl(hex), l = c[2], out = hex;
    while (contrast(out, "#ffffff") < 4.5 && l > 8) { l -= 2; out = fromHsl(c[0], c[1], l); }
    return out;
  }
  /* 어두운 지면: 바탕 위에서 또렷하도록 강조색을 밝힌다 */
  function forDark(hex, sheet) {
    var c = hsl(hex), l = c[2], s = Math.max(c[1], 45), out = fromHsl(c[0], s, l);
    while (contrast(out, sheet) < 5.5 && l < 90) { l += 2; out = fromHsl(c[0], s, l); }
    return out;
  }
  function rgba(hex, a) { var c = rgb(hex); return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }

  /* ---------- 틀: 기본 템플릿 중 색을 바꿔 쓸 수 있는 것 ---------- */
  var FAMS = {
    cr: { base: "classroom", label: "교실", mode: "light", desc: "흰 지면과 색 띠" },
    tb: { base: "textbook", label: "교과서", mode: "light", desc: "왼쪽 색 띠와 정돈된 지면" },
    el: { base: "elementary", label: "동글", mode: "light", desc: "둥근 카드와 큰 글씨" },
    lb: { base: "lab", label: "모눈", mode: "light", desc: "모눈 공책과 선" },
    ed: { base: "editorial", label: "매거진", mode: "light", desc: "잡지 지면과 굵은 괘선" },
    bt: { base: "bento", label: "블록", mode: "light", desc: "둥근 블록 배치" },
    pc: { base: "papercraft", label: "종이", mode: "paper", desc: "색종이 공작 지면" },
    ar: { base: "archive", label: "기록", mode: "dark", desc: "어두운 지면과 밝은 카드" },
    bd: { base: "board", label: "칠판", mode: "board", desc: "칠판과 분필 글씨" },
    gx: { base: "galaxy", label: "글래스", mode: "glass", desc: "어두운 하늘과 유리 카드" }
  };

  function neutrals(fam, accent) {
    var h = hsl(accent)[0];
    var L = function (s, l) { return fromHsl(h, s, l); };
    switch (fam) {
      case "el": return { bg: L(60, 90), sheet: L(70, 98), card: "#ffffff", line: L(40, 88), ink: L(40, 18), muted: L(15, 42) };
      case "ed": return { bg: L(10, 88), sheet: "#ffffff", card: L(18, 96), line: L(12, 85), ink: L(15, 8), muted: L(8, 36) };
      case "lb": return { bg: L(25, 91), sheet: L(40, 98.5), card: "#ffffff", line: L(30, 86), ink: L(50, 13), muted: L(20, 38) };
      case "bt": return { bg: L(16, 88), sheet: L(20, 94), card: "#ffffff", line: L(16, 88), ink: L(35, 9), muted: L(14, 40) };
      case "tb": return { bg: L(8, 90), sheet: "#ffffff", card: L(20, 96), line: L(14, 88), ink: L(20, 13), muted: L(10, 40) };
      case "ar": return { bg: L(25, 5), sheet: L(20, 10), card: L(18, 14), line: L(14, 26), ink: L(15, 94), muted: L(10, 66) };
      case "bd": return { bg: L(30, 9), sheet: L(28, 17), card: "rgba(255,255,255,.06)", line: "rgba(240,242,234,.22)", ink: "#f0f2ea", muted: L(12, 76) };
      case "gx": return { bg: L(65, 5), sheet: L(55, 11), card: "rgba(255,255,255,.07)", line: rgba(L(70, 75), 0.26), ink: L(60, 96), muted: L(30, 76) };
      case "pc": return {};
      default: return { bg: L(18, 91), sheet: "#ffffff", card: L(28, 96.5), line: L(20, 88), ink: L(38, 13), muted: L(12, 40) };
    }
  }

  /* ---------- 분류와 색 묶음 ----------
     색 묶음: "이름|강조색|둘째 강조색|형광펜" (형광펜은 밝은 지면에서만 쓰고, 어두운 지면은 강조색으로 만든다) */
  var GROUPS = [
    { key: "basic", label: "기본" },
    { key: "subject", label: "교과" },
    { key: "level", label: "학교급" },
    { key: "use", label: "쓰임" },
    { key: "season", label: "계절·행사" },
    { key: "mood", label: "분위기" }
  ];

  var SUBS = [
    { key: "kor", group: "subject", label: "국어", fams: ["tb", "ed", "cr", "pc", "bd"], fonts: [["myeongjo", "noto"], ["gowunbatang", "pretendard"], ["hahmlet", "suit"]],
      pals: ["먹빛|#2b2f3a|#b23a2e|#f3e3a1", "쪽빛|#22427a|#c0582f|#ffe08a", "단풍|#9a3b26|#2f5d50|#ffd9a8", "솔잎|#2f5d4a|#b5532d|#e6efb0", "자줏빛|#5b2a5e|#c2862b|#f6d6e8", "한지|#6b4f2e|#2d5b7a|#f5e2b8"] },
    { key: "math", group: "subject", label: "수학", fams: ["lb", "cr", "bt", "gx", "tb"], fonts: [["plex", "plex"], ["suit", "suit"], ["wanted", "pretendard"]],
      pals: ["제도 파랑|#1d4ed8|#f97316|#fde68a", "그래프 초록|#0f766e|#e11d48|#bbf7d0", "함수 보라|#6d28d9|#f59e0b|#e9d5ff", "각도 주황|#c2410c|#1e40af|#fed7aa", "증명 남색|#1e3a8a|#dc2626|#fef08a", "기하 청록|#0e7490|#a21caf|#a5f3fc"] },
    { key: "eng", group: "subject", label: "영어", fams: ["ed", "cr", "bt", "el", "ar"], fonts: [["wanted", "pretendard"], ["suit", "suit"], ["pretendard", "pretendard"]],
      pals: ["런던 레드|#c8102e|#0b3d91|#ffe3e3", "옥스퍼드 블루|#0a2e5c|#d4a017|#fff1b8", "민트 회화|#0f9d8a|#ef6c3a|#c9f5ec", "선셋 오렌지|#e8590c|#5f3dc4|#ffe0c2", "브루클린 회색|#343a40|#f03e3e|#ffec99", "라벤더 북|#7048e8|#f76707|#e5dbff"] },
    { key: "soc", group: "subject", label: "사회", fams: ["cr", "ed", "bt", "tb", "ar"], fonts: [["suit", "pretendard"], ["pretendard", "pretendard"], ["hahmlet", "pretendard"]],
      pals: ["지도 파랑|#1971c2|#e8590c|#d0ebff", "시민 초록|#2b8a3e|#c92a2a|#d3f9d8", "신문 흑백|#212529|#e03131|#fff3bf", "경제 남색|#1b3a6b|#f08c00|#ffe8cc", "토론 주홍|#d9480f|#1864ab|#fff0e0", "세계 청록|#0c8599|#9c36b5|#c5f6fa"] },
    { key: "hist", group: "subject", label: "역사", fams: ["tb", "ar", "ed", "pc", "bd"], fonts: [["myeongjo", "noto"], ["blackhan", "noto"], ["gowunbatang", "pretendard"]],
      pals: ["고서 갈색|#7a4b26|#2f5a6e|#f3dfb5", "단청 적색|#b02e26|#1f6f5c|#ffd8a8", "청자|#3f7f77|#a8552c|#d8efe6", "흑요석|#2d2a32|#c4932b|#f2e2b6", "왕실 보라|#5a2d82|#d4a017|#ecdcf7", "기와 회청|#3b4a5c|#b8502a|#e3e8ef"] },
    { key: "sci", group: "subject", label: "과학", fams: ["lb", "gx", "cr", "bt", "bd"], fonts: [["plex", "pretendard"], ["wanted", "pretendard"], ["suit", "suit"]],
      pals: ["실험 파랑|#0b63ce|#ff6b35|#cfe5ff", "엽록소|#2f9e44|#f76707|#d8f5a2", "화학 보라|#7b2cbf|#ff9f1c|#ead9ff", "지구 청록|#087f8c|#e76f51|#c3f0ec", "우주 남색|#2b2d8f|#ffb703|#dcd9ff", "용암 주황|#d9480f|#1d3557|#ffd8c2"] },
    { key: "info", group: "subject", label: "정보", fams: ["gx", "lb", "bt", "ar", "cr"], fonts: [["plexmono", "plex"], ["wanted", "pretendard"], ["plex", "plex"]],
      pals: ["터미널 초록|#12b886|#f59f00|#c3fae8", "코드 파랑|#4263eb|#f783ac|#dbe4ff", "네온 보라|#9c36b5|#20c997|#f3d9fa", "사이버 청록|#0b7285|#fa5252|#c5f6fa", "다크 회색|#495057|#4dabf7|#e9ecef", "픽셀 주황|#e8590c|#3b5bdb|#ffe8cc"] },
    { key: "tech", group: "subject", label: "기술·가정", fams: ["bt", "cr", "pc", "lb", "el"], fonts: [["suit", "pretendard"], ["gowun", "pretendard"], ["pretendard", "pretendard"]],
      pals: ["공구 노랑|#e0a800|#2f3e46|#fff3bf", "주방 토마토|#d6402b|#2b8a3e|#ffe3dc", "목공 갈색|#8b5a2b|#2a6f97|#f3e1c7", "생활 민트|#20a39e|#ef476f|#cdf5f1", "설계 남색|#1f3b73|#f77f00|#dde6f7", "텃밭 초록|#4c9a2a|#e07a5f|#e2f5d0"] },
    { key: "music", group: "subject", label: "음악", fams: ["ed", "gx", "el", "ar", "cr"], fonts: [["hahmlet", "pretendard"], ["jua", "gowun"], ["wanted", "pretendard"]],
      pals: ["오선지 검정|#1a1a1a|#d6336c|#ffe066", "재즈 버건디|#7b1e3b|#e0a33a|#f8d7e0", "피아노 남색|#14213d|#fca311|#fff0c2", "왈츠 분홍|#d6336c|#5c7cfa|#ffdeeb", "국악 청홍|#1c5d99|#c1121f|#dbeafe", "록 레드|#c92a2a|#212529|#ffc9c9"] },
    { key: "art", group: "subject", label: "미술", fams: ["pc", "ed", "el", "cr", "gx"], fonts: [["gaegu", "pretendard"], ["hahmlet", "pretendard"], ["jua", "gowun"]],
      pals: ["물감 코랄|#ef5b5b|#1b998b|#ffd6d6", "크레파스 노랑|#e9a400|#3d5a80|#fff1b8", "수채 하늘|#3a86ff|#ff006e|#d7e8ff", "인상파 보라|#6a4c93|#f4a261|#e8dcf5", "팔레트 초록|#2a9d8f|#e76f51|#d4f1ed", "먹선 흑백|#2b2b2b|#e63946|#f1f1f1"] },
    { key: "pe", group: "subject", label: "체육", fams: ["bt", "cr", "el", "ar", "bd"], fonts: [["blackhan", "pretendard"], ["suit", "suit"], ["dohyeon", "pretendard"]],
      pals: ["운동장 초록|#2f9e44|#f76707|#d3f9d8", "트랙 빨강|#e03131|#1c7ed6|#ffe3e3", "팀 파랑|#1864ab|#fab005|#d0ebff", "형광 라임|#74b816|#212529|#e9fac8", "코트 주황|#e8590c|#343a40|#ffe8cc", "응원 보라|#7048e8|#fcc419|#e5dbff"] },
    { key: "eth", group: "subject", label: "도덕", fams: ["tb", "cr", "ed", "el", "pc"], fonts: [["gowunbatang", "pretendard"], ["gowun", "pretendard"], ["myeongjo", "noto"]],
      pals: ["새벽 하늘|#3b5ba5|#e07a5f|#dfe7fb", "올리브|#6b7f3a|#b5562c|#eef2d6", "차분한 청록|#2a7f7f|#d08c2b|#d6efef", "흙빛|#8a5a44|#3d6b8c|#f2e0d6", "연보라 마음|#7d5ba6|#e29d4d|#ece3f6", "잿빛 남색|#34495e|#e67e22|#e5ebf0"] },

    { key: "low", group: "level", label: "초등 저학년", fams: ["el", "pc", "cr", "bt", "gx"], fonts: [["jua", "gowun"], ["gaegu", "gowun"], ["dohyeon", "gowun"]],
      pals: ["사탕 분홍|#ef476f|#118ab2|#ffd6e0", "병아리 노랑|#f4a100|#3a86ff|#fff2b3", "하늘 파랑|#2d8cf0|#ff7b54|#d8ecff", "풀잎 연두|#52b788|#f77f00|#d8f3dc", "포도 보라|#8e5bd6|#ffb703|#ebdffb", "귤 주황|#f3722c|#277da1|#ffe1cc"] },
    { key: "upper", group: "level", label: "초등 고학년", fams: ["el", "cr", "bt", "lb", "pc"], fonts: [["jua", "pretendard"], ["dohyeon", "pretendard"], ["suit", "suit"]],
      pals: ["모험 파랑|#1c7ed6|#f76707|#d0ebff", "숲 탐험|#2b8a3e|#e8590c|#d3f9d8", "탐정 남색|#364fc7|#f59f00|#dbe4ff", "체리 빨강|#e03131|#1098ad|#ffe3e3", "바다 청록|#0c8599|#f06595|#c5f6fa", "해바라기|#e67700|#5f3dc4|#fff3bf"] },
    { key: "middle", group: "level", label: "중학교", fams: ["cr", "bt", "lb", "tb", "ar"], fonts: [["suit", "pretendard"], ["pretendard", "pretendard"], ["wanted", "pretendard"]],
      pals: ["교복 남색|#1f3a68|#e8590c|#ffe08a", "체크 빨강|#c92a2a|#1c3d6e|#ffe3e3", "민트 노트|#12a594|#f06543|#cff5ef", "청바지 파랑|#2f5fa7|#f2b134|#dbe6f7", "라일락|#845ef7|#ff922b|#ede6ff", "올리브 그린|#5c7f2e|#d9480f|#e9f2d0"] },
    { key: "high", group: "level", label: "고등학교", fams: ["tb", "cr", "ed", "lb", "ar"], fonts: [["pretendard", "pretendard"], ["myeongjo", "noto"], ["suit", "suit"]],
      pals: ["수능 남색|#172b4d|#e5484d|#ffe08a", "모의고사 회색|#3d4451|#2f80ed|#e8edf5", "집중 청록|#0b6e6e|#e76f51|#cdeeee", "와인 레드|#7a1f2b|#c48a2c|#f6dcdc", "새벽 보라|#4b3f8c|#f2a541|#e4e0f5", "숲 녹색|#2d6a4f|#d9480f|#d8f0e3"] },

    { key: "pres", group: "use", label: "발표·연수", fams: ["bt", "ed", "cr", "gx", "ar"], fonts: [["suit", "suit"], ["wanted", "pretendard"], ["pretendard", "pretendard"]],
      pals: ["코퍼레이트 블루|#1f4fd8|#f59e0b|#dbe5ff", "인디고 라임|#4338ca|#84cc16|#e0e7ff", "차콜 오렌지|#2d3436|#e17055|#ffe6dc", "딥 틸|#0f5f68|#f4a261|#cdeef0", "와인|#7b2d43|#d4a373|#f5dde3", "그라파이트|#374151|#10b981|#e5e7eb"] },
    { key: "parent", group: "use", label: "학부모 설명회", fams: ["cr", "el", "bt", "tb", "pc"], fonts: [["gowun", "pretendard"], ["suit", "pretendard"], ["pretendard", "pretendard"]],
      pals: ["신뢰 남색|#24427d|#e07a5f|#e1e8f6", "따뜻한 코랄|#e76f51|#2a9d8f|#ffe3d8", "연둣빛 성장|#5a9e3a|#d9822b|#e7f4dc", "하늘 소식|#3a7bd5|#f4a261|#dce9fb", "베이지 차분|#8c6a4f|#4a7c8c|#f3e7da", "라벤더 안내|#6c5ce7|#fd9644|#e8e5fc"] },
    { key: "career", group: "use", label: "진로·특강", fams: ["gx", "bt", "ed", "ar", "cr"], fonts: [["wanted", "pretendard"], ["suit", "suit"], ["blackhan", "pretendard"]],
      pals: ["미래 보라|#6741d9|#22b8cf|#e5dbff", "스타트업 주황|#f76707|#1c7ed6|#ffe8cc", "비전 청록|#0ca678|#7048e8|#c3fae8", "드림 블루|#1c7ed6|#fab005|#d0ebff", "열정 레드|#e03131|#212529|#ffe3e3", "밤하늘 남색|#2c2e83|#ffd43b|#dbdcff"] },
    { key: "exam", group: "use", label: "시험·평가", fams: ["tb", "cr", "lb", "bt", "ed"], fonts: [["pretendard", "pretendard"], ["myeongjo", "noto"], ["plex", "plex"]],
      pals: ["정답 빨강|#c92a2a|#1c3d6e|#ffe3e3", "채점 파랑|#1c5fd1|#e8590c|#dbe7ff", "연필 회색|#3b3f46|#f08c00|#fff3bf", "오답노트 주황|#d9480f|#2b6cb0|#ffe5d0", "집중 초록|#2b8a3e|#c2255c|#d3f9d8", "OMR 남색|#1e2a5a|#e03131|#e3e7f5"] },
    { key: "notice", group: "use", label: "행사 안내", fams: ["el", "pc", "bt", "cr", "gx"], fonts: [["jua", "pretendard"], ["blackhan", "pretendard"], ["suit", "suit"]],
      pals: ["축제 분홍|#e64980|#fab005|#ffdeeb", "공연 보라|#7950f2|#ff922b|#e5dbff", "초대장 금빛|#b08900|#2c3e50|#fff3bf", "캠페인 초록|#2f9e44|#f03e3e|#d3f9d8", "알림 파랑|#1971c2|#f76707|#d0ebff", "바자회 주황|#f76707|#0b7285|#ffe8cc"] },

    { key: "spring", group: "season", label: "봄", fams: ["el", "pc", "cr", "ed", "tb"], fonts: [["gowun", "pretendard"], ["jua", "gowun"], ["gowunbatang", "pretendard"]],
      pals: ["벚꽃|#e75f8b|#5b8c5a|#ffe0ea", "개나리|#e3a008|#4f7cac|#fff3b0", "새싹|#5fa84a|#e36d6d|#e3f5d6", "진달래|#c2338a|#3e8e7e|#fadbef", "봄비|#4a8fc2|#f29e4c|#dcebf7", "라일락|#9a72cf|#f2a65a|#efe6fb"] },
    { key: "summer", group: "season", label: "여름", fams: ["cr", "el", "bt", "gx", "pc"], fonts: [["suit", "pretendard"], ["jua", "gowun"], ["wanted", "pretendard"]],
      pals: ["바다|#0077b6|#ff7f50|#caf0f8", "수박|#e63946|#2a9d8f|#ffd6d9", "레몬에이드|#e0b100|#0096c7|#fff7b8", "파도 민트|#00a896|#f4845f|#cff6ef", "열대 주황|#f3722c|#118ab2|#ffe1cf", "한여름 밤|#3a0ca3|#f72585|#e2d9ff"] },
    { key: "autumn", group: "season", label: "가을", fams: ["tb", "pc", "ed", "cr", "ar"], fonts: [["gowunbatang", "pretendard"], ["hahmlet", "pretendard"], ["myeongjo", "noto"]],
      pals: ["단풍 빨강|#c0392b|#6b8e23|#fadbd8", "은행 노랑|#d4a017|#5d4037|#fff1c1", "도토리 갈색|#8d5524|#3e7c59|#f3e0cc", "갈대 베이지|#a68a64|#4a6fa5|#f2ebe0", "홍시 주황|#e2711d|#2f4858|#ffe2cc", "가을 하늘|#2f6690|#d97706|#dbe8f3"] },
    { key: "winter", group: "season", label: "겨울", fams: ["gx", "cr", "el", "ar", "bd"], fonts: [["wanted", "pretendard"], ["gowun", "pretendard"], ["suit", "suit"]],
      pals: ["눈꽃 파랑|#3d7ac8|#e64980|#e3eefb", "크리스마스|#b22234|#1e6f50|#fde2e4", "겨울 숲|#2d6a4f|#c9184a|#dbf0e4", "털실 버건디|#7f1d1d|#d4a373|#f6dede", "은빛 회색|#495867|#4dabf7|#e9edf2", "오로라|#5f3dc4|#20c997|#e5dbff"] },
    { key: "newterm", group: "season", label: "새 학기", fams: ["cr", "el", "bt", "pc", "lb"], fonts: [["jua", "pretendard"], ["suit", "suit"], ["gowun", "pretendard"]],
      pals: ["첫날 노랑|#e6a100|#2463b8|#fff2b3", "새 공책 파랑|#2463eb|#f97316|#dbe6ff", "연두 시작|#4caf50|#ff6b6b|#e0f5e1", "환영 분홍|#e8507a|#3a7bd5|#ffe0ea", "교실 민트|#14a098|#f4845f|#cdf3ef", "새 출발 주황|#ef6c00|#3f51b5|#ffe5cc"] },
    { key: "grad", group: "season", label: "졸업", fams: ["ed", "tb", "cr", "ar", "gx"], fonts: [["hahmlet", "pretendard"], ["gowunbatang", "pretendard"], ["myeongjo", "noto"]],
      pals: ["학사모 남색|#1b2a4a|#c9a227|#f4e7bf", "꽃다발 분홍|#c94f7c|#4a7c59|#f9dde8", "추억 세피아|#7c5a3c|#3e6d8c|#f1e3d3", "금빛 축하|#a67c00|#2c3e50|#fbefc4", "새 길 청록|#127475|#e26d5c|#d3eeee", "별빛 보라|#4a3f8f|#f2c14e|#e4e0f6"] },
    { key: "fest", group: "season", label: "축제·체육대회", fams: ["bt", "el", "pc", "cr", "ar"], fonts: [["blackhan", "pretendard"], ["jua", "pretendard"], ["dohyeon", "pretendard"]],
      pals: ["청팀|#1864ab|#f59f00|#d0ebff", "홍팀|#c92a2a|#1971c2|#ffe3e3", "백팀|#343a40|#f03e3e|#f1f3f5", "축제 보라|#7048e8|#f76707|#e5dbff", "응원 노랑|#e67700|#1c7ed6|#fff3bf", "불꽃 분홍|#d6336c|#fab005|#ffdeeb"] },

    { key: "calm", group: "mood", label: "차분한", fams: ["tb", "cr", "ed", "lb", "ar"], fonts: [["gowunbatang", "pretendard"], ["pretendard", "pretendard"], ["suit", "suit"]],
      pals: ["안개 회청|#4a6274|#c97b63|#e4ebf0", "세이지|#6b8f71|#b5838d|#e5efe6", "모래|#9c8462|#5b7b8c|#f2ebdd", "먹색|#2f3437|#8c7a5b|#ebe8e2", "스톤 블루|#536b8f|#d08c60|#e3e9f2", "라벤더 회색|#6e6a8a|#c8956c|#e9e7f1"] },
    { key: "fresh", group: "mood", label: "산뜻한", fams: ["cr", "el", "bt", "lb", "pc"], fonts: [["suit", "suit"], ["wanted", "pretendard"], ["gowun", "pretendard"]],
      pals: ["민트|#10a37f|#ff6b6b|#ccf3e7", "스카이|#1e90ff|#ff9f43|#d6eaff", "라임|#6aa121|#7b5bd6|#e7f5cf", "피치|#f07167|#0081a7|#ffe0dc", "아쿠아|#00a6c0|#f15bb5|#ccf2f7", "레몬|#d1a300|#3c6e71|#fff5bf"] },
    { key: "warm", group: "mood", label: "따뜻한", fams: ["pc", "tb", "el", "cr", "ed"], fonts: [["gowun", "pretendard"], ["gaegu", "pretendard"], ["gowunbatang", "pretendard"]],
      pals: ["테라코타|#c4683f|#4f6d7a|#f6dfd2", "꿀|#c98a12|#7a4e2d|#fbecc7", "벽돌|#a63d2f|#3d5a4a|#f4d9d3", "캐러멜|#a9693a|#2f6f6a|#f3e2d1", "살구|#e07a4f|#5a7d9a|#fde2d6", "올리브 주황|#8a8f2a|#d9622b|#eef0d0"] },
    { key: "lux", group: "mood", label: "고급스러운", fams: ["ed", "ar", "gx", "tb", "bt"], fonts: [["hahmlet", "pretendard"], ["myeongjo", "noto"], ["wanted", "pretendard"]],
      pals: ["블랙 골드|#1c1c1c|#b8912f|#f1e6c8", "에메랄드|#0d5c4b|#c5a253|#d6ece5", "버건디|#6d1a2c|#c9a66b|#f2dde1", "네이비 실버|#16243f|#9aa5b1|#e2e7ee", "딥 퍼플|#3c1e5a|#d4af37|#e9def3", "차콜 로즈|#3a3335|#c98986|#f2e3e2"] },
    { key: "dark", group: "mood", label: "어두운", fams: ["ar", "gx", "bd"], fonts: [["wanted", "pretendard"], ["blackhan", "noto"], ["suit", "suit"]],
      pals: ["네온 청록|#22d3ee|#f472b6|", "앰버|#fbbf24|#60a5fa|", "라벤더|#a78bfa|#34d399|", "코랄|#fb7185|#38bdf8|", "라임|#a3e635|#f97316|", "스카이|#60a5fa|#fbbf24|", "민트|#34d399|#f472b6|", "골드|#eab308|#ef4444|", "로즈|#f472b6|#a3e635|", "아이스|#93c5fd|#fca5a5|"] }
  ];

  var SUB_BY = {};
  SUBS.forEach(function (s) { SUB_BY[s.key] = s; });

  function parse(id) {
    var m = /^v-([a-z]+)-(\d)(\d)$/.exec(String(id || ""));
    if (!m || !SUB_BY[m[1]]) return null;
    var sub = SUB_BY[m[1]], p = sub.pals[+m[2]], f = sub.fams[+m[3]];
    if (!p || !f) return null;
    return { sub: sub, pi: +m[2], fi: +m[3], pal: p.split("|"), fam: f };
  }
  function fontsOf(x) { return x.sub.fonts[(x.pi + x.fi) % x.sub.fonts.length]; }

  /* 목록용 짧은 정보 */
  function meta(id) {
    var x = parse(id);
    if (!x) return null;
    var F = FAMS[x.fam];
    return { id: id, name: x.pal[0] + " " + F.label, group: x.sub.group, sub: x.sub.key, subLabel: x.sub.label, base: F.base,
      dark: F.mode === "dark" || F.mode === "board" || F.mode === "glass", swatch: x.pal[1],
      desc: x.sub.label + " · " + F.desc + ", " + x.pal[0] + " 색" };
  }

  /* 실제로 그릴 테마 객체 (사용자 양식과 같은 꼴) */
  function get(id) {
    var x = parse(id);
    if (!x) return null;
    var F = FAMS[x.fam], m = meta(id), vars = neutrals(x.fam, x.pal[1]), fonts = fontsOf(x), acc, acc2;
    var light = F.mode === "light" || F.mode === "paper";
    if (light) {
      acc = forLight(x.pal[1]); acc2 = forLight(x.pal[2]);
      vars.accent = acc; vars["accent-ink"] = "#ffffff"; vars.accent2 = acc2;
      vars.mark = x.pal[3] || fromHsl(hsl(acc)[0], 90, 85);
    } else {
      var sheet = /^#/.test(vars.sheet) ? vars.sheet : "#101420";
      acc = forDark(x.pal[1], sheet); acc2 = forDark(x.pal[2], sheet);
      vars.accent = acc; vars.accent2 = acc2;
      vars["accent-ink"] = fromHsl(hsl(acc)[0], 40, 10);
      vars.mark = rgba(acc, 0.42);
    }
    vars["accent-soft"] = rgba(acc, light ? 0.1 : 0.16);
    return { id: id, base: F.base, name: m.name, desc: m.desc, vars: vars, fonts: { display: fonts[0], body: fonts[1] }, catalog: true };
  }

  /* ---------- 디자인 묶음 (engine/families/pack-*.js) ----------
     디자인마다 구조(표지 구성·제목 처리·장식·카드 모양)가 다르고, 디자이너가 고른 색 10가지를 가진다.
     목록 id = "<디자인 id>-c<색 번호>" (예: fm-kor-1-c3). 옛 v- id(색만 바꾼 것)는 읽기만 한다. */
  var EXTRA_SUBS = [
    { key: "green", group: "projector", label: "초록 칠판 투사" },
    { key: "white", group: "projector", label: "화이트보드 투사" }
  ];
  GROUPS.push({ key: "projector", label: "교실 투사" });

  function fams() {
    if (!g.DeckFamilies && typeof require === "function" && typeof module !== "undefined") {
      try {
        var fs = require("fs"), path = require("path"), dir = path.join(__dirname, "families");
        /* 묶음 정의가 실리는 순간 공통 겉모양 도우미(DeckKit)를 쓰므로 먼저 싣는다 */
        if (!g.DeckKit) require(path.join(dir, "kit.js"));
        fs.readdirSync(dir).filter(function (n) { return /^pack-\d+\.js$/.test(n); }).sort().forEach(function (n) { require(path.join(dir, n)); });
      } catch (e) { g.DeckFamilies = g.DeckFamilies || []; }
    }
    return g.DeckFamilies || [];
  }
  function famById(id) { return fams().find(function (f) { return f.id === id; }) || null; }
  function parseF(id) {
    var m = /^(fm-[a-z]+-\d+)-c(\d)$/.exec(String(id || ""));
    if (!m) return null;
    var f = famById(m[1]);
    if (!f || !f.palettes || !f.palettes[+m[2]]) return null;
    return { fam: f, n: +m[2], pal: f.palettes[+m[2]] };
  }
  function subLabel(key) {
    var s = SUB_BY[key] || EXTRA_SUBS.find(function (x) { return x.key === key; });
    return s ? s.label : "";
  }
  function subGroup(key) {
    var s = SUB_BY[key] || EXTRA_SUBS.find(function (x) { return x.key === key; });
    return s ? s.group : "mood";
  }
  function metaF(id) {
    var x = parseF(id);
    if (!x) return null;
    var f = x.fam, v = Object.assign({}, f.vars || {}, x.pal.vars || {});
    return { id: id, name: (NAMES[f.id] || f.name) + " · " + x.pal.name, group: subGroup(f.sub), sub: f.sub, subLabel: subLabel(f.sub), base: f.id,
      family: f.id, swatch: v.accent, desc: subLabel(f.sub) + " · " + (f.desc || "") };
  }
  function getF(id) {
    var x = parseF(id);
    if (!x) return null;
    var m = metaF(id), vars = Object.assign({}, x.fam.vars || {}, x.pal.vars || {});
    if (vars.accent && !vars["accent-soft"]) vars["accent-soft"] = rgba(vars.accent, 0.12);
    return { id: id, base: x.fam.id, name: m.name, desc: m.desc, vars: vars, fonts: Object.assign({}, x.fam.fonts || {}), catalog: true };
  }

  /* 겹치는 디자인 합치기 (2026-12-01 템플릿 평가: 교육과정·교사·HTML·PPT·기업인 5명).
     합친 디자인은 고르기 목록에서만 빠진다. id는 계속 읽히므로 이미 만든 슬라이드는 그대로 그려진다(지우지 않는다).
     값 = 대신 고르면 되는 디자인 */
  var RETIRED = {
    "fm-notice-1": "fm-eng-1",     /* 초대장 봉투 ↔ 펜팔 편지: 봉투·우표 구성이 같음 */
    "fm-lux-1": "fm-grad-1",       /* 금박 액자 ↔ 상장: 겹테두리 액자 구성이 같음 */
    "fm-newterm-1": "fm-middle-1", /* 새 공책 ↔ 스프링 노트: 줄 공책 구성이 같음 */
    "fm-info-2": "fm-info-1",      /* 터미널 ↔ 코드 편집기: 어두운 코드 화면 구조가 같음 */
    "fm-exam-2": "fm-exam-1",      /* 채점 동그라미 ↔ OMR 답안지: 문제 장면이 일반과 같고 ✓ 표시가 정답으로 오해됨 */
    "fm-career-2": "fm-career-1",  /* 명함 이력서 ↔ 실험 노트(기본): 본문이 거의 같고 진로 장면이 없음 */
    "fm-dark-1": "fm-pres-3",      /* 네온 사인: 제목이 속 빈 외곽선이라 읽기 어려움 → 다크 스테이지 */
    "fm-dark-3": "fm-pres-3",      /* 다크 대시보드 ↔ 다크 스테이지 */
    "fm-calm-3": "fm-calm-1",      /* 수평선 ↔ 북유럽 여백 */
    "fm-fresh-3": "fm-fresh-2",    /* 유리 카드 ↔ 큰 원 하나 */
    "fm-parent-3": "fm-parent-2"   /* 일정 달력 ↔ 따뜻한 안내판: 가정 안내 장면이 같은 연수 구조 */
  };
  /* 기본 테마 가운데 디자인 묶음과 목적이 같은 것 (고르기 목록에서만 뺀다) */
  var HIDDEN_BUILTIN = { "projector-green": "fm-green-1", "projector-white": "fm-white-1" };
  /* 디자이너 말 → 교사 말 (보이는 이름만. id는 그대로) */
  var NAMES = { "fm-fresh-1": "둥근 단추", "fm-high-3": "반듯한 격자", "fm-dark-2": "검은 무대 자막", "fm-pres-1": "넓은 여백 발표" };

  var LIST = null;
  function list() {
    if (LIST) return LIST;
    LIST = [];
    fams().forEach(function (f) {
      if (RETIRED[f.id]) return;
      (f.palettes || []).forEach(function (p, n) { var m = metaF(f.id + "-c" + n); if (m) LIST.push(m); });
    });
    return LIST;
  }

  var api = {
    GROUPS: GROUPS,
    SUBS: SUBS.map(function (s) { return { key: s.key, group: s.group, label: s.label }; }).concat(EXTRA_SUBS),
    list: list,
    get: function (id) { return getF(id) || get(id); },
    meta: function (id) { return metaF(id) || meta(id); },
    family: famById,
    RETIRED: RETIRED,
    HIDDEN_BUILTIN: HIDDEN_BUILTIN,
    isCatalog: function (id) { return !!(parseF(id) || parse(id)); }
  };
  g.DeckCatalog = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
