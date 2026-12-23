"""수업 자료에 넣을 수 있는 공개 그림을 찾고 안전하게 받는다 (표준 라이브러리만).

출처 다섯 곳(모두 인증키가 필요 없다):
  commons   위키미디어 공용 (우리말 검색 됨)
  heritage  국가유산청 (공공누리 제1유형 사진만, 우리말 검색)
  openverse Openverse (CC 그림 모음, 영어 검색어가 잘 맞음)
  nasa      NASA 그림 자료실 (영어)
  met       메트로폴리탄 미술관 (퍼블릭 도메인 작품만, 영어)

허용 라이선스: 퍼블릭 도메인·CC0, CC BY, CC BY-SA, 공공누리 제1유형.
상업 이용 금지(NC)·변경 금지(ND)·공공누리 제2~4유형·GPL/GFDL 전용은 뺀다.

보내는 것은 검색어뿐이다. 교사 이름·학교·파일 내용은 보내지 않는다.

쓰는 법:
  python image_search.py search "고려청자" --en "Goryeo celadon" --sources commons,heritage,openverse --limit 8
  python image_search.py get "<image_url>" --source commons -o 그림.jpg

search 는 후보를 JSON으로 출력한다. 항목마다 title(제목), image_url(그림 주소), license(라이선스),
author(만든 이), page(출처 페이지), credit(그림 아래·출처 장면에 적을 표기 문구), source, kind, share_alike 등.
get 은 그림 주소를 검사(https·출처별 누리집·내부망 아님·넘어가기 단계마다 다시 검사)한 뒤 받아,
내용이 실제 그림(jpg·png·gif·webp)일 때만 저장한다. 이름을 푼 IP를 검사한 뒤 그 IP로 바로 접속한다
(인증서·SNI·Host 는 원래 이름으로). PPTX 에 넣을 그림은 --formats jpg,png 로 webp 를 뺀다.
끝 코드: 0 성공, 1 실패, 2 잘못 씀.
"""

from __future__ import annotations

import argparse
import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path

UA = "Teachwright-image-search/0.1 (classroom slide tool)"
TIMEOUT = 15
MIN_WIDTH = 500                      # 이보다 작은 그림은 화면에서 흐릿하다
MAX_DOWNLOAD = 12 * 1024 * 1024
MAX_REDIRECTS = 3
GET_TIMEOUT = 30                     # 받기: 접속·읽기 한 번마다 기다리는 초
DEADLINE = 60                        # 받기 전체(넘어가기 포함) 마감 초. 아주 느린 응답이 붙잡아 두지 않게
CHUNK = 64 * 1024
FORMATS = ("jpg", "png", "gif", "webp")
HERITAGE_ITEMS, MET_OBJECTS = 3, 8   # 두 번 묻는 출처는 앞쪽 몇 개만 자세히 묻는다
MET_OBJECT = "https://collectionapi.metmuseum.org/public/collection/v1/objects/"   # 검색은 v1.1, 작품 정보는 v1

SOURCES = {
    "commons": {"name": "위키미디어 공용", "lang": "ko", "api": "https://commons.wikimedia.org/w/api.php",
                "hosts": ("upload.wikimedia.org", "thumb.wikimedia.org")},
    "heritage": {"name": "국가유산청", "lang": "ko", "api": "https://www.khs.go.kr/cha/", "hosts": ("www.khs.go.kr",)},
    "openverse": {"name": "Openverse", "lang": "en", "api": "https://api.openverse.org/v1/images/", "hosts": None},
    "nasa": {"name": "NASA", "lang": "en", "api": "https://images-api.nasa.gov/search", "hosts": ("images-assets.nasa.gov",)},
    "met": {"name": "메트로폴리탄 미술관", "lang": "en", "api": "https://collectionapi.metmuseum.org/public/collection/v1.1/",
            "hosts": ("images.metmuseum.org",)},
}
DEFAULT_SOURCES = ("commons", "openverse")

# ---------- 라이선스 ----------
BAD_LICENSE = re.compile(r"(\bnc\b|-nc\b|non-?commercial|\bnd\b|-nd\b|no ?deriv|fair use|all rights reserved|"
                         r"kogl type ?[234]|공공누리 ?제? ?[234] ?유형|\bgpl\b|\bgfdl\b|\blgpl\b)", re.I)


