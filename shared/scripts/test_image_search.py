"""image_search.py 시험: 네트워크 없이 응답 파싱, 라이선스 거르기, 표기 문구, 주소 안전 검사, 그림 확인을 본다.

응답은 실제 API 모양을 본뜬 가짜이고 글은 지어낸 것이다.
"""

import io
import json
import ssl
import tempfile
import unittest
import unittest.mock
import urllib.error
from email.message import Message
from pathlib import Path

import image_search as m

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16


def commons_page(idx, title, lic, width=1200, mime="image/jpeg", artist="Kim Lee", url=None):
    return {"pageid": 100 + idx, "index": idx, "title": "File:" + title, "imageinfo": [{
        "mime": mime, "width": width, "height": 800, "thumburl": url or "https://upload.wikimedia.org/x/" + title,
        "thumbwidth": 1600, "thumbheight": 1067, "descriptionurl": "https://commons.wikimedia.org/wiki/File:" + title,
        "extmetadata": {"LicenseShortName": {"value": lic}, "Artist": {"value": "<a href='#'>" + artist + "</a>"},
                        "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0"}}}]}


COMMONS = {"query": {"pages": {
    "a": commons_page(2, "Celadon_IMG_2081.jpg", "CC BY-SA 4.0"),
    "b": commons_page(1, "Vase.jpg", "Public domain", artist="Unknown author Unknown author"),
    "c": commons_page(3, "Small.jpg", "CC0", width=300),
    "d": commons_page(4, "NC.jpg", "CC BY-NC 2.0"),
    "e": commons_page(5, "Map.svg", "CC BY 4.0", mime="image/svg+xml", url="https://upload.wikimedia.org/x/Map.svg.png"),
}}}

OPENVERSE = {"results": [
    {"id": "o1", "title": "Moon", "url": "https://live.staticflickr.com/1/moon.jpg", "foreign_landing_url": "https://flickr.com/p/1",
     "license": "by", "license_version": "2.0", "creator": "Jane", "provider": "flickr", "width": 1024, "height": 768, "filetype": "jpg"},
    {"id": "o2", "title": "Nope", "url": "https://x.org/2.jpg", "license": "by-nc", "width": 1024},
    {"id": "o3", "title": "Mature", "url": "https://x.org/3.jpg", "license": "cc0", "mature": True},
    {"id": "o4", "title": "Gif", "url": "https://x.org/4.gif", "license": "cc0", "filetype": "gif"},
]}

NASA = {"collection": {"items": [
    {"data": [{"nasa_id": "PIA1", "title": "Saturn", "media_type": "image", "center": "JPL", "description": "Rings"}],
     "links": [{"rel": "preview", "href": "https://images-assets.nasa.gov/image/PIA1/thumb.jpg"},
               {"rel": "canonical", "href": "https://images-assets.nasa.gov/image/PIA1/orig.jpg", "width": 3000, "height": 2000}]},
    {"data": [{"nasa_id": "X2", "title": "Launch", "media_type": "image", "photographer": "Getty Images"}],
     "links": [{"rel": "preview", "href": "https://images-assets.nasa.gov/image/X2/t.jpg"}]},
    {"data": [{"nasa_id": "V3", "title": "Video", "media_type": "video"}], "links": []},
]}}

MET = [{"objectID": 1, "isPublicDomain": True, "primaryImageSmall": "https://images.metmuseum.org/a.jpg", "title": "Vase",
        "objectDate": "12th century", "culture": "Korea", "objectURL": "https://www.metmuseum.org/art/collection/search/1"},
       {"objectID": 2, "isPublicDomain": False, "primaryImageSmall": "https://images.metmuseum.org/b.jpg", "title": "Painting"}]

HERITAGE_LIST = ("<result><item><ccbaKdcd>11</ccbaKdcd><ccbaAsno>00680000</ccbaAsno><ccbaCtcd>11</ccbaCtcd>"
                 "<ccbaMnm1><![CDATA[청자 상감운학문 매병]]></ccbaMnm1></item><item><ccbaKdcd>x</ccbaKdcd></item></result>")
