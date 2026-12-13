/* 기본 테마와 사용자 양식. 테마 = 색 변수 + 글꼴 + 장식 CSS.
   사용자 양식은 기본 테마 하나를 바탕(base)으로 색·글꼴·배경 그림만 덮어쓴다. */
(function (g) {
  "use strict";

  /* 앱에 내장한 무료 글꼴(SIL OFL 1.1, public/fonts). 인터넷이 없어도 같은 모양으로 나온다 */
  /* Teachwright: 글꼴은 render 명령이 HTML 안에 @font-face로 넣는다(서버 경로를 쓰지 않는다) */
  var FONT_CSS = [];

  var FONTS = {
    pretendard: '"Pretendard Variable","Pretendard","Noto Sans KR","Malgun Gothic",sans-serif',
    noto: '"Noto Sans KR","Malgun Gothic",sans-serif',
    blackhan: '"Black Han Sans","Noto Sans KR","Malgun Gothic",sans-serif',
    dohyeon: '"Do Hyeon","Noto Sans KR","Malgun Gothic",sans-serif',
    gowun: '"Gowun Dodum","Noto Sans KR","Malgun Gothic",sans-serif',
    jua: '"Jua","Noto Sans KR","Malgun Gothic",sans-serif',
    myeongjo: '"Nanum Myeongjo","Batang",serif',
    plex: '"IBM Plex Sans KR","Noto Sans KR","Malgun Gothic",sans-serif',
    malgun: '"Malgun Gothic","Apple SD Gothic Neo",sans-serif',
    suit: '"SUIT Variable","Pretendard Variable","Malgun Gothic",sans-serif',
    wanted: '"Wanted Sans Variable","Pretendard Variable","Malgun Gothic",sans-serif',
    gowunbatang: '"Gowun Batang","Nanum Myeongjo","Batang",serif',
    hahmlet: '"Hahmlet","Nanum Myeongjo","Batang",serif',
    gaegu: '"Gaegu","Malgun Gothic",sans-serif',
    nanumpenscript: '"Nanum Pen Script","Malgun Gothic",sans-serif',
    plexmono: '"IBM Plex Mono",Consolas,monospace',
    bagelfatone: '"Bagel Fat One","Noto Sans KR","Malgun Gothic",sans-serif',
    gasoekone: '"Gasoek One","Noto Sans KR","Malgun Gothic",sans-serif',
    gugi: '"Gugi","Noto Sans KR","Malgun Gothic",sans-serif',
    sunflower: '"Sunflower","Noto Sans KR","Malgun Gothic",sans-serif',
    dongle: '"Dongle","Malgun Gothic",sans-serif',
    poorstory: '"Poor Story","Malgun Gothic",sans-serif',
    singleday: '"Single Day","Malgun Gothic",sans-serif',
    cutefont: '"Cute Font","Malgun Gothic",sans-serif',
    nanumbrushscript: '"Nanum Brush Script","Malgun Gothic",sans-serif',
    yeonsung: '"Yeon Sung","Malgun Gothic",sans-serif',
    eastseadokdo: '"East Sea Dokdo","Malgun Gothic",sans-serif',
    dokdo: '"Dokdo","Malgun Gothic",sans-serif',
    songmyung: '"Song Myung","Nanum Myeongjo","Batang",serif',
    diphylleia: '"Diphylleia","Nanum Myeongjo","Batang",serif',
    grandifloraone: '"Grandiflora One","Malgun Gothic",sans-serif',
    nanumgothic: '"Nanum Gothic","Noto Sans KR","Malgun Gothic",sans-serif',
    gothica1: '"Gothic A1","Noto Sans KR","Malgun Gothic",sans-serif',
    orbit: '"Orbit","Noto Sans KR","Malgun Gothic",sans-serif',
    nanumgothiccoding: '"Nanum Gothic Coding",Consolas,"Malgun Gothic",monospace',
    kopubbatang: '"KoPubBatang","Nanum Myeongjo","Malgun Gothic",serif',
    jejugothic: '"Jeju Gothic","Noto Sans KR","Malgun Gothic",sans-serif',
    jejuhallasan: '"Jeju Hallasan","Noto Sans KR","Malgun Gothic",sans-serif',
    hanna: '"BM HANNA","Noto Sans KR","Malgun Gothic",sans-serif',
    kiranghaerang: '"Kirang Haerang","Noto Sans KR","Malgun Gothic",cursive',
    batang: '"Batang","Nanum Myeongjo","Malgun Gothic",serif',
    dotum: '"Dotum","Noto Sans KR","Malgun Gothic",sans-serif',
    gungsuh: '"Gungsuh","Nanum Myeongjo","Malgun Gothic",serif'
  };
  var FONT_NAMES = {
    pretendard: "프리텐다드 (깔끔한 고딕)", noto: "본고딕", blackhan: "검은고딕 (굵은 제목)", dohyeon: "도현 (판서체)",
    gowun: "고운돋움 (부드러운)", jua: "주아 (둥근 글씨)", myeongjo: "나눔명조 (교과서)", plex: "IBM 플렉스 (도면)", malgun: "맑은 고딕 (PC 글꼴)",
    suit: "수트 (단정한 고딕)", wanted: "원티드 산스 (현대적)", gowunbatang: "고운바탕 (부드러운 명조)", hahmlet: "함렛 (개성 있는 명조)",
    gaegu: "개구 (손글씨, 판서)", nanumpenscript: "나눔손글씨 펜 (손글씨)", plexmono: "IBM 플렉스 모노 (숫자·코드)",
    bagelfatone: "베이글 팻 원 (통통한 굵은 제목)",
    gasoekone: "가색 원 (묵직한 제목)",
    gugi: "구기 (각진 개성 제목)",
    sunflower: "해바라기 (또렷한 둥근 고딕)",
    dongle: "동글 (작고 동글동글)",
    poorstory: "푸어 스토리 (어린이 손글씨)",
    singleday: "싱글데이 (귀여운 손글씨)",
    cutefont: "큐트 폰트 (귀여운 둥근체)",
    nanumbrushscript: "나눔손글씨 붓 (붓글씨)",
    yeonsung: "연성 (펜 손글씨)",
    eastseadokdo: "동해 독도 (거친 붓글씨)",
    dokdo: "독도 (마커 붓글씨)",
    songmyung: "송명 (단정한 명조)",
    diphylleia: "디필레이아 (우아한 세리프)",
    grandifloraone: "그랜디플로라 (차분한 필기체)",
    nanumgothic: "나눔고딕 (익숙한 본문)",
    gothica1: "고딕 A1 (단정한 본문)",
    orbit: "오르빗 (둥글고 현대적)",
    nanumgothiccoding: "나눔고딕코딩 (코드·고정폭)",
    kopubbatang: "KoPub 바탕 (출판용 명조)",
    jejugothic: "제주고딕 (단정한 본문)",
    jejuhallasan: "제주한라산 (개성 있는 제목)",
    hanna: "배민 한나 (굵고 친근한 제목)",
    kiranghaerang: "기랑해랑 (붓펜 손글씨)",
    batang: "바탕 (익숙한 명조)",
    dotum: "돋움 (익숙한 고딕)",
    gungsuh: "궁서 (익숙한 궁서체)"
  };

  var SINGLE_WEIGHT = ["jua", "dohyeon", "blackhan", "gowun", "gaegu", "nanumpenscript",
    "bagelfatone", "gasoekone", "gugi", "dongle", "poorstory", "singleday", "cutefont", "nanumbrushscript", "yeonsung", "eastseadokdo", "dokdo", "songmyung", "diphylleia", "grandifloraone", "orbit", "nanumgothiccoding",
    "jejugothic", "jejuhallasan", "hanna", "kiranghaerang", "batang", "dotum", "gungsuh"];
  var NOISE = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")";

  /* 새 테마용 도우미: SVG를 data URI로, 규칙 목록을 ".th-id" 접두로 묶는다 */
  function svgUrl(s) { return 'url("data:image/svg+xml,' + encodeURIComponent(s) + '")'; }
  function rules(id, list) { return list.join("").split("@").join(".th-" + id); }
  function scallop(w, r, y, off) {
    var d = "M-200 0H1800V" + y + "H" + (1800 - off), n = Math.ceil(2000 / w) + 2;
    for (var i = 0; i < n; i++) d += "a" + r + " " + r + " 0 0 1 -" + w + " 0";
    return d + "Z";
  }
  var PAPER_SHADOW = "<filter id='s' x='-8%' y='-30%' width='116%' height='180%'><feDropShadow dx='0' dy='3' stdDeviation='4' flood-color='#7a4a1e' flood-opacity='.30'/></filter>";
  var PC_STRIP = svgUrl("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 64'><defs>" + PAPER_SHADOW + "</defs>" +
    "<path filter='url(#s)' fill='#a6d78f' d='" + scallop(110, 95, 40, 0) + "'/><path filter='url(#s)' fill='#9fd3ee' d='" + scallop(84, 66, 31, 40) + "'/><path filter='url(#s)' fill='#f8b99c' d='" + scallop(126, 110, 21, 20) + "'/></svg>");
  var PC_TABS = svgUrl("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 46 440'><defs><filter id='t' x='-60%' y='-20%' width='200%' height='140%'><feDropShadow dx='-3' dy='3' stdDeviation='3' flood-color='#7a4a1e' flood-opacity='.3'/></filter></defs>" +
    "<rect filter='url(#t)' x='12' y='20' width='60' height='110' rx='30' fill='#f8b99c'/><rect filter='url(#t)' x='22' y='170' width='60' height='110' rx='30' fill='#9fd3ee'/><rect filter='url(#t)' x='8' y='320' width='60' height='110' rx='30' fill='#a6d78f'/></svg>");
  var PC_WAVE = svgUrl("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 180 14'><path d='M3 8 Q 24 0 46 7 T 90 7 T 134 7 T 177 6' fill='none' stroke='#f08a63' stroke-width='5' stroke-linecap='round'/></svg>");
  var PC_PAPER = "0 2px 0 rgba(120,80,40,.10),0 16px 24px -12px rgba(120,80,40,.38)";

  var GX_STARS = "radial-gradient(1.6px 1.6px at 30px 40px,rgba(255,255,255,.95) 98%,transparent)," +
    "radial-gradient(1.2px 1.2px at 130px 120px,rgba(255,255,255,.7) 98%,transparent)," +
    "radial-gradient(2.2px 2.2px at 210px 70px,rgba(180,230,255,.9) 98%,transparent)," +
    "radial-gradient(1.4px 1.4px at 60px 250px,rgba(255,200,235,.8) 98%,transparent)," +
    "radial-gradient(1.2px 1.2px at 330px 160px,rgba(255,255,255,.6) 98%,transparent)";


  /* 공통 겉모양 도우미(DeckKit, families/kit.js): 화면에서는 이 파일보다 먼저 실린다. 서버·검사 도구(require)에서는 여기서 싣는다 */
  if (!g.DeckKit && typeof require === "function" && typeof module !== "undefined") require("./families/kit.js");

  /* 교실 라이트의 무늬(무늬 칸 640 × 900 에 한 색으로 그린다. 색은 쓰는 쪽에서 템플릿 변수로 칠한다) */
  var CL_RINGS = "<g fill='none' stroke='#000' stroke-width='56'><circle cx='640' cy='900' r='250' opacity='.2'/><circle cx='640' cy='900' r='420' opacity='.13'/><circle cx='640' cy='900' r='590' opacity='.08'/></g>";
  var CL_DOT = "<circle cx='130' cy='170' r='40'/>";

  /* ---------- 새 디자인 방향(참고/시안-템플릿/갈래-지시서.md): 내장 템플릿이 함께 쓰는 조각 ----------
     템플릿은 색 · 글꼴 · 모서리 · 상자 겉 한 가지 · 무늬 한 가지만 정하고, 상자 · 띠 · 표지의 겉은 DeckKit 이 만든다 */
  var K = g.DeckKit;
  /* 상자 열두 가지 전부를 고른 선택자(상자를 더 꾸밀 때는 늘 이 목록 전부에) */
  function kbox(post) { return K.BOX.map(function (s) { return "@ " + s + (post || ""); }).join(","); }
  /* 각진 템플릿: 상자와 상자 밖의 작은 것(띠 · 보기 · 번호 꼬리표 · 띠 딱지 · 태그 · 표지 꼬리표)을 같은 모서리 값으로(radius: 0 은 엔진이 기본값으로 읽으므로 여기서 직접 준다) */
  function kcorner(r) {
    return kbox() + "{border-radius:" + r + "}@ .key:not(.key-line){border-radius:" + r + "}@ .opt,@ .ord{border-radius:" + r + "}@ .cards .card::before{border-radius:" + r + "}@ .key-chip{border-radius:" + r + "}@ .tags li{border-radius:" + r + "}@ .t-cover .kicker,@ .t-section .sec-label{border-radius:" + r + "}";
  }
  function kline(d, w) { return "<path d='" + d + "' fill='none' stroke='#000' stroke-width='" + w + "' stroke-linecap='round' stroke-linejoin='round'/>"; }
  /* 표지 · 장 표지 · 마무리: 무늬 한 가지를 오른쪽 무늬 칸(640 × 900)에. a = 주 그림(강조색), b = 곁들인 조각(보조색)
     o.a: 표지 · 마무리에서 주 그림의 진하기, o.sec: 장 표지(색 면 위)에서 주 그림의 진하기, o.b: 곁들인 조각의 색 */
  function kscenes(a, b, o) {
    o = o || {};
    function m(color, art, op) { return art ? "background:" + color + ";" + (op ? "opacity:" + op + ";" : "") + K.mask(art) : null; }
    var bc = o.b || "var(--accent2)";
    return [].concat(
      K.cover(), K.panel("cover", m("var(--accent)", a, o.a), m(bc, b)),
      K.section(), K.panel("section", m("var(--cover-ink,var(--accent-ink))", a, o.sec || ".26"), m("var(--cover-pop,var(--pop))", b)),
      K.finale(), K.panel("finale", m("var(--accent)", a, o.a), m(bc, b)));
  }
  /* 색 체계를 씌운 뒤 몇 값만 바꾼 새 객체(넘겨받은 객체는 바꾸지 않는다) */
  function over(vars, patch) { return Object.assign({}, vars, patch); }
  /* 형광펜 색이 반투명이라 면 위 강조 글자색(pop)을 따로 정하는 템플릿 */
  function withPop(vars, pop) { return over(vars, { pop: pop }); }
  /* 자료 읽기의 자료 카드: 도우미가 카드 바탕을 템플릿 색으로 바꾸므로 글자색도 템플릿 색으로(엔진 기본은 밝은 종이 위 검은 글자 고정) */
  var DOC_INK = "@ .doc-card{color:var(--ink)}@ .doc-from{color:var(--muted)}";

  /* 무늬(무늬 칸 640 × 900 에 한 색으로 그린다. 색은 쓰는 쪽에서 템플릿 변수로 칠한다) */
  var AR_PATH = "M90 290h170l34 44h256v356H90z";
  var AR_FILE = "<path d='" + AR_PATH + "' opacity='.2'/>" + kline(AR_PATH, 10) + kline("M150 440h340M150 510h340M150 580h220", 8);
  var AR_LABEL = "<path d='M420 236h110v64H420z'/>";
  var BD_WAVE = "<path d='M2 6 Q 22 0 45 5 T 90 5 T 135 5 T 178 4' fill='none' stroke='#000' stroke-width='4' stroke-linecap='round'/>";
  var BD_BULB = kline("M270 500c-50-40-72-84-72-136a122 122 0 0 1 244 0c0 52-22 96-72 136zM276 540h88M286 578h68M300 616h40", 10) +
    kline("M320 150v-50M160 210l-36-36M480 210l36-36M110 364H60M580 364h-50", 8) + kline("M90 760q40-28 80 0t80 0t80 0t80 0t80 0", 8);
  var BD_STAR = "<path d='M500 590l20 50 54 4-42 34 14 52-46-30-46 30 14-52-42-34 54-4z'/>";
  var TB_PAGE = "<rect x='120' y='170' width='350' height='560' opacity='.18'/><rect x='120' y='170' width='350' height='560' fill='none' stroke='#000' stroke-width='8'/>" +
    kline("M170 260h170M170 340h250M170 400h250M170 460h250M170 520h250M170 580h250M170 640h150", 7);
  var TB_TABS = "<path d='M474 220h66a10 10 0 0 1 10 10v56a10 10 0 0 1-10 10h-66zM474 330h46a10 10 0 0 1 10 10v56a10 10 0 0 1-10 10h-46zM474 440h66a10 10 0 0 1 10 10v56a10 10 0 0 1-10 10h-66z'/>";
  var EL_SHAPES = "<circle cx='220' cy='290' r='130'/><rect x='300' y='470' width='240' height='240' rx='44' opacity='.5'/><path d='M100 770l120-200 120 200z' opacity='.75'/>";
  var EL_STAR = "<path d='M480 150l26 64 68 4-53 43 18 66-59-37-59 37 18-66-53-43 68-4z'/>";
  var LB_FLASK = kline("M262 180h116M290 180v170L150 640a40 40 0 0 0 36 60h268a40 40 0 0 0 36-60L350 350V180", 12) +
    "<path d='M208 520h224l58 120a40 40 0 0 1-36 60H186a40 40 0 0 1-36-60z' opacity='.3'/>";
  var LB_DROPS = "<circle cx='290' cy='600' r='20'/><circle cx='362' cy='640' r='13'/><circle cx='330' cy='470' r='11'/><circle cx='480' cy='300' r='26'/><circle cx='530' cy='214' r='15'/>";
  var ED_RULES = "<path d='M440 120h26v640h-26zM160 372h250v5H160z'/><path d='M160 410h2v350h-2zM300 410h2v350h-2z' opacity='.5'/>";
  var ED_BLOCK = "<path d='M160 120h230v230H160z'/>";
  var GX_PLANET = "<circle cx='300' cy='420' r='150'/><ellipse cx='300' cy='420' rx='270' ry='70' fill='none' stroke='#000' stroke-width='12' transform='rotate(-18 300 420)' opacity='.55'/>";
  var GX_MOON = "<circle cx='510' cy='180' r='26'/><circle cx='130' cy='700' r='12'/><path d='M500 660l10 30 30 10-30 10-10 30-10-30-30-10 30-10z'/>";
  var BT_BLOCKS = "<rect x='70' y='150' width='300' height='260' rx='44'/><rect x='390' y='150' width='180' height='180' rx='44' opacity='.35'/><rect x='70' y='430' width='150' height='270' rx='44' opacity='.6'/>" +
    "<rect x='240' y='430' width='130' height='125' rx='40' opacity='.3'/><rect x='390' y='350' width='180' height='350' rx='44' opacity='.18'/>";
  var BT_ONE = "<rect x='240' y='575' width='130' height='125' rx='40'/>";
  var PC_HILLS = "<path d='M0 640C120 580 240 590 360 630S540 680 640 600V900H0Z' opacity='.35'/><path d='M0 720C140 680 300 720 440 700S600 660 640 700V900H0Z' opacity='.6'/><path d='M0 800C160 770 320 810 460 790S600 770 640 790V900H0Z'/>" +
    "<g opacity='.45'><rect x='100' y='250' width='200' height='46' rx='23'/><circle cx='156' cy='250' r='36'/><circle cx='212' cy='232' r='50'/><circle cx='264' cy='252' r='34'/></g>";
  var PC_SUN = "<circle cx='450' cy='300' r='96'/>";
  var PJ_ARCS = "<g fill='none' stroke='#000' stroke-width='10'><circle cx='640' cy='900' r='250'/><circle cx='640' cy='900' r='420'/><circle cx='640' cy='900' r='590'/></g><circle cx='130' cy='170' r='26'/>";

  /* 칠판 투사 두 종(초록 · 흰 칠판)이 함께 쓰는 규칙: 굵은 글자 · 굵은 선 */
  var PJ_BASE = [
    "@ .slide{font-weight:600}@ .slide b{font-weight:800}@ .opt-col .cost{border-top:3px solid var(--ink)}@ .act-meta div{border-bottom:3px solid var(--ink)}@ .act-meta div:last-of-type{border:0}@ .q-ans{border:3px dashed var(--ink)}",
    "@ .eyebrow{font-weight:800}",
    "@ .foot::before{height:3px;background:var(--ink)}@ .foot .prog{height:6px;bottom:-11px;background:var(--accent);border-radius:0}@ .foot{font-weight:700}",
    "@ ul.pts li::before{width:16px;height:16px;border-radius:0;background:var(--accent)}",
    "@ .opt.sel{border-color:var(--accent);box-shadow:inset 0 0 0 3px var(--accent)}@ .ord::before{border-color:var(--ink)}",
    "@ .tbl th,@ .tbl td{border-bottom:3px solid var(--ink)}@ .tline .row{border-top:3px solid var(--ink)}@ ol.sum li{border-bottom:3px solid var(--ink)}",
    "@ .bar-row.hl .bt i{background:var(--accent2)}@ .bar-row .tgt{border-left-color:var(--accent2)}@ .line-chart .axis{stroke:var(--ink);stroke-width:4}@ .line-chart .ln{stroke:var(--accent);stroke-width:10}@ .stack-bar{gap:4px;border-radius:0}@ .stack-bar .sb-seg{border-radius:6px;font-weight:800}",
    "@ figure.ph img{border:4px solid var(--ink);box-shadow:none}@ .embed-box{box-shadow:none;border:4px solid var(--ink)}@ .stamp{border-width:5px}",
    DOC_INK
  ];
  /* 칠판 투사의 표지형 세 장면: 색 면을 칠하지 않고 왼쪽 60% 자리에 강조색 굵은 테두리 상자(표지 · 마무리)와 왼쪽 굵은 막대(장 표지)만 둔다.
     글 폭(60% 면 안) · 표지 사진 칸(오른쪽 40%)은 도우미가 만든 규칙에서 그 줄만 가져와 다른 템플릿과 같은 값으로 맞춘다. 오른쪽 40%에는 가는 선 무늬만 */
  function pjScenes() {
    function only(list, re) { return list.filter(function (r) { return re.test(r); }); }
    var frame = "content:'';position:absolute;left:40px;top:40px;bottom:40px;width:calc(" + K.SPLIT.cover + "% - 40px);box-sizing:border-box;border:8px solid var(--accent)";
    var art = "background:var(--accent);" + K.mask(PJ_ARCS);
    return [
      "@ .opt-col.rec{border:6px solid var(--accent);box-shadow:none}",
      "@ .t-cover .title::after,@ .t-finale .title::after{display:none}",
      "@ .t-cover .deco::before,@ .t-section .deco::before,@ .t-finale .deco::before{display:none}",
      "@ .t-cover .deco::after,@ .t-finale .deco::after{" + frame + "}",
      "@ .t-section .deco::after{content:'';position:absolute;left:40px;top:120px;bottom:120px;width:14px;background:var(--accent)}"
    ].concat(
      K.frameText(), only(K.cover(), /cover-img{width/), only(K.finale(), /.fit{align-items/),
      ["@ .t-cover .cover-in,@ .t-finale .fin-in{color:var(--ink)}@ .t-section .sec-text,@ .t-finale .msg{color:var(--ink)}@ .t-finale .sign{color:var(--accent2)}@ .tags li{border-width:3px;color:var(--ink)}"],
      K.panel("cover", null, art), K.panel("section", null, art), K.panel("finale", null, art));
  }

  var BUILTIN = [
    {
      /* 새 디자인 방향의 기준 예시(참고/시안-템플릿/갈래-지시서.md): 색 · 글꼴 · 고유 꾸밈 · 겉 고르기 · 무늬 한 가지만 적고 나머지 겉은 DeckKit 이 만든다 */
      id: "classroom", name: "교실 라이트", desc: "옅은 남빛 바탕 위 흰 카드, 남색 제목, 노란 형광펜. 밝은 교실 TV와 발표장에서 가장 잘 읽힙니다.",
      fonts: { display: "pretendard", body: "pretendard" },
      /* 바탕은 강조색을 4% 섞은 옅은 색, 카드는 흰색: 카드가 바탕에서 한 단 올라와 보인다. pop 은 강조색 면 위에서 쓰는 밝은 강조 글자색 */
      vars: { bg: "#dfe4ee", sheet: "#f3f5fa", ink: "#131c2e", muted: "#4d5a6f", line: "#d3dae7", card: "#ffffff",
        accent: "#1c3f94", "accent-ink": "#ffffff", "accent-soft": "rgba(28,63,148,.09)", accent2: "#c7391f", mark: "#ffd95a", pop: "#ffd95a" },
      css: g.DeckKit.css("classroom", [
        /* 고유 꾸밈: 위 가장자리의 삼색 띠(틀 한 가지) + 제목 밑 막대 */
        "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:12px;background:linear-gradient(90deg,var(--accent) 0 72%,var(--mark) 0 86%,var(--accent2) 0)}",
        "@ .title::after{content:'';display:block;width:72px;height:8px;border-radius:4px;background:var(--accent);margin-top:18px}"
      ].concat(
        g.DeckKit.skin({ surface: "raised", band: "solid" }),
        /* 무늬 한 가지: 겹친 원호 + 점 하나. 표지 · 마무리는 강조색 원호, 장 표지는 색 면 위라 밝은 원호 */
        g.DeckKit.cover(), g.DeckKit.panel("cover", "background:var(--accent);" + g.DeckKit.mask(CL_RINGS), "background:var(--accent2);" + g.DeckKit.mask(CL_DOT)),
        g.DeckKit.section(), g.DeckKit.panel("section", "background:var(--accent-ink);" + g.DeckKit.mask(CL_RINGS), "background:var(--pop);" + g.DeckKit.mask(CL_DOT)),
        g.DeckKit.finale(), g.DeckKit.panel("finale", "background:var(--accent);" + g.DeckKit.mask(CL_RINGS), "background:var(--mark);" + g.DeckKit.mask(CL_DOT))
      ))
    },
    {
      /* 겉: 올린 면(위 강조색 선) · 모서리 4 · 무늬: 서류철 · 바탕: 옅은 종이 결. 장마다 강조색이 바뀐다 */
      id: "archive", name: "기록 보관소", desc: "어두운 바탕, 장마다 다른 강조색. 바탕화면 웹수업 자료의 분위기를 다듬은 테마입니다.",
      fonts: { display: "blackhan", body: "noto" }, titleWeight: 400, radius: 4,
      vars: K.tone({ bg: "#0b0d11", sheet: "#151920", ink: "#eef0f3", muted: "#9aa3b2", line: "#343c49", card: "#1d232c",
        accent: "#b3a9ff", "accent-ink": "#14121f", "accent-soft": "rgba(179,169,255,.13)", accent2: "#ff5b4f", mark: "rgba(179,169,255,.45)" }),
      chapterColors: ["#f2c14e", "#4fd1c5", "#74b9ff", "#9fd86b", "#ffb86b", "#e9a0dc", "#b3a9ff"],
      css: K.css("archive", [
        "@ .deco::before{content:'';position:absolute;inset:0;background:radial-gradient(ellipse at 20% 0%,rgba(255,255,255,.05),transparent 60%)}",
        "@ .deco::after{content:'';position:absolute;inset:0;opacity:.06;background-image:" + NOISE + "}",
        "@ .title::after{content:'';display:block;width:96px;height:8px;margin-top:16px;background:var(--accent)}",
        "@ figure.ph img{filter:grayscale(.85) contrast(1.05);border-radius:2px}@ .lead{font-family:var(--f-doc);font-weight:800}",
        DOC_INK
      ].concat(
        K.skin({ surface: "raised", band: "solid" }),
        [kbox() + "{border-top:4px solid var(--accent)}", kcorner("2px")],
        kscenes(AR_FILE, AR_LABEL)
      ))
    },
    {
      /* 겉: 선 면(분필로 그은 점선) · 모서리 12 · 무늬: 분필로 그린 전구 · 틀: 나무 칠판 테 */
      id: "board", name: "칠판", desc: "초록 칠판과 분필 글씨 느낌. 판서하듯 한 줄씩 펼칠 때 어울립니다.",
      fonts: { display: "dohyeon", body: "gowun" }, titleWeight: 400, radius: 12,
      vars: K.tone({ bg: "#13231e", sheet: "#1f3a31", ink: "#f0f2ea", muted: "#b9c7bd", line: "rgba(240,242,234,.22)", card: "rgba(255,255,255,.06)",
        accent: "#f5d15a", "accent-ink": "#1f3a31", "accent-soft": "rgba(245,209,90,.12)", accent2: "#f59a8f", mark: "rgba(245,209,90,.5)" }),
      chapterColors: ["#f5d15a", "#9fd3f0", "#f59a8f", "#b8e08a", "#f5d15a", "#9fd3f0", "#f59a8f"],
      css: K.css("board", [
        "@ .slide{box-shadow:inset 0 0 0 16px #5a3d27,inset 0 0 0 19px #3d2818}",
        "@ .deco::before{content:'';position:absolute;inset:0;opacity:.09;background-image:" + NOISE + "}",
        "@ .deco::after{content:'';position:absolute;inset:0;background:radial-gradient(ellipse at 30% 20%,rgba(255,255,255,.07),transparent 60%),radial-gradient(ellipse at 80% 90%,rgba(255,255,255,.05),transparent 50%)}",
        /* 제목 밑: 분필로 그은 물결 줄(장마다 바뀌는 강조색을 따라간다) */
        "@ .title::after{content:'';display:block;width:180px;height:10px;margin-top:14px;background:var(--accent);" + K.mask(BD_WAVE, "0 0 180 10") + "}",
        "@ ul.pts li::before{border-radius:50%;background:transparent;border:3px solid var(--accent)}",
        DOC_INK
      ].concat(
        K.skin({ surface: "outline", band: "solid" }),
        [kbox() + "{border:2px dashed color-mix(in srgb,var(--ink) 60%,transparent)}",
          "@ .opt,@ .ord{border:2px dashed color-mix(in srgb,var(--ink) 45%,transparent);box-shadow:none}"],
        kscenes(BD_BULB, BD_STAR, { sec: ".5" })
      ))
    },
    {
      /* 겉: 선 면(왼쪽 강조색 날개) · 모서리 4 · 무늬: 찾아보기 날개가 달린 지면 · 틀: 왼쪽 색 띠(폭 64, 장 이름) */
      id: "textbook", name: "교과서 지면", desc: "왼쪽 색 띠에 장 이름, 명조 제목. 교과서 쪽을 옮긴 듯 정돈된 느낌입니다.",
      fonts: { display: "kopubbatang", body: "noto" }, titleWeight: 700, radius: 4,
      vars: K.tone({ bg: "#e9e9e4", sheet: "#ffffff", ink: "#1f2328", muted: "#636b75", line: "#e1e3e6", card: "#f4f6f6",
        accent: "#0f7a6c", "accent-ink": "#ffffff", "accent-soft": "rgba(15,122,108,.08)", accent2: "#d9572b", mark: "#ffe9a6" }),
      chapterColors: ["#0f7a6c", "#2f6bbf", "#c7542d", "#7b55b3", "#3b8a3e", "#b0455f", "#8a6d1c"],
      /* 왼쪽 색 띠는 장식 층(폭 64)에만 있고 본문 칸 여백은 규칙대로 100 */
      css: K.css("textbook", [
        "@ .deco::before{content:'';position:absolute;left:0;top:0;bottom:0;width:64px;background:var(--accent)}",
        "@ .ch-tab{left:0;right:auto;top:0;bottom:0;width:64px;display:flex;align-items:center;justify-content:center}",
        "@ .ch-tab span{writing-mode:vertical-rl;color:var(--accent-ink);letter-spacing:.2em;font-weight:700}",
        "@ .eyebrow{background:linear-gradient(var(--accent),var(--accent)) 0 100%/100% 2px no-repeat}",
        "@ .title::after{content:'';display:block;width:120px;height:7px;margin-top:16px;border-top:3px solid var(--accent);border-bottom:1px solid var(--accent)}",
        DOC_INK
      ].concat(
        K.skin({ surface: "outline", band: "solid" }),
        [kbox() + "{border:2px solid var(--line);border-left:8px solid var(--accent)}",
          "@ .slide .side,@ .slide.v-flow-h .flow li,@ .slide .ask-c{border-top:2px solid var(--line)}@ .slide .side.right{border-left-color:var(--accent2)}",
          kcorner("3px")],
        kscenes(TB_PAGE, TB_TABS)
      ))
    },
    {
      /* 겉: 눌린 그림자(색 그림자) · 모서리 28 · 무늬: 동그라미 · 세모 · 네모 · 바탕: 귀퉁이의 색 동그라미 */
      id: "elementary", name: "초등 파스텔", desc: "둥근 카드와 큰 글씨, 부드러운 색. 초등 수업과 가벼운 발표에 맞습니다.",
      fonts: { display: "sunflower", body: "gowun" }, titleWeight: 400, radius: 28,
      vars: K.tone({ bg: "#dceefa", sheet: "#f4f9ff", ink: "#223149", muted: "#5b6b82", line: "#d6e3f1", card: "#ffffff",
        accent: "#c8401a", "accent-text": "#b93d18", "accent-ink": "#ffffff", "accent-soft": "rgba(200,64,26,.10)", accent2: "#1a7d66", mark: "#ffe36e" }),
      css: K.css("elementary", [
        /* 귀퉁이 동그라미는 본문 칸(x 100~1500, y 72~804) 밖에만 보이는 크기로 */
        "@ .deco::before{content:'';position:absolute;right:-120px;top:-120px;width:240px;height:240px;border-radius:50%;background:var(--mark);opacity:.85}",
        "@ .deco::after{content:'';position:absolute;left:-130px;bottom:-130px;width:260px;height:260px;border-radius:50%;background:color-mix(in srgb,var(--accent2) 30%,var(--sheet))}",
        "@ .title::after{content:'';display:block;width:120px;height:10px;margin-top:14px;border-radius:5px;background:linear-gradient(90deg,var(--accent) 0 62%,var(--accent2) 0)}",
        "@ ul.pts li::before{border-radius:50%;width:18px;height:18px}",
        DOC_INK
      ].concat(
        K.skin({ surface: "pop", band: "solid" }),
        [kbox() + "{box-shadow:6px 6px 0 var(--accent)}",
          kbox(":nth-child(3n+2)") + "{box-shadow:6px 6px 0 var(--accent2)}",
          "@ .slide .side.right{box-shadow:6px 6px 0 var(--accent2)}"],
        kscenes(EL_SHAPES, EL_STAR)
      ))
    },
    {
      /* 겉: 올린 면(파란 가는 테두리) · 모서리 4 · 무늬: 삼각 플라스크와 방울 · 바탕: 옅은 모눈 · 틀: 귀퉁이 꺾쇠 */
      id: "lab", name: "실험 노트", desc: "흰 모눈 공책 위 파란 선과 주황 강조. 과학·수학·정보처럼 구조와 수치를 보일 때 좋습니다.",
      fonts: { display: "plex", body: "plex" }, titleWeight: 700, radius: 4,
      vars: withPop(K.tone({ bg: "#e4ebf2", sheet: "#f7fafc", ink: "#0d2238", muted: "#4a5e78", line: "#cfdbe8", card: "#ffffff",
        accent: "#0b6bcb", "accent-ink": "#ffffff", "accent-soft": "rgba(11,107,203,.08)", accent2: "#d9480f", mark: "rgba(255,196,0,.45)" }), "#ffd24a"),
      css: K.css("lab", [
        "@ .deco::before{content:'';position:absolute;inset:0;background-image:linear-gradient(color-mix(in srgb,var(--accent) 10%,transparent) 1px,transparent 1px),linear-gradient(90deg,color-mix(in srgb,var(--accent) 10%,transparent) 1px,transparent 1px),linear-gradient(color-mix(in srgb,var(--accent) 5%,transparent) 1px,transparent 1px),linear-gradient(90deg,color-mix(in srgb,var(--accent) 5%,transparent) 1px,transparent 1px);background-size:160px 160px,160px 160px,32px 32px,32px 32px}",
        "@ .deco::after{content:'';position:absolute;inset:30px;background:linear-gradient(var(--accent),var(--accent)) 0 0/44px 3px no-repeat,linear-gradient(var(--accent),var(--accent)) 0 0/3px 44px no-repeat,linear-gradient(var(--accent),var(--accent)) 100% 100%/44px 3px no-repeat,linear-gradient(var(--accent),var(--accent)) 100% 100%/3px 44px no-repeat}",
        /* 제목 밑: 자 눈금 */
        "@ .title::after{content:'';display:block;width:131px;height:10px;margin-top:16px;background:repeating-linear-gradient(90deg,var(--accent) 0 3px,transparent 3px 16px) 0 0/100% 7px no-repeat,linear-gradient(var(--accent),var(--accent)) 0 100%/100% 3px no-repeat}",
        "@ .num b,@ .tline .row > b,@ .foot-n{font-family:'IBM Plex Mono',var(--f-display)}",
        DOC_INK
      ].concat(
        K.skin({ surface: "raised", band: "solid" }),
        [kbox() + "{border:1px solid color-mix(in srgb,var(--accent) 40%,var(--line))}", kcorner("3px")],
        kscenes(LB_FLASK, LB_DROPS)
      ))
    },
    {
      /* 겉: 괘선 면(위 굵은 먹선) · 모서리 0 · 무늬: 주홍 네모와 굵은 괘선 · 틀: 위쪽 겹괘선과 주홍 딱지 */
      id: "editorial", name: "매거진", desc: "잡지 특집 지면. 명조 제목, 굵은 괘선, 주홍 한 가지 강조. 토론·인물·시사 수업에 어울립니다.",
      fonts: { display: "hahmlet", body: "pretendard" }, titleWeight: 700, radius: 2,
      vars: withPop(K.tone({ bg: "#e6e3dd", sheet: "#ffffff", ink: "#15110f", muted: "#5c5650", line: "#d8d3cb", card: "#f6f3ee",
        accent: "#15110f", "accent-text": "#15110f", "accent-ink": "#ffffff", "accent-soft": "rgba(201,50,26,.07)", accent2: "#c9321a", mark: "rgba(201,50,26,.2)" }), "#ff6b4a"),
      css: K.css("editorial", [
        "@ .deco::before{content:'';position:absolute;left:100px;right:100px;top:50px;height:6px;border-top:3px solid var(--ink);border-bottom:1px solid var(--ink)}",
        "@ .deco::after{content:'';position:absolute;left:100px;top:12px;width:46px;height:22px;background:var(--accent2)}",
        "@ .ch-tab{top:14px;letter-spacing:.14em}",
        "@ .eyebrow{color:var(--accent2);letter-spacing:.14em;font-weight:800}@ .eyebrow .src{letter-spacing:0;font-weight:500}",
        "@ .eyebrow::before{content:'';width:26px;height:10px;background:var(--accent2)}",
        "@ .slide .title{letter-spacing:-.03em}",
        "@ ul.pts li::before{width:12px;height:12px;border-radius:0;background:var(--accent2);top:.6em}",
        "@ em.k{font-family:var(--f-display)}",
        "@ ol.sum li i,@ ul.think li i,@ ol.act-steps li i,@ .flow li i,@ .tline .row > b,@ .num b{font-family:var(--f-display)}@ ol.sum li i,@ .tline .row > b{color:var(--accent2)}",
        DOC_INK
      ].concat(
        K.skin({ surface: "rule", band: "solid" }),
        [kbox() + "{border-top:4px solid var(--ink)}", kcorner("0")],
        kscenes(ED_RULES, ED_BLOCK, { sec: ".5" })
      ))
    },
    {
      /* 겉: 올린 면(빛나는 가는 테두리의 유리) · 모서리 22 · 무늬: 고리 두른 행성과 별 · 바탕: 옅은 성운과 별빛 */
      id: "galaxy", name: "우주 글래스", desc: "깊은 남보라 우주에 별빛과 유리 카드. 과학·정보·진로 특강처럼 미래를 이야기할 때 좋습니다.",
      fonts: { display: "wanted", body: "pretendard" }, titleWeight: 800, radius: 22,
      vars: K.tone({ bg: "#05071a", sheet: "#0d1130", ink: "#eef1ff", muted: "#aab3d8", line: "rgba(160,180,255,.24)", card: "rgba(255,255,255,.07)",
        accent: "#62e6ff", "accent-ink": "#04122a", "accent-soft": "rgba(98,230,255,.13)", accent2: "#ff7ac6", mark: "rgba(255,122,198,.40)" }),
      css: K.css("galaxy", [
        "@ .deco::before{content:'';position:absolute;inset:0;background:radial-gradient(560px 440px at 90% 6%,color-mix(in srgb,var(--accent2) 10%,transparent),transparent 70%),radial-gradient(680px 520px at 4% 100%,color-mix(in srgb,var(--accent) 9%,transparent),transparent 70%)}",
        "@ .deco::after{content:'';position:absolute;inset:0;opacity:.4;background:" + GX_STARS + ";background-size:240px 200px,170px 150px,310px 260px,410px 330px,530px 470px}",
        "@ .eyebrow{letter-spacing:.08em}@ .eyebrow::before{content:'';width:12px;height:12px;border-radius:50%;background:var(--accent2);box-shadow:0 0 14px var(--accent2)}",
        "@ .title::after{content:'';display:block;width:96px;height:6px;margin-top:18px;border-radius:3px;background:linear-gradient(90deg,var(--accent),var(--accent2))}",
        "@ ul.pts li::before{width:18px;height:18px;border-radius:0;top:.5em;background:var(--accent);clip-path:polygon(50% 0,63% 37%,100% 50%,63% 63%,50% 100%,37% 63%,0 50%,37% 37%)}",
        /* 그래프: 어두운 바탕에서 읽히는 색 */
        "@ .bar-row .bt{background:rgba(255,255,255,.09)}@ .line-chart .dot{fill:var(--sheet)}",
        "@ .stack-bar .sb-seg{color:#06102e}@ .s0{background:#62e6ff}@ .s1{background:#ff7ac6}@ .s2{background:#a29bff}@ .s3{background:#ffd36e}@ .s4{background:#6ee7b7}@ .s5{background:#d1a8ff}",
        DOC_INK
      ].concat(
        K.skin({ surface: "raised", band: "solid" }),
        [kbox() + "{border:1px solid color-mix(in srgb,var(--accent) 32%,var(--line));box-shadow:inset 0 1px 0 rgba(255,255,255,.28),0 22px 44px -24px rgba(0,0,0,.7)}"],
        kscenes(GX_PLANET, GX_MOON)
      ))
    },
    {
      /* 겉: 올린 면(테두리 없는 둥근 블록) · 모서리 28 · 무늬: 벤토 모자이크 · 틀: 위쪽 점 세 개 */
      id: "bento", name: "비즈니스 벤토", desc: "회색 바탕 위 둥근 흰 블록. 인디고와 라임 포인트로 보고·제안·연수의 숫자와 표를 또렷하게 보여줍니다.",
      fonts: { display: "suit", body: "suit" }, titleWeight: 800, radius: 28,
      vars: K.tone({ bg: "#dfe3ea", sheet: "#eceef3", ink: "#0f1222", muted: "#56607a", line: "#dde1ea", card: "#ffffff",
        accent: "#4338ca", "accent-text": "#4338ca", "accent-ink": "#ffffff", "accent-soft": "rgba(67,56,202,.09)", accent2: "#4d6b00", mark: "#d6f58f" }),
      css: K.css("bento", [
        "@ .deco::before{content:'';position:absolute;left:100px;top:28px;width:22px;height:22px;border-radius:7px;background:var(--accent);box-shadow:30px 0 0 var(--mark),60px 0 0 var(--ink)}",
        "@ .eyebrow::before{content:'';width:36px;height:14px;border-radius:999px;background:var(--mark);box-shadow:0 0 0 2px rgba(15,18,34,.08)}",
        "@ .slide .title{letter-spacing:-.035em}",
        "@ ul.pts li::before{width:16px;height:16px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 5px var(--accent-soft)}",
        "@ em.k{background-image:linear-gradient(var(--mark),var(--mark))}",
        DOC_INK
      ].concat(
        K.skin({ surface: "raised", band: "solid" }),
        [kbox() + "{border:0;box-shadow:0 1px 0 rgba(15,18,34,.04),0 18px 34px -22px rgba(15,18,34,.34)}"],
        kscenes(BT_BLOCKS, BT_ONE, { b: "var(--mark)" })
      ))
    },
    {
      /* 겉: 올린 면(점선으로 오린 종이) · 모서리 24 · 무늬: 겹친 언덕과 해 · 틀: 위쪽 색종이 띠와 오른쪽 견출지
         제목 글꼴: 가는 손글씨(푸어 스토리) → 주아 */
      id: "papercraft", name: "종이 공작", desc: "색종이를 겹쳐 오린 듯한 따뜻한 지면. 둥근 제목 글씨와 점선으로 오린 종이 카드로 초·중등 수업에 맞습니다.",
      fonts: { display: "jua", body: "pretendard" }, titleWeight: 400, radius: 24,
      vars: K.tone({ bg: "#ecd9bf", sheet: "#fff7ea", ink: "#3b2a22", muted: "#7a6256", line: "#ecdcc4", card: "#fffdf8",
        accent: "#2e7d5b", "accent-text": "#1f6b4c", "accent-ink": "#ffffff", "accent-soft": "rgba(46,125,91,.11)", accent2: "#c24b28", mark: "#ffd98a" }),
      chapterColors: ["#2e7d5b", "#2f77a8", "#b9502f", "#7b58ad", "#0f7c82", "#b0446b", "#8f6205"],
      css: K.css("papercraft", [
        /* 숫자 · 연도 · 표는 본문 글꼴로 */
        "@ .slide .num b,@ .slide .tline .row > b,@ .slide .tbl td,@ .slide .tbl th{font-family:var(--f-body);letter-spacing:0}",
        "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:64px;background:" + PC_STRIP + " 0 0/100% 64px no-repeat}",
        "@ .deco::after{content:'';position:absolute;right:0;top:250px;width:46px;height:440px;background:" + PC_TABS + " 0 0/100% 100% no-repeat}",
        "@ .ch-tab{top:46px}",
        "@ .eyebrow::before{content:'';width:18px;height:18px;border-radius:50%;background:#f8b99c;box-shadow:0 2px 0 rgba(120,80,40,.25)}",
        "@ .title::after{content:'';display:block;width:180px;height:14px;margin-top:8px;background:" + PC_WAVE + " no-repeat}",
        "@ ul.pts li::before{width:18px;height:18px;border-radius:50%;background:#f8b99c;box-shadow:0 2px 0 rgba(120,80,40,.25);top:.5em}@ ul.pts li:nth-child(3n+2)::before{background:#9fd3ee}@ ul.pts li:nth-child(3n)::before{background:#a6d78f}",
        DOC_INK
      ].concat(
        K.skin({ surface: "raised", band: "solid" }),
        [kbox() + "{border:2px dashed color-mix(in srgb,var(--accent2) 38%,transparent);box-shadow:" + PC_PAPER + "}"],
        kscenes(PC_HILLS, PC_SUN)
      ))
    },
    {
      /* 칠판 투사(지시서 4절 예외): 넓은 면을 밝게 칠하지 않는다. 카드는 검정 바탕에 테두리만, 띠는 옅은 면,
         표지형 세 장면은 색 면 대신 '검정 면 + 강조색 굵은 테두리 · 밑줄'. 글 자리 60%는 테두리 상자의 크기로 지킨다 */
      id: "projector-green", name: "초록 칠판 투사", desc: "교실의 초록 칠판에 빔프로젝터로 쏠 때 쓰는 양식입니다. 검정은 빛을 쏘지 않아 칠판색이 비치고, 글자는 분필처럼 밝고 굵습니다.",
      fonts: { display: "dohyeon", body: "pretendard" }, titleWeight: 400, radius: 12,
      vars: over(K.tone({ bg: "#000000", sheet: "#000000", ink: "#fff8e1", muted: "#e8e1ca", line: "#fff8e1", card: "#000000",
        accent: "#ffe14d", "accent-text": "#ffe14d", "accent-ink": "#000000", "accent-soft": "#1f1b00", accent2: "#ff9e80", mark: "#ffe14d" }, { tint: 0 }),
        { card: "#000000", line: "#fff8e1" }),
      css: K.css("projector-green", PJ_BASE.concat([
        "@ .deco::before{content:'';position:absolute;left:100px;top:34px;width:140px;height:8px;background:var(--accent)}",
        "@ em.k{background:none;color:var(--accent);text-decoration:underline;text-decoration-thickness:4px;text-underline-offset:6px}",
        "@ .title::after{content:'';display:block;width:160px;height:8px;margin-top:14px;background:var(--accent2)}"
      ],
        K.skin({ surface: "outline", band: "soft" }),
        [kbox() + "{background:var(--sheet);border:3px solid var(--ink)}",
          "@ .opt,@ .ord{background:var(--sheet);border:3px solid var(--ink);box-shadow:none}",
          "@ .key:not(.key-line){border:3px solid var(--accent);border-left:14px solid var(--accent)}",
          "@ .opt.ans,@ .quiz.revealed .opt.ans{background:var(--accent);color:#000;border-color:var(--accent);box-shadow:none}@ .opt.ans i,@ .quiz.revealed .opt.ans i{color:#000}@ .ord.ok{background:var(--accent-soft);border-color:var(--accent)}@ .ord.ok::before{background:var(--accent);color:#000}@ .ord small{color:var(--accent)}",
          "@ .card .bk{background:var(--accent);color:#000}@ .doc-kind,@ .rec-chip{background:var(--accent);color:#000}",
          "@ .tbl thead th{background:var(--accent);color:#000}@ .tbl tbody tr:nth-child(even){background:transparent}@ .tbl tbody tr.hl{background:var(--accent-soft)}@ .tbl tbody tr.hl th,@ .tbl tbody tr.hl td{color:var(--accent)}",
          "@ .bar-row .bt{background:#000;border:3px solid var(--ink);border-radius:6px}@ .line-chart .dot{fill:#000;stroke:var(--accent);stroke-width:7}",
          "@ .stack-bar .sb-seg{color:#000}@ .s0{background:#ffe14d}@ .s1{background:#ff9e80}@ .s2{background:#fff8e1}@ .s3{background:#ffb347}@ .s4{background:#ffd1c2}@ .s5{background:#fff2a0}",
          "@ .chart-note{border-left:10px solid var(--accent)}@ .tline .row.hl > b{color:var(--accent2)}",
          "@ .t-cover .big,@ .t-finale .title,@ .t-section .sec-label{color:var(--accent)}"],
        pjScenes()
      ))
    },
    {
      /* 칠판 투사(지시서 4절 예외): 눈부심을 줄인 미색 바탕, 그림자 대신 굵은 테두리. 표지형 세 장면은 색 면 대신 굵은 테두리 · 밑줄 */
      id: "projector-white", name: "흰 칠판 투사", desc: "교실의 흰 칠판(화이트보드)에 빔프로젝터로 쏠 때 쓰는 양식입니다. 눈부심을 줄이려 바탕을 미색으로 눌렀고, 글자와 테두리는 짙고 굵게 했습니다.",
      fonts: { display: "pretendard", body: "pretendard" }, titleWeight: 900, radius: 12,
      vars: over(K.tone({ bg: "#cfcabd", sheet: "#e9e6dc", ink: "#0b0f19", muted: "#3a4150", line: "#0b0f19", card: "#ffffff",
        accent: "#12329a", "accent-text": "#12329a", "accent-ink": "#ffffff", "accent-soft": "#ffd400", accent2: "#b3121f", mark: "#ffd400" }, { tint: 0 }),
        { bg: "#cfcabd", line: "#0b0f19" }),
      css: K.css("projector-white", PJ_BASE.concat([
        "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:14px;background:linear-gradient(90deg,var(--accent2) 0 240px,var(--ink) 240px)}",
        "@ .title::after{content:'';display:block;width:160px;height:10px;margin-top:14px;background:var(--accent2)}"
      ],
        K.skin({ surface: "outline", band: "soft" }),
        [kbox() + "{border:3px solid var(--ink)}",
          "@ .opt,@ .ord{border:3px solid var(--ink);box-shadow:none}",
          "@ .key:not(.key-line){border:3px solid var(--ink);border-left:14px solid var(--accent)}@ .key-chip{border:3px solid var(--ink)}",
          "@ .opt.ans,@ .quiz.revealed .opt.ans{background:var(--accent);color:#fff;box-shadow:none}@ .ord.ok{background:var(--mark)}@ .ord.ok::before{background:var(--ink);color:#fff}@ .ord small{color:var(--ink)}",
          "@ .tbl tbody tr.hl{background:var(--mark)}@ .tbl tbody tr.hl th{color:var(--ink)}",
          "@ .bar-row .bt{background:#fff;border:3px solid var(--ink);border-radius:6px}@ .line-chart .dot{fill:var(--mark);stroke:var(--accent);stroke-width:7}",
          "@ .s0{background:#12329a}@ .s1{background:#b3121f}@ .s2{background:#0b0f19}@ .s3{background:#7a4a00}@ .s4{background:#0b5d2f}@ .s5{background:#5b1f8a}",
          "@ .chart-note{border-left:10px solid var(--accent2)}",
          "@ .t-cover .big,@ .t-section .sec-label{color:var(--accent)}"],
        pjScenes()
      ))
    }
  ];

  /* 디자인 묶음(engine/families/pack-*.js): 기본 템플릿처럼 쓰는 디자인. css는 "@"를 ".th-<id>"로 바꾼 규칙 목록 */
  function designOf(id) {
    var F = g.DeckFamilies || [];
    for (var i = 0; i < F.length; i++) {
      if (F[i].id !== id) continue;
      if (Array.isArray(F[i].css)) F[i].css = rules(F[i].id, F[i].css);
      return F[i];
    }
    return null;
  }
  function byId(id) {
    for (var i = 0; i < BUILTIN.length; i++) if (BUILTIN[i].id === id) return BUILTIN[i];
    return designOf(id) || BUILTIN[0];
  }

  function cssUrl(u) { return "url('" + String(u).replace(/['\\\n]/g, "") + "')"; }
  function safe(v) { return String(v == null ? "" : v).replace(/[;{}<>]/g, ""); }
  /* 목록에 없는 글꼴 이름(양식에서 가져온 글꼴)은 그대로 쓰고 맑은 고딕으로 받친다 */
  function family(key) {
    if (FONTS[key]) return FONTS[key];
    var name = String(key || "").replace(/["';{}<>\\]/g, "").trim();
    return name ? '"' + name + '",' + FONTS.malgun : FONTS.pretendard;
  }

  function hexSoft(hex) {
    var m = /^#?([0-9a-f]{6})$/i.exec(hex || "");
    if (!m) return "rgba(0,0,0,.08)";
    var n = parseInt(m[1], 16);
    return "rgba(" + (n >> 16) + "," + ((n >> 8) & 255) + "," + (n & 255) + ",.13)";
  }

  /* 테마 객체(기본 또는 사용자) → 덱에 붙일 클래스와 CSS */
  function resolve(t) {
    t = t || {};
    var base = byId(t.base || t.id);
    var isUser = !!t.base;
    var vars = Object.assign({}, base.vars, t.vars || {});
    if (t.vars && t.vars.accent && !t.vars["accent-soft"]) vars["accent-soft"] = hexSoft(t.vars.accent);
    var fonts = Object.assign({}, base.fonts, t.fonts || {});
    var pad = Object.assign({}, base.pad || {}, t.insets || {});
    var lines = [];
    Object.keys(vars).forEach(function (k) { lines.push("--" + k + ":" + safe(vars[k])); });
    lines.push("--f-display:" + family(fonts.display));
    lines.push("--f-body:" + family(fonts.body));
    /* 굵기가 하나뿐인 글꼴은 억지로 굵게 칠하지 않는다 (뭉툭하고 딱딱해 보임) */
    var single = SINGLE_WEIGHT.indexOf(fonts.display) >= 0;
    lines.push("--title-w:" + (single ? 400 : (t.titleWeight || base.titleWeight || 800)));
    lines.push("--heavy-w:" + (single ? 400 : 900));
    if (t.radius || base.radius) lines.push("--radius:" + (+(t.radius || base.radius)) + "px");
    if (base.titleSize) lines.push("--title-size:" + base.titleSize + "px");
    ["t", "r", "b", "l"].forEach(function (k) {
      if (pad[k] != null && pad[k] !== "") lines.push("--pad-" + k + ":" + (+pad[k]) + "px");
    });
    /* 기본 템플릿 규칙이 같은 바탕을 쓰는 사용자 양식에 새지 않게 :not(.user)로 가둔다 */
    var sel = ".deck.th-" + base.id + (isUser ? ".user.u-" + safe(t.id) : ":not(.user)");
    var css = sel + "{" + lines.join(";") + "}";
    /* 사용자 양식에 배경 그림이 있으면 바탕 템플릿의 장식은 쓰지 않는다 (양식 그림이 장식을 맡음) */
    if (base.css && !(isUser && (t.sheetImage || t.coverImage))) css += base.css.split(".th-" + base.id).join(sel);
    var colors = t.chapterColors || (isUser && t.vars && t.vars.accent ? null : base.chapterColors);
    if (colors) {
      colors.forEach(function (c, i) { css += sel + ' .slide[data-ch="' + i + '"]{--accent:' + safe(c) + ";--accent-soft:" + hexSoft(c) + "}"; });
    }
    if (t.sheetImage) css += sel + " .slide{--sheet-img:" + cssUrl(t.sheetImage) + "}" + sel + " .slide .deco{display:none}";
    if (t.coverImage) css += sel + " .slide.t-cover," + sel + " .slide.t-section," + sel + " .slide.t-finale{--sheet-img:" + cssUrl(t.coverImage) + "}";
    if (t.sectionImage) css += sel + " .slide.t-section{--sheet-img:" + cssUrl(t.sectionImage) + "}";
    if (t.finaleImage) css += sel + " .slide.t-finale{--sheet-img:" + cssUrl(t.finaleImage) + "}";
    if (t.sheetImage || t.coverImage) css += sel + " .slide{background-image:var(--sheet-img)}" + sel + " .slide.t-cover .cover-img::after{display:none}";
    if (t.titleSize) css += sel + "{--title-size:" + (+t.titleSize) + "px}";
    /* 양식 레이아웃: 장면 종류마다 그 레이아웃의 배경, 본문 자리(여백), 제목 크기·정렬을 쓴다 (PPT에서 레이아웃을 골라 채우듯) */
    (t.layouts || []).forEach(function (L) {
      (L.types || []).forEach(function (ty) {
        var s2 = sel + " .slide.t-" + safe(ty);
        var p = L.pad || {};
        css += s2 + "{--sheet-img:" + cssUrl(L.url) + ";background-image:var(--sheet-img);--pad-t:" + (+p.t || 72) + "px;--pad-r:" + (+p.r || 100) + "px;--pad-b:" + (+p.b || 92) + "px;--pad-l:" + (+p.l || 100) + "px}";
        if (L.title && L.title.size) css += s2 + "{--title-size:" + (+L.title.size) + "px}";
        if (L.title && L.title.align === "center") css += s2 + " .title{text-align:center;margin-left:auto;margin-right:auto}" + s2 + " .title::after{margin-left:auto;margin-right:auto}";
        /* 제목은 양식의 제목 자리 아래 끝에 맞춘다 (두 줄이면 위로 자란다). 양식에 밑줄이 있으니 테마의 제목 밑 장식은 끈다 */
        if (L.title && +L.title.bottom) {
          css += s2 + " .fit>.title{height:" + (+L.title.bottom) + "px;margin-top:0;align-content:end;flex:none;max-width:none}" + s2 + " .fit>.title::after{display:none}";
        }
        /* 스티커를 비키느라 본문 여백만 넓힌 레이아웃: 제목은 양식의 원래 제목 폭(넓힌 만큼 바깥으로)을 쓴다 */
        var ext = L.titleExt || {};
        if (+ext.l || +ext.r) {
          css += s2 + " .fit>.title{max-width:none!important;margin-left:" + (-(+ext.l || 0)) + "px!important;margin-right:" + (-(+ext.r || 0)) + "px!important}";
        }
        css += s2 + " .foot{display:none}" + s2 + " .ch-tab{display:none}";
      });
    });
    if (t.titleAlign === "center") css += sel + " .slide:not(.t-cover):not(.t-section):not(.t-finale) .title{text-align:center;margin-left:auto;margin-right:auto}" +
      sel + " .slide:not(.t-cover):not(.t-section):not(.t-finale) .eyebrow{justify-content:center}" + sel + " .title::after{margin-left:auto;margin-right:auto}";
    if (t.logo) css += sel + " .slide::after{content:'';position:absolute;right:28px;top:22px;width:150px;height:56px;background:" + cssUrl(t.logo) + " right top/contain no-repeat;z-index:4}";
    /* 사용자 양식의 추가 CSS는 그 양식 안에서만 적용한다 (CSS 중첩) */
    if (t.css) css += sel + "{" + String(t.css).replace(/<\/?style/gi, "") + "}";
    return { cls: "deck th-" + base.id + (isUser ? " user u-" + safe(t.id) : ""), css: css, base: base };
  }

  g.DeckThemes = { BUILTIN: BUILTIN, FONTS: FONTS, FONT_NAMES: FONT_NAMES, FONT_CSS: FONT_CSS, byId: byId, resolve: resolve, hexSoft: hexSoft };
})(typeof window !== "undefined" ? window : globalThis);