def classify_license(name: str, version: str = "") -> dict:
    """라이선스 이름 → {ok, kind(pd|kogl1|by|by-sa), label, share_alike}. 쓸 수 없으면 {ok: False}."""
    s = str(name or "").strip().lower()
    ver = " " + str(version).strip() if version else ""
    if not s or BAD_LICENSE.search(s):
        return {"ok": False}
    if re.match(r"^(cc0|cc-0|cc zero)", s):
        return {"ok": True, "kind": "pd", "label": "CC0", "share_alike": False}
    if re.match(r"^(pdm|public domain|pd\b|pd-|no restrictions|퍼블릭 도메인)", s):
        return {"ok": True, "kind": "pd", "label": "퍼블릭 도메인", "share_alike": False}
    if re.match(r"^(kogl type ?1|공공누리 ?제? ?1 ?유형)", s):
        return {"ok": True, "kind": "kogl1", "label": "공공누리 제1유형", "share_alike": False}
    m = re.match(r"^(?:cc[ -])?by[ -]sa(?:[ -]?(\d(?:\.\d)?))?", s)
    if m:
        return {"ok": True, "kind": "by-sa", "label": "CC BY-SA" + (" " + m[1] if m[1] else ver), "share_alike": True}
    m = re.match(r"^(?:cc[ -])?by(?:[ -]?(\d(?:\.\d)?))?$", s) or re.match(r"^cc[ -]by[ -]?(\d(?:\.\d)?)?\b", s)
    if m:
        return {"ok": True, "kind": "by", "label": "CC BY" + (" " + m[1] if m[1] else ver), "share_alike": False}
    return {"ok": False}


# ---------- 글 다듬기 ----------
def strip(html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", str(html or ""))
    return re.sub(r"\s+", " ", unescape(text)).strip()


def cut(s: str, n: int) -> str:
    t = strip(s)
    return t[: n - 1] + "…" if len(t) > n else t


NO_AUTHOR = "작가 미상"
UNKNOWN_AUTHOR = re.compile(r"^(unknown(\s+(author|artist|photographer|creator))?|anonymous|anon\.?|n/?a|none|"
                            r"not\s+(known|given|provided)|unidentified|작자\s*미상|작가\s*미상|미상|알\s*수\s*없음)$", re.I)


def tidy_author(raw: str) -> str:
    """같은 이름의 되풀이("A A", "A, A")는 한 번으로, 모른다는 말은 "작가 미상"으로(이름을 지어내지 않는다)."""
    s = strip(raw)
    for _ in range(3):
        m = re.match(r"^(.{2,}?)(?:\s*[,;/|·]\s*|\s+)\1$", s, re.I)
        if not m or not (re.search(r"\s", m[1].strip()) or len(m[1].strip()) >= 5):
            break
        s = m[1].strip()
    return NO_AUTHOR if not s or UNKNOWN_AUTHOR.match(s) else s


def tidy_title(raw: str) -> str:
    """파일 이름 같은 제목("Amsadong_IMG_2081.jpg")에서 확장자·밑줄·사진기 일련번호를 걷어 낸다."""
    first = re.sub(r"^File:", "", strip(raw), flags=re.I)
    s = re.sub(r"\.(jpe?g|png|webp|gif|tiff?|svg)$", "", first, flags=re.I).replace("_", " ")
    s = re.sub(r"\b(IMG|DSC[FN]?|DSCN|PICT|P|MVC|SAM|GOPR|DJI|KakaoTalk|Screenshot)[\s\-]*\d{3,}\w*\b", " ", s, flags=re.I)
    s = re.sub(r"(^|\s)\(?\d{5,}\)?(?=\s|$)", " ", s)
    s = re.sub(r"^[\s\-–·,]+|[\s\-–·,]+$", "", re.sub(r"\s+", " ", s)).strip()
    return s or first


def make_credit(author: str, label: str, where: str) -> str:
    """그림 아래·출처 장면에 적는 표기 문구: "사진: 만든 이 · 라이선스 · 출처"."""
    return "사진: " + cut(tidy_author(author), 60) + " · " + label + " · " + where


def format_of(url: str, hint: str = "") -> str:
    """그림 형식(jpg|png|gif|webp): 주소 끝 확장자, 없으면 mime·filetype 힌트. 모르면 ""."""
    for raw in (urllib.parse.urlsplit(str(url or "")).path, str(hint or "")):
        m = re.search(r"(?:\.|/|^)(jpe?g|png|gif|webp)$", raw.strip().lower())
        if m:
            return "jpg" if m[1].startswith("jp") else m[1]
    return ""


def item(source, ident, title, image_url, page, lic, author, credit, **extra) -> dict:
    fmt = format_of(image_url, extra.pop("format_hint", ""))
    base = {"source": source, "id": str(ident), "title": tidy_title(title) if source == "commons" else cut(title, 120),
            "image_url": image_url, "thumb": extra.pop("thumb", image_url), "w": extra.pop("w", 0), "h": extra.pop("h", 0),
            "page": page or "", "license": lic["label"], "license_url": extra.pop("license_url", ""), "kind": lic["kind"],
            "share_alike": lic["share_alike"], "author": cut(tidy_author(author), 80), "credit": credit,
            "format": fmt}
    base.update(extra)
    return base


# ---------- 출처별 응답 → 후보 (네트워크 없이 시험한다) ----------
def from_commons(data: dict, drawings: bool = False) -> list[dict]:
    pages = sorted((p for p in ((data or {}).get("query") or {}).get("pages", {}).values() if isinstance(p, dict)),
                   key=lambda p: p.get("index", 0))
    mime_ok = r"^image/(jpeg|png|webp)$" if not drawings else r"^image/(jpeg|png|webp|svg\+xml|tiff)$"
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [None])[0]
        if not isinstance(ii, dict):
            continue
        if not ii or not re.match(mime_ok, ii.get("mime", "")) or (ii.get("width") or 0) < MIN_WIDTH:
            continue
        url = ii.get("thumburl") or ii.get("url")
        if drawings and not re.search(r"\.(png|jpe?g)(\?|$)", url or "", re.I):
            continue
        md = ii.get("extmetadata") or {}
        lic = classify_license(strip((md.get("LicenseShortName") or {}).get("value")))
        if not lic["ok"]:
            continue
        author = strip((md.get("Artist") or {}).get("value"))
        out.append(item("commons", p.get("pageid") or p.get("title"), p.get("title", ""), url, ii.get("descriptionurl"), lic, author,
                        make_credit(author, lic["label"], SOURCES["commons"]["name"]),
                        format_hint=ii.get("mime", ""), w=ii.get("thumbwidth") or ii.get("width") or 0, h=ii.get("thumbheight") or ii.get("height") or 0,
                        license_url=strip((md.get("LicenseUrl") or {}).get("value")),
                        desc=cut((md.get("ImageDescription") or {}).get("value"), 160)))
    return out