HERITAGE_IMG = ("<result><sn>1</sn><imageNuri>A</imageNuri><imageUrl>http://www.khs.go.kr/a.jpg</imageUrl><ccimDesc>정면</ccimDesc>"
                "<sn>2</sn><imageNuri>B</imageNuri><imageUrl>http://www.khs.go.kr/b.jpg</imageUrl>"
                "<sn>3</sn><imageNuri>A/F</imageNuri><imageUrl>http://www.khs.go.kr/c.jpg</imageUrl>"
                "<sn>4</sn><imageNuri>A</imageNuri><imageUrl>http://evil.example/d.jpg</imageUrl></result>")


class LicenseTest(unittest.TestCase):
    def test_allowed_and_refused(self):
        ok = {"CC0": "pd", "Public domain": "pd", "PDM": "pd", "CC BY 4.0": "by", "CC BY-SA 3.0": "by-sa", "by-sa": "by-sa",
              "cc-by-2.0": "by", "공공누리 제1유형": "kogl1", "KOGL Type 1": "kogl1"}
        for name, kind in ok.items():
            got = m.classify_license(name)
            self.assertTrue(got["ok"], name)
            self.assertEqual(got["kind"], kind, name)
        for name in ("CC BY-NC 4.0", "CC BY-ND 2.0", "cc-by-nc-sa", "Fair use", "GFDL", "공공누리 제2유형", "KOGL Type 3",
                     "All rights reserved", "", "Copyrighted"):
            self.assertFalse(m.classify_license(name)["ok"], name)
        self.assertTrue(m.classify_license("by-sa", "4.0")["share_alike"])
        self.assertEqual(m.classify_license("by", "2.0")["label"], "CC BY 2.0")

    def test_nuri_codes(self):
        self.assertTrue(m.nuri_ok("A"))
        self.assertTrue(m.nuri_ok("A/F"))
        for code in ("B", "A/B", "C", "", "E"):
            self.assertFalse(m.nuri_ok(code), code)


class ParseTest(unittest.TestCase):
    def test_commons(self):
        items = m.from_commons(COMMONS)
        self.assertEqual([i["title"] for i in items], ["Vase", "Celadon"], "순서·작은 그림·NC·svg 거르기, 제목 다듬기")
        vase, celadon = items
        self.assertEqual(vase["author"], "작가 미상")
        self.assertEqual(vase["credit"], "사진: 작가 미상 · 퍼블릭 도메인 · 위키미디어 공용")
        self.assertEqual(celadon["credit"], "사진: Kim Lee · CC BY-SA 4.0 · 위키미디어 공용")
        self.assertTrue(celadon["share_alike"])
        for key in ("title", "image_url", "license", "author", "page", "credit"):
            self.assertTrue(celadon[key], key)
        self.assertIn("Map", [i["title"] for i in m.from_commons(COMMONS, drawings=True)])

    def test_openverse_nasa_met(self):
        ov = m.from_openverse(OPENVERSE)
        self.assertEqual([i["id"] for i in ov], ["o1"])
        self.assertEqual(ov[0]["credit"], "사진: Jane · CC BY 2.0 · Flickr (Openverse)")
        nasa = m.from_nasa(NASA)
        self.assertEqual([i["id"] for i in nasa], ["PIA1"], "통신사 사진·영상은 뺀다")
        self.assertEqual(nasa[0]["image_url"], "https://images-assets.nasa.gov/image/PIA1/orig.jpg")
        self.assertEqual(nasa[0]["credit"], "사진: NASA/JPL · 퍼블릭 도메인 · NASA 그림 자료실")
        met = m.from_met(MET)
        self.assertEqual([i["id"] for i in met], ["1"])
        self.assertEqual(met[0]["author"], "Korea, 12th century")
        self.assertEqual(met[0]["license"], "CC0")

    def test_heritage(self):
        rows = m.parse_heritage_list(HERITAGE_LIST)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "청자 상감운학문 매병")
        items = m.from_heritage(HERITAGE_IMG, rows[0])
        self.assertEqual([i["image_url"] for i in items], ["https://www.khs.go.kr/a.jpg", "https://www.khs.go.kr/c.jpg"])
        self.assertEqual(items[0]["page"], "https://www.heritage.go.kr", "짧은 번호면 누리집 첫 쪽")
        long = m.from_heritage(HERITAGE_IMG, dict(rows[0], asno="1100680000"))
        self.assertIn("ccbaKdcd=11&ccbaAsno=00680000&ccbaCtcd=11", long[0]["page"])
        self.assertEqual(items[0]["credit"], "사진: 국가유산청 · 공공누리 제1유형 · 국가유산포털")

    def test_tidy(self):
        self.assertEqual(m.tidy_title("File:Gyeongbokgung_DSC01234.JPG"), "Gyeongbokgung")
        self.assertEqual(m.tidy_title("IMG_2081.jpg"), "IMG_2081.jpg", "다 걷어 내면 처음 글을 둔다")
        self.assertEqual(m.tidy_author("Li Li"), "Li Li", "짧은 이름은 자르지 않는다")
        self.assertEqual(m.tidy_author("Jane Doe, Jane Doe"), "Jane Doe")
        self.assertEqual(m.tidy_author("Anonymous"), "작가 미상")


