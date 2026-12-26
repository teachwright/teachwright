"""검산 본보기. 지시 파일 옆에 "검산.py"로 두고 함수를 문항에 맞게 새로 쓴다. 쓰는 법은 references/verify.md.

    python scripts/make_exam.py 작업폴더/지시.json 작업폴더/결과 --verify 작업폴더/검산.py

ITEMS는 이 본보기가 맞는 문항(지시.json의 items)을 보여 주려고 둔 것이다. 실제 검산 파일에는 문항을 옮겨 적지 않는다.
값은 모두 지어낸 가상 자료다.
"""

import re
import sys

from exam_verify import check, graph_values, num, table_values

ITEMS = [
    {"type": "combo_table", "points": 30, "stem": "표는 저항 A와 B에 걸리는 전압을 바꾸며 전류의 세기를 잰 가상 실험의 결과이다. 이에 대한 설명으로 옳은 것만을 <보기>에서 있는 대로 고른 것은?",
     "table": {"head": ["저항", "2 V", "4 V", "6 V"], "rows": [["A", "0.1 A", "0.2 A", "0.3 A"], ["B", "0.2 A", "0.4 A", "0.6 A"]]},
     "bogi": ["A의 저항은 20 Ω이다.", "같은 전압에서 전류의 세기는 A가 B의 2배이다.", "저항은 전류의 흐름을 방해하는 정도를 나타낸다."],
     "choices": ["ㄱ", "ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ", "ㄱ, ㄴ, ㄷ"], "answer": 3,
     "verdicts": {"ㄱ": "맞음: 전압을 전류로 나누면 2 V ÷ 0.1 A = 20 Ω이다", "ㄴ": "틀림: 같은 전압에서 A의 전류는 B의 절반이다", "ㄷ": "맞음: 저항의 뜻이다"}},
    {"type": "short_table", "points": 30, "stem": "그래프는 가상 도시의 인구를 나타낸 것이다. 유소년 인구 100명에 대한 노년 인구의 비는 2015년에서 2025년 사이에 얼마나 커졌는가?",
     "graph": {"kind": "막대", "x": {"name": "연도", "items": ["2015년", "2025년"]}, "y": {"name": "인구", "unit": "만 명", "min": 0, "max": 50, "step": 10},
               "series": [{"name": "유소년", "values": [40, 30]}, {"name": "노년", "values": [20, 45]}]},
     "choices": ["50", "100", "150", "200", "300"], "answer": 2,
     "verdicts": ["오답: 2015년의 비이다", "정답: 150 - 50 = 100이다", "오답: 2025년의 비이다", "오답: 50 + 150 = 200은 두 비를 더한 값이다", "오답: 150 ÷ 50 × 100 = 300은 2025년의 비가 2015년의 몇 %인지이다"]},
    {"type": "short_table", "points": 40, "stem": "첫째항이 3이고 공차가 4인 등차수열의 첫째항부터 제n항까지의 합이 처음으로 200보다 커지는 자연수 n의 값은?",
     "facts": {"첫째항": 3, "공차": 4, "넘을 값": 200},
     "choices": ["7", "8", "9", "10", "11"], "answer": 4,
     "verdicts": ["오답: 합이 105이다", "오답: 합이 136이다", "오답: 합이 171이다", "정답: n(2n + 1)에 10을 넣으면 210이다", "오답: 10에서 이미 200을 넘는다"]},
]


def item1(item):
    """표만 읽는다. ㄱ은 세 전압에서 모두 20 Ω인지, ㄴ은 전압마다 두 전류를 견준다. ㄷ은 CONCEPTS에 있다."""
    rows = {name: {num(volt): num(ampere) for volt, ampere in cells.items()} for name, cells in table_values(item["table"]).items()}
    return {"ㄱ": all(volt / ampere == 20 for volt, ampere in rows["A"].items()),
            "ㄴ": all(rows["A"][volt] == 2 * rows["B"][volt] for volt in rows["A"])}


def item2(item):
    """그래프의 값은 graph 칸에서 그대로 읽는다."""
    people = graph_values(item["graph"])
    ratio = {year: 100 * people["노년"][year] / people["유소년"][year] for year in people["노년"]}
    return [num(choice) == ratio["2025년"] - ratio["2015년"] for choice in item["choices"]]


def item3(item):
    """해설은 합의 공식을 쓰므로, 여기서는 항을 하나씩 더해 구한다."""
    facts = item["facts"]
    if [int(one) for one in re.findall(r"\d+", item["stem"])] != list(facts.values()):
        raise ValueError("문두의 수와 facts의 수가 다름")          # 학생이 보는 수로 계산해야 한다
    count, total, term = 0, 0, facts["첫째항"]
    while total <= facts["넘을 값"]:
        count, total, term = count + 1, total + term, term + facts["공차"]
    return [num(choice) == count for choice in item["choices"]]


MODELS = {1: item1, 2: item2, 3: item3}
CONCEPTS = {1: {"ㄷ": (True, "저항의 정의이다")}}          # 계산으로 정할 수 없는 판정만. 까닭을 함께 적는다

if __name__ == "__main__":
    sys.exit(check(MODELS, CONCEPTS))
