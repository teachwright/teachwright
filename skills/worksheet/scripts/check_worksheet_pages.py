"""한글 실측용 입력·출력을 준비한다. 쪽 수 실측은 옆의 PowerShell 도구로 한다."""

import argparse
import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path

import make_worksheet as worksheet
from make_worksheet_base import activity_flow


def prepare(output):
    output.mkdir(parents=True, exist_ok=True)
    fixtures = Path(__file__).with_name("fixtures") / "convert2"
    docs = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in fixtures.glob("*.json")}
    for kind in ("lines", "space"):
        doc = {"subject": "과학", "unit": "회귀 시험", "title": "자동 넘김과 쓰기 칸", "closing": "none",
               "theme": {"head": "rule"}, "activities": [{"title": "자동 넘김", "parts": [
                   {"kind": "lines", "count": 25}, {"kind": "space", "lines": 12},
                   {"kind": kind, "count": 2, "lines": 2}]}]}
        docs[f"자동넘김-{kind}"] = doc
        filled = deepcopy(doc)
        filled["activities"][0]["parts"][-1]["fill"] = True
        docs[f"자동넘김-{kind}-fill"] = filled
    docs["새부품"] = {"subject": "수학", "unit": "부품", "title": "편집 가능한 새 부품", "closing": "none",
        "theme": {"head": "rule"}, "activities": [{"title": "첫째 쪽", "parts": [
            {"kind": "text", "text": "**굵은 본문**과 __밑줄__ {{2/3}}"}, {"kind": "page_break"},
            {"kind": "thin_header", "title": "둘째 쪽 · 풀이"}, {"kind": "paste_box", "lines": 3},
            {"kind": "graph_paper", "cols": 20, "rows": 8}]}]}
    manifest = {}
    for name, doc in docs.items():
        spec = worksheet.build_spec(doc)
        worksheet.render_hwpx(spec, output / f"{name}.hwpx")
        digest = hashlib.sha256(json.dumps(spec, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
        manifest[name] = {"파일": f"{name}.hwpx", "예상쪽수": activity_flow(spec["blocks"])[0], "명세해시": digest}
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"실측 준비: {len(manifest)}개, 저장 위치: {output}")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="실측할 문서를 저장할 폴더")
    prepare(parser.parse_args().output)