class SearchTest(unittest.TestCase):
    def fake(self, sent):
        def fetch(url, accept):
            sent.append(url)
            if "commons" in url:
                return json.dumps(COMMONS)
            if "openverse" in url:
                return json.dumps(OPENVERSE)
            if "nasa" in url:
                return json.dumps(NASA)
            if "SearchKind" in url:
                return HERITAGE_LIST
            if "SearchImage" in url:
                return HERITAGE_IMG
            if "metmuseum" in url and "search" in url:
                return json.dumps({"objectIDs": [1, 2, "x"]})
            if "metmuseum" in url:
                return json.dumps(MET[0] if url.endswith("/1") else MET[1])
            raise OSError("없는 주소")
        return fetch

    def test_all_sources_mix_and_send_only_the_query(self):
        sent = []
        res = m.search("고려청자", list(m.SOURCES), limit=10, query_en="Goryeo celadon", fetch=self.fake(sent))
        self.assertEqual(res["errors"], [])
        self.assertEqual({i["source"] for i in res["items"]}, set(m.SOURCES))
        self.assertEqual(res["items"][0]["source"], "commons", "출처를 번갈아 섞는다")
        for url in sent:
            query = url.split("?", 1)[1] if "?" in url else ""
            self.assertNotRegex(query, r"user|school|teacher|name=")
        ko = [u for u in sent if "commons" in u or "SearchKind" in u]
        en = [u for u in sent if "openverse" in u or "nasa" in u or ("metmuseum" in u and "search?" in u)]
        self.assertTrue(all("%EA%B3%A0%EB%A0%A4" in u for u in ko), "우리말 출처에는 우리말")
        self.assertTrue(all("Goryeo" in u for u in en), "영어 출처에는 영어 검색어")

    def test_one_source_fails_others_still_return(self):
        def fetch(url, accept):
            if "openverse" in url:
                raise OSError("응답 503")
            return json.dumps(COMMONS)
        res = m.search("달", ["commons", "openverse"], fetch=fetch)
        self.assertEqual(len(res["items"]), 2)
        self.assertEqual(res["errors"][0]["source"], "openverse")
        self.assertEqual(m.search("  ", fetch=fetch), {"items": [], "errors": []})

    def test_dedupe_and_rank(self):
        a = {"source": "commons", "image_url": "https://u/1.jpg", "page": "https://commons.wikimedia.org/wiki/File:A.jpg", "kind": "by-sa", "w": 1600, "h": 1000}
        b = {"source": "openverse", "image_url": "https://u/2.jpg", "page": "http://commons.wikimedia.org/wiki/File:A.jpg?x=1", "kind": "pd", "w": 800, "h": 800}
        self.assertEqual(len(m.dedupe([a, b])), 1)
        c = dict(b, page="https://x/2")
        self.assertEqual(m.rank_for([c, a], 1600, 1000)[0], a, "칸 모양에 맞는 그림이 앞")