OV_PROVIDER = {"wikimedia": "위키미디어 공용", "flickr": "Flickr", "nasa": "NASA"}


def from_openverse(data: dict) -> list[dict]:
    out = []
    for r in (data or {}).get("results") or []:
        if not isinstance(r, dict) or r.get("mature") or (r.get("width") and r["width"] < MIN_WIDTH):
            continue
        if r.get("filetype") and not re.match(r"^(jpe?g|png|webp)$", r["filetype"], re.I):
            continue
        lic = classify_license(r.get("license"), r.get("license_version"))
        if not lic["ok"]:
            continue
        where = OV_PROVIDER.get(r.get("provider"), r.get("provider") or "Openverse")
        out.append(item("openverse", r.get("id") or r.get("url"), r.get("title", ""), r.get("url"), r.get("foreign_landing_url"), lic,
                        r.get("creator"), make_credit(r.get("creator"), lic["label"], where + " (Openverse)"),
                        format_hint=r.get("filetype") or "", thumb=r.get("thumbnail") or r.get("url"), w=r.get("width") or 0, h=r.get("height") or 0,
                        license_url=r.get("license_url") or "", attribution=cut(r.get("attribution"), 400)))
    return out


# NASA 자료는 미국 정부 저작물이라 퍼블릭 도메인이 원칙이지만, 다른 기관·통신사 사진이 섞여 있어 그런 표시가 있으면 뺀다
NASA_THIRD_PARTY = re.compile(r"(©|copyright|courtesy of|getty|associated press|\bap photo\b|reuters|\besa\b|jaxa|roscosmos|csa/|dlr)", re.I)
PD = {"ok": True, "kind": "pd", "share_alike": False}


