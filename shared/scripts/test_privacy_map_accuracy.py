"""privacy_map 정확도 기준선(2026-12-11, 로드맵 Q5): 누락(가려야 할 이름을 못 가림)과 오탐(이름이 아닌데 가림)을 센다.
시험 데이터 testdata/privacy_accuracy.json 은 지어낸 이름과 일반 문장뿐이다(build_privacy_cases.py 로 다시 만든다).
수치는 현재 수준의 고정이다: 나빠지면 실패하고, 좋아지면 상수를 낮추고 docs/research/privacy-accuracy.md 를 고친다."""
import json
from pathlib import Path

from privacy_map import load_roster, pseudonymize, scan

DATA = json.loads((Path(__file__).with_name("testdata") / "privacy_accuracy.json").read_text(encoding="utf-8"))
ROSTER = load_roster("\n".join(f"{name},{pseudo}" for name, pseudo in DATA["roster"]))

# 기준선(2026-12-11 첫 측정): 누락 7(줄임말 '이는→인' 4·'이를→일' 3), 오탐 24(같은 낱말 22, 낱말 안 2 = 한결같이·하늘다람쥐).
# 2026-12-11 개선 뒤: 짧은 조사는 뒤가 한글이 아니거나 조사일 때만, 흔한 낱말 이름 뒤 '같이'는 알림만,
# 줄임말 인·일은 받침 있는 이름 뒤 + 다음 글자가 한글이 아닐 때만 → 누락 0, 낱말 안 오탐 0. 같은 낱말 22는 구조상 그대로
MISSED_MAX, SILENT_MISSED_MAX = 0, 0
FALSE_PLAIN_MAX, FALSE_INSIDE_MAX, FALSE_COLLIDE_MAX = 0, 0, 22


def _missed():
    return [case for case in DATA["name_cases"] if case["token"] in pseudonymize(case["text"], ROSTER)]


def _false_positives(category):
    return [case for case in DATA["nonname_cases"] if case["category"] == category
            and pseudonymize(case["text"], ROSTER) != case["text"]]


def test_data_size_meets_plan():
    assert len(DATA["name_cases"]) >= 100 and len(DATA["nonname_cases"]) >= 100
    assert {case["form"] for case in DATA["name_cases"]} == {"full", "given", "spaced", "hard"}
    assert {case["category"] for case in DATA["nonname_cases"]} == {"plain", "collide", "inside"}


def test_templates_do_not_hide_extra_names():
    # 이름 칸을 뺀 나머지 글에 명단의 이름이 끼어 있으면 측정이 흐려진다
    for case in DATA["name_cases"]:
        rest = case["text"].replace(case["token"], "")
        assert not any(name in rest for name, _ in DATA["roster"]), case["text"]


def test_missed_rate_does_not_get_worse():
    assert len(_missed()) <= MISSED_MAX


def test_every_miss_is_flagged_for_the_teacher():
    silent = [case for case in _missed()
              if not any(hit["type"] == "unsure" for hit in scan(pseudonymize(case["text"], ROSTER), ROSTER))]
    assert len(silent) <= SILENT_MISSED_MAX


def test_false_positive_rate_does_not_get_worse():
    assert len(_false_positives("plain")) <= FALSE_PLAIN_MAX
    assert len(_false_positives("inside")) <= FALSE_INSIDE_MAX
    assert len(_false_positives("collide")) <= FALSE_COLLIDE_MAX


def test_names_outside_the_roster_are_not_found():
    # 명단에 없는 이름은 이 도구가 찾지 못한다(문서에 적힌 한계). 달라지면 문서와 함께 바꾼다
    changed = [case for case in DATA["outside_cases"] if pseudonymize(case["text"], ROSTER) != case["text"]]
    assert not changed