class SafetyTest(unittest.TestCase):
    def test_private_ip(self):
        for ip in ("10.0.0.1", "127.0.0.1", "192.168.1.1", "172.16.5.5", "169.254.1.1", "100.64.0.1", "0.0.0.0", "224.0.0.1",
                   "::1", "::", "fe80::1", "fc00::1", "::ffff:10.0.0.1", "64:ff9b::a00:1", "not-an-ip"):
            self.assertTrue(m.private_ip(ip), ip)
        for ip in ("8.8.8.8", "2001:4860:4860::8888", "::ffff:8.8.8.8"):
            self.assertFalse(m.private_ip(ip), ip)

    def test_safe_image_url(self):
        self.assertIsNotNone(m.safe_image_url("https://upload.wikimedia.org/a.jpg", "commons"))
        self.assertIsNotNone(m.safe_image_url("https://live.staticflickr.com/a.jpg", "openverse"))
        for url, src in (("http://upload.wikimedia.org/a.jpg", "commons"), ("https://evil.example/a.jpg", "commons"),
                         ("https://user:pw@upload.wikimedia.org/a.jpg", "commons"), ("https://upload.wikimedia.org:8443/a", "commons"),
                         ("https://127.0.0.1/a.jpg", ""), ("https://localhost./a.jpg", ""), ("https://printer.local/a", ""),
                         ("https://intranet/a", ""), ("https://0x7f000001/a", ""), ("https://[::1]/a", ""), ("ftp://x.org/a", "")):
            self.assertIsNone(m.safe_image_url(url, src), url)

    def test_host_is_public_uses_resolved_ips(self):
        self.assertFalse(m.host_is_public("x.org", lambda h, p: [(0, 0, 0, "", ("10.1.1.1", 443))]))
        self.assertTrue(m.host_is_public("x.org", lambda h, p: [(0, 0, 0, "", ("93.184.216.34", 443))]))

        def boom(h, p):
            raise OSError("이름 없음")
        self.assertFalse(m.host_is_public("x.org", boom))

    def test_sniff_image(self):
        self.assertEqual(m.sniff_image(PNG), "image/png")
        self.assertEqual(m.sniff_image(b"\xff\xd8\xff\xe0" + b"\x00" * 12), "image/jpeg")
        self.assertEqual(m.sniff_image(b"RIFF\x00\x00\x00\x00WEBPVP8 "), "image/webp")
        self.assertEqual(m.sniff_image(b"<html><body>not</body></html>"), "")


class FakeResponse(io.BytesIO):
    def __init__(self, body, length=None):
        super().__init__(body)
        self.headers = Message()
        if length is not None:
            self.headers["Content-Length"] = str(length)


class FakeOpener:
    def __init__(self, steps):
        self.steps, self.urls = list(steps), []

    def open(self, req, timeout=None):
        self.urls.append(req.full_url)
        step = self.steps.pop(0)
        if isinstance(step, tuple):
            hdrs = Message()
            hdrs["Location"] = step[1]
            raise urllib.error.HTTPError(req.full_url, step[0], "moved", hdrs, None)
        return step