def from_nasa(data: dict) -> list[dict]:
    out = []
    for it in ((data or {}).get("collection") or {}).get("items") or []:
        d = (it.get("data") or [None])[0] if isinstance(it, dict) else None
        if not isinstance(d, dict) or d.get("media_type") != "image":
            continue
        who = " ".join(x for x in (d.get("photographer"), d.get("secondary_creator")) if x)
        if NASA_THIRD_PARTY.search(who + " " + (d.get("description") or "")):
            continue
        links = it.get("links") or []
        links = [x for x in links if isinstance(x, dict) and x.get("href")]
        small = next((x for x in links if x.get("rel") in ("alternate", "preview")), links[0] if links else None)
        orig = next((x for x in links if x.get("rel") == "canonical"), None)
        if not small:
            continue
        author = "NASA" + ("/" + d["center"] if d.get("center") else "") + (" · " + d["photographer"] if d.get("photographer") else "")
        out.append(item("nasa", d.get("nasa_id"), d.get("title", ""), (orig or small)["href"],
                        "https://images.nasa.gov/details/" + urllib.parse.quote(str(d.get("nasa_id", ""))),
                        {**PD, "label": "퍼블릭 도메인(NASA)"}, author, make_credit(author, "퍼블릭 도메인", "NASA 그림 자료실"),
                        thumb=small["href"], w=(orig or {}).get("width") or 0, h=(orig or {}).get("height") or 0,
                        license_url="https://www.nasa.gov/nasa-brand-center/images-and-media/", desc=cut(d.get("description"), 160)))
    return out


def from_met(objects: list) -> list[dict]:
    """메트로폴리탄 미술관 공개 자료: isPublicDomain 인 것만 CC0 로 쓸 수 있다. objects = 작품 응답 목록."""
    out = []
    for o in objects or []:
        if not isinstance(o, dict) or o.get("isPublicDomain") is not True or not o.get("primaryImageSmall"):
            continue
        author = o.get("artistDisplayName") or ", ".join(x for x in (o.get("culture"), o.get("objectDate")) if x)
        out.append(item("met", o.get("objectID"), ", ".join(x for x in (o.get("title"), o.get("objectDate")) if x), o["primaryImageSmall"],
                        o.get("objectURL"), {**PD, "label": "CC0"}, author, make_credit(author, "CC0", SOURCES["met"]["name"]),
                        license_url="https://creativecommons.org/publicdomain/zero/1.0/", desc=cut(o.get("creditLine"), 120)))
    return out


def xml_val(block: str, tag: str) -> str:
    m = re.search("<" + tag + r">\s*(?:<!\[CDATA\[([\s\S]*?)\]\]>|([^<]*))\s*</" + tag + ">", block)
    return strip(m[1] if m and m[1] is not None else (m[2] if m else ""))


def parse_heritage_list(xml: str) -> list[dict]:
    rows = [{"kd": xml_val(b, "ccbaKdcd"), "asno": xml_val(b, "ccbaAsno"), "ctcd": xml_val(b, "ccbaCtcd"), "name": xml_val(b, "ccbaMnm1")}
            for b in str(xml or "").split("<item>")[1:]]
    return [r for r in rows if r["kd"].isdigit() and r["asno"].isdigit() and r["ctcd"].isdigit() and r["name"]]


def nuri_ok(code: str) -> bool:
    """공공누리 기호: A 제1유형, B·C·D 제2~4유형, E 제0유형, F AI 표시(덧붙음). A가 있고 B·C·D가 없을 때만."""
    parts = [p for p in re.split(r"[/,\s]+", str(code or "").upper()) if p]
    return "A" in parts and not any(p in ("B", "C", "D") for p in parts)


def from_heritage(xml: str, meta: dict | None = None) -> list[dict]:
    m = meta or {}
    name = m.get("name") or xml_val(xml, "ccbaMnm1")
    asno = m.get("asno", "")
    page = ("https://www.heritage.go.kr/heri/cul/culSelectDetail.do?ccbaKdcd=" + m.get("kd", "") + "&ccbaAsno=" + asno[2:10]
            + "&ccbaCtcd=" + m.get("ctcd", "")) if len(asno) >= 10 else "https://www.heritage.go.kr"
    lic = {"ok": True, "kind": "kogl1", "label": "공공누리 제1유형", "share_alike": False}
    out = []
    for b in str(xml or "").split("<sn>")[1:]:
        raw = xml_val(b, "imageUrl")
        if not nuri_ok(xml_val(b, "imageNuri")) or not re.match(r"^https?://www\.khs\.go\.kr/", raw):
            continue
        url = re.sub(r"^http:", "https:", raw)
        out.append(item("heritage", url, xml_val(b, "ccimDesc") or name, url, page, lic, "국가유산청",
                        make_credit("국가유산청", lic["label"], "국가유산포털"),
                        license_url="https://www.kogl.or.kr/info/license.do#01-tab", desc=cut(name, 80)))
    return out


