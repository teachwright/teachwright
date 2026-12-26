"""서답형(서술형)이 든 시험지에 늘 붙이는 선생님 확인 안내. 표준 라이브러리만 쓴다.

자료에 답이 드러나는 문항은 글자를 견주어서는 가를 수 없어(정리하는 문항과 겹침이 비슷하다) 도구가 막지 않고 선생님께 확인을 부탁한다.
정답·채점 기준 파일과 도구 응답에만 넣고 문제지에는 넣지 않는다. 원격 MCP(packages/mcp-remote/src/hwpx/exam.ts)의 문장도 이와 같아야 한다.
"""

from __future__ import annotations

NOTICE_END = "자료에 답이 드러나지 않는지 선생님이 확인해 주세요."
UNNUMBERED = f"서술형 문항은 {NOTICE_END}"          # 서답형이 있는데 번호를 읽지 못할 때


def written_notice(numbers: list[int], name: str = "서답형") -> str:
    """numbers는 시험지에 찍힌 서답형 번호. name은 번호 앞의 말이고, 선택형에 이어 번호를 매긴 양식이면 빈 글이다. 서답형이 없으면 빈 글."""
    if not numbers:
        return ""
    listed = ", ".join(map(str, numbers))
    return f"{f'{name} ' if name else '서답형 문항인 '}{listed}번은 {NOTICE_END}"