class DownloadTest(unittest.TestCase):
    def test_saves_only_real_images(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "a.png"
            kind = m.download("https://upload.wikimedia.org/a.png", out, "commons", opener=FakeOpener([FakeResponse(PNG)]))
            self.assertEqual(kind, "image/png")
            self.assertEqual(out.read_bytes(), PNG)
            with self.assertRaisesRegex(ValueError, "그림 파일이 아닙니다"):
                m.download("https://upload.wikimedia.org/b.png", Path(d) / "b.png", "commons", opener=FakeOpener([FakeResponse(b"<html>" * 4)]))
            self.assertFalse((Path(d) / "b.png").exists())

    def test_redirects_are_checked_each_step(self):
        ok = FakeOpener([(302, "https://thumb.wikimedia.org/a.png"), FakeResponse(PNG)])
        self.assertEqual(m.fetch_safe("https://upload.wikimedia.org/a.png", "commons", opener=ok), PNG)
        bad = FakeOpener([(302, "https://evil.example/a.png")])
        with self.assertRaisesRegex(ValueError, "받을 수 없는"):
            m.fetch_safe("https://upload.wikimedia.org/a.png", "commons", opener=bad)
        loop = FakeOpener([(302, "https://upload.wikimedia.org/a.png")] * 5)
        with self.assertRaises(ValueError):
            m.fetch_safe("https://upload.wikimedia.org/a.png", "commons", opener=loop)
        self.assertLessEqual(len(loop.urls), m.MAX_REDIRECTS + 1)

    def test_size_limit_and_internal_hosts(self):
        with self.assertRaisesRegex(ValueError, "너무 큽니다"):
            m.fetch_safe("https://upload.wikimedia.org/a.png", "commons", opener=FakeOpener([FakeResponse(PNG * 10)]), max_bytes=50)
        with self.assertRaisesRegex(ValueError, "내부망"):
            m.fetch_safe("https://cdn.example.org/a.png", "openverse", opener=FakeOpener([FakeResponse(PNG)]),
                         lookup=lambda h, p: [(0, 0, 0, "", ("192.168.0.10", 443))])


class RobustSearchTest(unittest.TestCase):
    """출처 하나의 이상한 응답이 전체 검색을 멈추지 않는다."""

    def test_odd_responses_are_recorded_per_source(self):
        import http.client
        odd = {
            "list item is text": lambda: json.dumps({"results": ["x"]}),
            "incomplete read": lambda: (_ for _ in ()).throw(http.client.IncompleteRead(b"ab", 10)),
            "bad status line": lambda: (_ for _ in ()).throw(http.client.BadStatusLine("x")),
            "attribute": lambda: (_ for _ in ()).throw(AttributeError("x")),
        }
        for name, bad in odd.items():
            def fetch(url, accept, bad=bad):
                return bad() if "openverse" in url else json.dumps(COMMONS)
            res = m.search("달", ["commons", "openverse"], fetch=fetch)
            self.assertEqual(len(res["items"]), 2, name)
            self.assertEqual([e["source"] for e in res["errors"]], [] if name == "list item is text" else ["openverse"], name)

    def test_openverse_http_urls_are_dropped_in_search(self):
        data = {"results": [dict(OPENVERSE["results"][0], id="h", url="http://live.staticflickr.com/1/plain.jpg",
                                 foreign_landing_url="https://flickr.com/p/h")]}
        res = m.search("moon", ["openverse"], fetch=lambda url, accept: json.dumps(data))
        self.assertEqual(res["items"], [])

    def test_formats_option_drops_webp(self):
        data = {"results": [dict(OPENVERSE["results"][0], id="w", url="https://live.staticflickr.com/1/w.webp", filetype="webp",
                                 foreign_landing_url="https://flickr.com/p/w"), OPENVERSE["results"][0]]}
        fetch = lambda url, accept: json.dumps(data)  # noqa: E731
        both = m.search("moon", ["openverse"], fetch=fetch)
        self.assertEqual(sorted(i["format"] for i in both["items"]), ["jpg", "webp"])
        only = m.search("moon", ["openverse"], fetch=fetch, formats=("jpg", "png"))
        self.assertEqual([i["format"] for i in only["items"]], ["jpg"])

    def test_main_reports_http_exception_on_get(self):
        import http.client
        with unittest.mock.patch.object(m, "download", side_effect=http.client.IncompleteRead(b"", 5)), \
                unittest.mock.patch("sys.stderr", new_callable=io.StringIO):
            self.assertEqual(m.main(["get", "https://upload.wikimedia.org/a.png", "-o", "x.png"]), 1)

    def test_get_refuses_format_outside_formats(self):
        webp = b"RIFF\x00\x00\x00\x00WEBPVP8 " + b"\x00" * 8
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "webp"):
                m.download("https://upload.wikimedia.org/a.webp", Path(d) / "a.webp", "commons",
                           opener=FakeOpener([FakeResponse(webp)]), formats=("jpg", "png"))


class FakeConn:
    """가짜 HTTPS 연결: 누가 어느 IP로 붙었는지 적고, 정해 둔 응답을 돌려준다."""

    def __init__(self, log, answers):
        self.log, self.answers = log, answers

    def __call__(self, host, ip, timeout):
        self.log.append((host, ip))
        self.host = host
        return self

    def request(self, method, path, headers=None):
        self.path = path

    def getresponse(self):
        status, body, loc = self.answers.pop(0)
        r = FakeResponse(body)
        r.status = status
        if loc:
            r.headers["Location"] = loc
        return r

    def close(self):
        pass