# ---------- 검색 ----------
def commons_url(q: str, limit: int, drawings: bool = False) -> str:
    p = {"action": "query", "format": "json", "generator": "search", "gsrsearch": q + ("" if drawings else " filetype:bitmap"),
         "gsrnamespace": "6", "gsrlimit": str(min(40, limit * 3)), "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime",
         "iiurlwidth": "1600", "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist|ImageDescription", "origin": "*"}
    return SOURCES["commons"]["api"] + "?" + urllib.parse.urlencode(p)


def openverse_url(q: str, limit: int) -> str:
    p = {"q": q, "license_type": "commercial,modification", "license": "cc0,pdm,by,by-sa",
         "page_size": str(min(40, limit * 2)), "mature": "false"}
    return SOURCES["openverse"]["api"] + "?" + urllib.parse.urlencode(p)


def nasa_url(q: str, limit: int) -> str:
    return SOURCES["nasa"]["api"] + "?" + urllib.parse.urlencode({"q": q, "media_type": "image", "page_size": str(min(40, limit * 2))})


def get_text(url: str, accept: str = "application/json") -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # 검색 주소는 위에서 정한 API 주소뿐이다
        return r.read(4 * 1024 * 1024).decode("utf-8", "replace")


def run_source(src: str, q: str, limit: int, fetch=get_text, drawings: bool = False) -> list[dict]:
    """출처 하나에 묻는다. fetch(url, accept) → 응답 글 (시험에서 바꿔 끼운다)."""
    if src == "commons":
        return from_commons(json.loads(fetch(commons_url(q, limit, drawings), "application/json")), drawings)
    if src == "openverse":
        return from_openverse(json.loads(fetch(openverse_url(q, limit), "application/json")))
    if src == "nasa":
        return from_nasa(json.loads(fetch(nasa_url(q, limit), "application/json")))
    api = SOURCES[src]["api"]
    if src == "heritage":
        found = parse_heritage_list(fetch(api + "SearchKindOpenapiList.do?" + urllib.parse.urlencode({"pageUnit": "10", "ccbaMnm1": q}), "text/xml"))
        out = []
        for h in found[:HERITAGE_ITEMS]:
            qs = urllib.parse.urlencode({"ccbaKdcd": h["kd"], "ccbaAsno": h["asno"], "ccbaCtcd": h["ctcd"]})
            try:
                out += from_heritage(fetch(api + "SearchImageOpenapi.do?" + qs, "text/xml"), h)
            except (OSError, ValueError, http.client.HTTPException):
                continue
        return out[: limit * 2]
    found = json.loads(fetch(api + "search?" + urllib.parse.urlencode({"q": q, "hasImages": "true"}), "application/json"))
    ids = [x for x in (found or {}).get("objectIDs") or [] if isinstance(x, int)][:MET_OBJECTS]
    objs = []
    for oid in ids:
        try:
            objs.append(json.loads(fetch(MET_OBJECT + str(oid), "application/json")))
        except (OSError, ValueError, http.client.HTTPException):
            continue
    return from_met(objs)


def key_of(it: dict) -> str:
    """같은 그림 알아보기: 설명 쪽 주소(국가유산청은 유산 하나의 사진들이 쪽을 같이 쓰므로 그림 주소)."""
    k = it["image_url"] if it["source"] == "heritage" else (it.get("page") or it["image_url"])
    return re.sub(r"[?#].*$", "", re.sub(r"^https?://(www\.)?", "", str(k or "").lower()))


def dedupe(items: list[dict]) -> list[dict]:
    seen, out = set(), []
    for it in items:
        k = key_of(it)
        if k and k in seen:
            continue
        seen.add(k)
        out.append(it)
    return out


def usable(it: dict, formats=None) -> bool:
    """받을 수 있는 후보만: get 이 받아 줄 주소(https·출처별 누리집)이고, formats 를 주면 그 형식(모르는 형식은 get 이 다시 본다)."""
    if not safe_image_url(it.get("image_url"), it.get("source", "")):
        return False
    return not formats or not it.get("format") or it["format"] in formats


