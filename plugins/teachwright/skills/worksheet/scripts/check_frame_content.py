"""학습지 '틀 내용 JSON' 검사기 (표준 라이브러리만).

틀 규격(assets/templates/schemas.json)에서 필수 칸·종류·개수·글자 수·한 줄 쓰기·허용 값·여분 칸 금지를 본다.
쪽 넘침은 보지 않는다. 넘침은 생성기가 만든 뒤 알림으로 확인한다.

    python check_frame_content.py --frame f03 내용.json [--variant v9]

어긋난 곳이 없으면 종료 코드 0, 있으면 1(어긋난 곳을 한 줄씩 출력), 사용법·자료 오류는 2.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Callable

import frame_assets

MAX_ERRORS = 12
TYPE_NAMES = {"object": "묶음", "array": "목록", "string": "글", "integer": "정수", "number": "수",
              "boolean": "참·거짓", "null": "빈 값"}


class SchemaError(Exception):
    """규격 자체를 풀 수 없을 때(참조 누락·잘못된 모양). 내용 오류가 아니라 준비 오류다."""


def _type_of(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer()):
        return "integer"
    return {float: "number", str: "string", list: "array", dict: "object"}.get(type(value), "object")


def _is_type(value, name: str) -> bool:
    kind = _type_of(value)
    return kind in ("integer", "number") if name == "number" else kind == name


def _where(path: str) -> str:
    return path or "처음"


def _same(a, b) -> bool:
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


class _Walker:
    def __init__(self, load_ref: Callable[[str], dict | None]):
        self.load_ref = load_ref
        self.errors: list[str] = []

    def inherited(self, schema: dict, key: str) -> bool:
        """allOf 로 물려받은 속성은 여분 칸으로 치지 않는다."""
        for part in schema.get("allOf", []):
            target = self.load_ref(part["$ref"]) if isinstance(part, dict) and part.get("$ref") else part
            if isinstance(target, dict) and key in target.get("properties", {}):
                return True
        return False

    def passes(self, schema, value, path: str) -> bool:
        probe = _Walker(self.load_ref)
        probe.walk(schema, value, path)
        return not probe.errors

    def walk(self, schema, value, path: str) -> None:
        if len(self.errors) >= MAX_ERRORS:
            return
        if not isinstance(schema, dict):
            raise SchemaError("규격의 모양이 맞지 않습니다.")
        if schema.get("$ref"):
            target = self.load_ref(schema["$ref"])
            if not target:
                raise SchemaError(f"규격 참조를 풀지 못했습니다: {schema['$ref']}")
            self.walk(target, value, path)
        for part in schema.get("allOf", []):
            self.walk(part, value, path)
        self._choices(schema, value, path)
        if "type" in schema:
            types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
            if not any(_is_type(value, name) for name in types):
                wanted = "·".join(TYPE_NAMES.get(name, name) for name in types)
                self.errors.append(f"{_where(path)}: {wanted}이어야 하는데 {TYPE_NAMES[_type_of(value)]}입니다.")
                return
        if isinstance(value, str):
            self._string(schema, value, path)
        elif isinstance(value, list):
            self._array(schema, value, path)
        elif isinstance(value, dict):
            self._object(schema, value, path)
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            self._number(schema, value, path)

    def _choices(self, schema: dict, value, path: str) -> None:
        if "anyOf" in schema and not any(self.passes(s, value, path) for s in schema["anyOf"]):
            self.errors.append(f"{_where(path)}: 허용된 모양 중 어느 것과도 맞지 않습니다.")
        if "oneOf" in schema and sum(self.passes(s, value, path) for s in schema["oneOf"]) != 1:
            self.errors.append(f"{_where(path)}: 허용된 모양 중 정확히 하나와 맞아야 합니다.")
        if "const" in schema and not _same(schema["const"], value):
            self.errors.append(f"{_where(path)}: 값은 {json.dumps(schema['const'], ensure_ascii=False)} 이어야 합니다.")
        if "enum" in schema and not any(_same(item, value) for item in schema["enum"]):
            allowed = ", ".join(str(item) for item in schema["enum"])
            self.errors.append(f"{_where(path)}: 허용된 값({allowed})이 아닙니다.")

    def _string(self, schema: dict, value: str, path: str) -> None:
        low, high = schema.get("minLength"), schema.get("maxLength")
        if low is not None and len(value) < low:
            self.errors.append(f"{_where(path)}: 글이 너무 짧습니다({low}자 이상).")
        if high is not None and len(value) > high:
            self.errors.append(f"{_where(path)}: 글이 너무 깁니다({high}자 이하, 지금 {len(value)}자).")
        if schema.get("pattern") and not re.search(schema["pattern"], value):
            self.errors.append(f"{_where(path)}: 줄바꿈·탭 없이 한 줄로 써야 합니다.")

    def _number(self, schema: dict, value, path: str) -> None:
        low, high = schema.get("minimum"), schema.get("maximum")
        if low is not None and value < low:
            self.errors.append(f"{_where(path)}: {low} 이상이어야 합니다(지금 {value}).")
        if high is not None and value > high:
            self.errors.append(f"{_where(path)}: {high} 이하여야 합니다(지금 {value}).")

    def _array(self, schema: dict, value: list, path: str) -> None:
        low, high = schema.get("minItems"), schema.get("maxItems")
        if low is not None and len(value) < low:
            self.errors.append(f"{_where(path)}: 항목이 {low}개 이상이어야 합니다(지금 {len(value)}개).")
        if high is not None and len(value) > high:
            self.errors.append(f"{_where(path)}: 항목이 {high}개 이하여야 합니다(지금 {len(value)}개).")
        items, extra = schema.get("items"), schema.get("additionalItems")
        for index, item in enumerate(value):
            at = f"{path}[{index}]"
            if isinstance(items, dict):
                self.walk(items, item, at)
            elif isinstance(items, list) and index < len(items):      # 튜플: 자리마다 다른 규칙
                self.walk(items[index], item, at)
            elif isinstance(items, list) and extra is False:
                self.errors.append(f"{at}: 규격보다 항목이 많습니다.")
            elif isinstance(items, list) and isinstance(extra, dict):
                self.walk(extra, item, at)

    def _object(self, schema: dict, value: dict, path: str) -> None:
        props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        for key in schema.get("required", []):
            if key not in value:
                self.errors.append(f"{path + '.' + key if path else key}: 꼭 있어야 하는 칸이 없습니다.")
        if schema.get("maxProperties") is not None and len(value) > schema["maxProperties"]:
            self.errors.append(f"{_where(path)}: 칸이 {schema['maxProperties']}개 이하여야 합니다.")
        extra = schema.get("additionalProperties")
        for key, item in value.items():
            at = f"{path}.{key}" if path else key
            if "propertyNames" in schema:
                self.walk(schema["propertyNames"], key, f"{path}{{{key}}}")
            if key in props:
                self.walk(props[key], item, at)
            elif isinstance(extra, dict):
                self.walk(extra, item, at)
            elif extra is False and not self.inherited(schema, key):
                self.errors.append(f"{at}: 규격에 없는 칸입니다.")


def check(schema: dict, value, load_ref: Callable[[str], dict | None] | None = None) -> list[str]:
    """어긋난 곳 목록(한국어, 많아도 12개). 비어 있으면 통과."""
    walker = _Walker(load_ref or (lambda name: None))
    walker.walk(schema, value, "")
    return list(dict.fromkeys(walker.errors))[:MAX_ERRORS]


def check_frame(frame_id: str, content, variant_id: str | None = None) -> list[str]:
    """틀 규격(변주의 분량 한도 포함)으로 내용을 검사한다."""
    return check(frame_assets.schema(frame_id, variant_id), content, frame_assets.load_ref)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="틀 내용 JSON 이 규격에 맞는지 검사합니다.")
    parser.add_argument("content", help="내용 JSON 파일")
    parser.add_argument("--frame", required=True, help="틀 번호(f01~f25)나 한글 이름")
    parser.add_argument("--variant", help="변주 번호(v1~v17). 큰 글씨처럼 분량 한도가 있는 변주면 그 한도로 검사")
    parser.add_argument("--design", help="디자인 번호. 4세대 디자인(g0001~)이면 그 디자인들의 분량 한도로 검사")
    args = parser.parse_args(argv)
    import template_names               # 한글 이름(예: "빈칸 채움형", "신문 · 낫표")도 받는다
    try:
        args.frame = template_names.resolve("frame", args.frame)
        args.variant = template_names.resolve("variant", args.variant)
        args.design = template_names.resolve("design", args.design)
    except template_names.NameChoiceError as error:
        sys.stderr.write(f"{error}\n")
        return 2
    if not args.variant and re.fullmatch(r"g\d{4}", args.design or ""):
        args.variant = "g"          # frames.json tighten 의 "틀|g"
    try:
        content = json.loads(Path(args.content).read_text(encoding="utf-8-sig"))
        errors = check_frame(args.frame, content, args.variant)
    except (OSError, ValueError, frame_assets.AssetError, SchemaError) as error:
        sys.stderr.write(f"검사하지 못했습니다: {error}\n")
        return 2
    for line in errors:
        sys.stdout.write(f"- {line}\n")
    sys.stdout.write(f"{args.frame}: 규격에 맞습니다.\n" if not errors else f"{args.frame}: 어긋난 곳 {len(errors)}곳\n")
    return 1 if errors else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