class PinnedConnectTest(unittest.TestCase):
    """DNS 재바인딩: 검사한 IP로만 접속한다 (가짜 resolver·가짜 연결, 네트워크 없음)."""

    def test_connects_to_the_checked_ip_once_per_hop(self):
        calls = []

        def rebinding(host, port):           # 처음엔 공개 주소, 다음부터는 내부 주소를 돌려주는 이름 서버
            calls.append(host)
            return [(0, 0, 0, "", ("93.184.216.34" if len(calls) == 1 else "127.0.0.1", 443))]
        log = []
        body = m.fetch_safe("https://cdn.example.org/a.png", "openverse", lookup=rebinding, connect=FakeConn(log, [(200, PNG, None)]))
        self.assertEqual(body, PNG)
        self.assertEqual(log, [("cdn.example.org", "93.184.216.34")], "검사한 IP로, 이름은 원래 이름으로")
        self.assertEqual(calls, ["cdn.example.org"], "한 단계에 한 번만 이름을 푼다")

    def test_each_redirect_hop_is_resolved_checked_and_pinned(self):
        ips = {"a.example.org": "93.184.216.34", "b.example.org": "10.0.0.7"}
        lookup = lambda h, p: [(0, 0, 0, "", (ips[h], 443))]  # noqa: E731
        log = []
        conn = FakeConn(log, [(302, b"", "https://b.example.org/x.png")])
        with self.assertRaisesRegex(ValueError, "내부망"):
            m.fetch_safe("https://a.example.org/a.png", "openverse", lookup=lookup, connect=conn)
        self.assertEqual(log, [("a.example.org", "93.184.216.34")], "내부 주소로 넘어가는 단계는 접속하지 않는다")
        ips["b.example.org"] = "93.184.216.35"
        log.clear()
        conn = FakeConn(log, [(301, b"", "/next.png"), (302, b"", "https://b.example.org/x.png"), (200, PNG, None)])
        self.assertEqual(m.fetch_safe("https://a.example.org/a.png", "openverse", lookup=lookup, connect=conn), PNG)
        self.assertEqual(log, [("a.example.org", "93.184.216.34")] * 2 + [("b.example.org", "93.184.216.35")])

    def test_allowlisted_hosts_are_pinned_too(self):
        log = []
        with self.assertRaisesRegex(ValueError, "내부망"):
            m.fetch_safe("https://upload.wikimedia.org/a.png", "commons", lookup=lambda h, p: [(0, 0, 0, "", ("192.168.0.2", 443))],
                         connect=FakeConn(log, [(200, PNG, None)]))
        self.assertEqual(log, [])

    def test_pinned_https_uses_ip_for_socket_and_name_for_tls(self):
        seen = {}

        class Sock:
            def getpeername(self):
                return (seen["peer"], 443)

            def close(self):
                seen["closed"] = True

        def create_connection(addr, timeout=None):
            seen["addr"] = addr
            return Sock()

        class Ctx:
            # Python 3.11의 HTTPSConnection은 만들 때 이 값들을 읽는다
            verify_mode = ssl.CERT_REQUIRED
            check_hostname = True
            post_handshake_auth = None

            def wrap_socket(self, sock, server_hostname=None):
                seen["sni"] = server_hostname
                return sock
        for peer, ok in (("93.184.216.34", True), ("127.0.0.1", False)):
            seen["peer"] = peer
            conn = m.PinnedHTTPS("upload.wikimedia.org", "93.184.216.34", 5, context=Ctx())
            with unittest.mock.patch.object(m.socket, "create_connection", create_connection):
                if ok:
                    conn.connect()
                else:
                    with self.assertRaisesRegex(ValueError, "내부망"):
                        conn.connect()
            self.assertEqual(seen["addr"], ("93.184.216.34", 443))
            self.assertEqual(seen["sni"], "upload.wikimedia.org")
            self.assertEqual(conn.host, "upload.wikimedia.org", "Host 머리글·인증서 검사는 원래 이름")

    def test_total_deadline(self):
        t = iter(range(0, 1000, 40))
        slow = FakeResponse(PNG * 50)
        with self.assertRaisesRegex(ValueError, "시간"):
            m.fetch_safe("https://upload.wikimedia.org/a.png", "commons", opener=FakeOpener([slow]), clock=lambda: next(t), chunk=8)


class CliTest(unittest.TestCase):
    def test_unknown_source_is_usage_error(self):
        with unittest.mock.patch("sys.stderr", new_callable=io.StringIO):
            self.assertEqual(m.main(["search", "달", "--sources", "google"]), 2)


if __name__ == "__main__":
    unittest.main()