def search(query: str, sources=DEFAULT_SOURCES, limit: int = 12, query_en: str = "", fetch=get_text, drawings: bool = False,
           formats=None) -> dict:
    """검색어 하나 → {items, errors}. 출처 하나가 실패해도 나머지 결과는 돌려준다. 출처를 번갈아 섞는다.
    formats: 받을 그림 형식(예: ("jpg", "png") 이면 PPTX 가 못 넣는 webp 를 뺀다). 없으면 모두."""
    q = str(query or "").strip()[:120]
    if not q:
        return {"items": [], "errors": []}
    q_en = str(query_en or "").strip()[:120] or q
    limit = max(1, min(30, int(limit or 12)))
    srcs = [s for s in sources if s in SOURCES]
    errors, parts = [], []

    def one(src):
        try:
            return run_source(src, q_en if SOURCES[src]["lang"] == "en" else q, limit, fetch, drawings)
        except Exception as e:  # noqa: BLE001 - 출처 하나의 이상한 응답(모양이 다른 JSON, 끊긴 응답 등)은 그 출처 오류로만 남긴다
            msg = "시간 초과" if isinstance(e, TimeoutError) else (type(e).__name__ + ": " + str(e))[:200]
            errors.append({"source": src, "message": msg})
            return []

    with ThreadPoolExecutor(max_workers=max(1, len(srcs))) as pool:
        parts = list(pool.map(one, srcs))
    mixed, i = [], 0
    while len(mixed) < limit * 3 and any(len(p) > i for p in parts):
        mixed += [p[i] for p in parts if len(p) > i and usable(p[i], formats)]
        i += 1
    return {"items": dedupe(mixed)[:limit], "errors": errors}


def rank_for(items: list[dict], slot_w: int = 0, slot_h: int = 0) -> list[dict]:
    """그림 칸 모양에 맞는 차례: 가로세로 비가 가깝고, 칸보다 충분히 크고, 조건이 쉬운 라이선스를 앞에."""
    import math
    target = slot_w / slot_h if slot_w and slot_h else 16 / 10
    need = slot_w or 800
    lic = {"pd": 0, "kogl1": 0.05, "by": 0.1, "by-sa": 0.2}

    def score(it):
        w, h = it.get("w") or 0, it.get("h") or 0
        shape = abs(math.log((w / h if w and h else target) / target))
        small = max(0, (need - w) / need) if w else 0.3
        return shape + small + lic.get(it.get("kind"), 0.3)
    return sorted(items, key=score)


# ---------- 받기 (안전 검사) ----------
INTERNAL_HOST = re.compile(r"(^|\.)(localhost|local|internal|localdomain|lan|home|corp|intranet)$")


def private_ip(raw: str) -> bool:
    """공개 인터넷 주소가 아니면 참(사설·루프백·링크로컬·통신사 내부·멀티캐스트·지정 안 됨, IPv4를 품은 IPv6 포함). IP가 아닌 글도 참."""
    try:
        ip = ipaddress.ip_address(str(raw or "").strip("[]").split("%")[0])
    except ValueError:
        return True
    if isinstance(ip, ipaddress.IPv6Address):
        low = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
        if int(ip) <= 1:                                   # :: 와 ::1
            return True
        if ip.ipv4_mapped:                                 # ::ffff:a.b.c.d
            ip = ip.ipv4_mapped
        elif int(ip) >> 32 == 0 or ip in ipaddress.ip_network("64:ff9b::/96"):   # ::a.b.c.d, NAT64
            ip = low
    if isinstance(ip, ipaddress.IPv4Address) and ip in ipaddress.ip_network("100.64.0.0/10"):
        return True
    return not ip.is_global or ip.is_multicast


def safe_image_url(raw: str, source: str = "") -> urllib.parse.SplitResult | None:
    """주소 글 검사: https만, 기본 포트만, 계정 정보 없음, IP 글자 그대로·내부 이름 안 됨, 출처마다 정해진 누리집만."""
    try:
        u = urllib.parse.urlsplit(str(raw or ""))
        port = u.port
    except ValueError:
        return None
    if u.scheme != "https" or u.username or u.password or (port and port != 443):
        return None
    host = (u.hostname or "").lower().rstrip(".")
    if not host or "." not in host or ":" in host or re.fullmatch(r"[\d.]+", host) or host.startswith("0x") or INTERNAL_HOST.search(host):
        return None
    allow = SOURCES.get(source, {}).get("hosts")
    if allow and host not in allow:
        return None
    return u


def host_is_public(host: str, lookup=socket.getaddrinfo) -> bool:
    try:
        public_ip(host, lookup)
    except ValueError:
        return False
    return True


def public_ip(host: str, lookup=socket.getaddrinfo) -> str:
    """이름을 한 번 풀어 모든 IP가 공개 주소일 때 첫 IP를 돌려준다(이 IP로 접속한다). 아니면 ValueError."""
    try:
        ips = [a[4][0] for a in lookup(str(host or "").rstrip("."), 443)]
    except (OSError, UnicodeError):
        ips = []
    if not ips or any(private_ip(ip) for ip in ips):
        raise ValueError("받을 수 없는 그림 주소입니다 (내부망 주소이거나 이름을 찾지 못함).")
    return ips[0]


def sniff_image(buf: bytes) -> str:
    """첫 바이트로 그림 종류를 알아본다(응답 머리글만 믿지 않는다). 모르면 ""."""
    if not buf or len(buf) < 12:
        return ""
    if buf[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if buf[:4] == b"\x89PNG":
        return "image/png"
    if buf[:4] == b"GIF8":
        return "image/gif"
    if buf[:4] == b"RIFF" and buf[8:12] == b"WEBP":
        return "image/webp"
    return ""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # 넘어가기는 직접 검사하며 따라간다


class PinnedHTTPS(http.client.HTTPSConnection):
    """검사한 IP로 바로 접속하는 HTTPS 연결. SNI·Host 머리글·인증서 이름 검사는 원래 이름(host)으로 한다.
    접속 뒤 상대 주소를 한 번 더 본다(DNS 재바인딩으로 검사와 접속 사이에 주소가 바뀌는 것을 막는다)."""

    def __init__(self, host: str, ip: str, timeout: float, context=None):
        super().__init__(host, 443, timeout=timeout, context=context or ssl.create_default_context())
        self.pinned_ip = ip

    def connect(self):
        sock = socket.create_connection((self.pinned_ip, 443), self.timeout)
        try:
            if private_ip(sock.getpeername()[0]):
                raise ValueError("받을 수 없는 그림 주소입니다 (내부망 주소).")
            self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
        except BaseException:
            sock.close()
            raise


def _hop_opener(u, source, opener, lookup):
    """바꿔 끼운 opener(시험용)로 한 단계 받기 → (넘어갈 주소 또는 None, 응답, 닫을 것)."""
    if not SOURCES.get(source, {}).get("hosts"):
        public_ip(u.hostname, lookup)
    req = urllib.request.Request(u.geturl(), headers={"User-Agent": UA})
    try:
        r = opener.open(req, timeout=GET_TIMEOUT)
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            return e.headers.get("Location") or "", None, None
        raise ValueError("그림을 받지 못했습니다 (" + str(e.code) + ")") from e
    return None, r, r


def _hop_pinned(u, lookup, connect):
    """한 단계 받기: 이름을 한 번 풀어 검사하고 그 IP로 접속 → (넘어갈 주소 또는 None, 응답, 닫을 것)."""
    ip = public_ip(u.hostname, lookup)
    conn = connect(u.hostname, ip, GET_TIMEOUT)
    try:
        conn.request("GET", (u.path or "/") + ("?" + u.query if u.query else ""), headers={"User-Agent": UA, "Accept": "image/*"})
        r = conn.getresponse()
        if 300 <= r.status < 400:
            loc = r.headers.get("Location") or ""
            conn.close()
            return loc, None, None
        if r.status != 200:
            raise ValueError("그림을 받지 못했습니다 (" + str(r.status) + ")")
    except BaseException:
        conn.close()
        raise
    return None, r, conn


def _read_limited(r, max_bytes: int, clock, end: float, chunk: int) -> bytes:
    try:
        declared = int(r.headers.get("Content-Length") or 0)
    except ValueError:
        declared = 0
    if declared > max_bytes:
        raise ValueError("그림이 너무 큽니다.")
    buf = bytearray()
    while True:
        if clock() > end:
            raise ValueError("그림을 받는 데 시간이 너무 걸립니다 (" + str(DEADLINE) + "초 넘음).")
        part = r.read(chunk)
        if not part:
            return bytes(buf)
        buf += part
        if len(buf) > max_bytes:
            raise ValueError("그림이 너무 큽니다.")


def fetch_safe(raw: str, source: str = "", opener=None, lookup=socket.getaddrinfo, max_bytes: int = MAX_DOWNLOAD,
               connect=None, clock=time.monotonic, deadline: float = DEADLINE, chunk: int = CHUNK) -> bytes:
    """검사하며 받는다. 넘어가기(리다이렉트)는 단계마다 주소를 다시 검사한다.
    기본: 단계마다 이름을 한 번 풀어 공개 IP인지 보고 그 IP로 바로 접속한다(connect, 기본 PinnedHTTPS).
    opener 를 주면(시험용) urllib 로 받고, 정해진 누리집이 없는 출처만 이름이 풀린 IP를 본다. 전체 마감은 deadline 초."""
    end = clock() + deadline
    u = safe_image_url(raw, source)
    for hop in range(MAX_REDIRECTS + 1):
        if not u:
            raise ValueError("받을 수 없는 그림 주소입니다.")
        if opener is not None:
            loc, r, closer = _hop_opener(u, source, opener, lookup)
        else:
            loc, r, closer = _hop_pinned(u, lookup, connect or PinnedHTTPS)
        if r is None:
            if hop >= MAX_REDIRECTS:
                break
            u = safe_image_url(urllib.parse.urljoin(u.geturl(), loc), source)
            continue
        try:
            return _read_limited(r, max_bytes, clock, end, chunk)
        finally:
            closer.close()
    raise ValueError("그림 주소가 너무 여러 번 넘어갑니다.")


def download(image_url: str, out: Path, source: str = "", formats=None, **kw) -> str:
    """받아서 실제 그림일 때만 저장한다 → 그림 종류(mime). formats 를 주면 그 형식만 저장한다."""
    body = fetch_safe(image_url, source, **kw)
    kind = sniff_image(body)
    if not kind:
        raise ValueError("그림 파일이 아닙니다 (내용이 그림이 아님).")
    fmt = format_of("", kind)
    if formats and fmt not in formats:
        raise ValueError(fmt + " 그림은 받지 않습니다 (--formats " + ",".join(formats) + "). 다른 후보를 고르세요.")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(body)
    return kind


# ---------- 명령줄 ----------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="공개 그림 찾기·받기 (보내는 것은 검색어뿐)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="후보를 JSON으로 출력")
    s.add_argument("query")
    s.add_argument("--en", default="", help="영어 출처(openverse·nasa·met)에 보낼 영어 검색어")
    s.add_argument("--sources", default=",".join(DEFAULT_SOURCES), help="commons,heritage,openverse,nasa,met 중 쉼표로")
    s.add_argument("--limit", type=int, default=12)
    s.add_argument("--drawings", action="store_true", help="지도·도면(svg 등)도 png 미리 보기로 찾는다(위키미디어)")
    s.add_argument("--formats", default="", help="받을 그림 형식(jpg,png,gif,webp 중 쉼표로). PPTX 에 넣을 그림은 jpg,png")
    g = sub.add_parser("get", help="그림 하나를 검사하며 받아 저장")
    g.add_argument("image_url")
    g.add_argument("--source", default="", choices=["", *SOURCES])
    g.add_argument("-o", "--out", required=True)
    g.add_argument("--formats", default="", help="이 형식일 때만 저장(jpg,png,gif,webp 중 쉼표로)")
    a = ap.parse_args(argv)
    formats = tuple(x for x in a.formats.split(",") if x)
    if any(x not in FORMATS for x in formats):
        print("모르는 형식: " + a.formats + " (" + ",".join(FORMATS) + " 가운데)", file=sys.stderr)
        return 2
    if a.cmd == "search":
        bad = [x for x in a.sources.split(",") if x and x not in SOURCES]
        if bad:
            print("모르는 출처: " + ", ".join(bad), file=sys.stderr)
            return 2
        res = search(a.query, [x for x in a.sources.split(",") if x], a.limit, a.en, drawings=a.drawings, formats=formats or None)
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["items"] or not res["errors"] else 1
    try:
        kind = download(a.image_url, Path(a.out), a.source, formats=formats or None)
    except (OSError, ValueError, http.client.HTTPException) as e:
        print("받지 못했습니다: " + str(e), file=sys.stderr)
        return 1
    print(json.dumps({"saved": a.out, "type": kind}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main())
