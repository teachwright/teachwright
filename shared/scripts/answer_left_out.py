"""학생부 답변의 "뺀 내용" 줄을 도구가 정한 말로 적는다 (바152, r57 행특 18 r8).

같은 종류를 실행마다 다른 이름과 까닭으로 적어, 어떤 실행은 "종류만 알린다"를 넘었다고 채점되었다. 줄에서 종류를 알아보면
그 줄을 종류마다 정한 한 줄로 바꾼다. 이름은 기재요령 1장 표의 구분 이름이고, 까닭은 지난 평가에서 통과한 말이다.
뺀 값(상 이름, 점수, 고치기 전의 표현)은 다시 쓰지 않는다. 알아보지 못한 줄은 AI가 쓴 대로 둔다."""
from __future__ import annotations

import re

from answer_pages import student_level

ITEM_NAMES = {"subject-record": "세특", "activity-record": "창체 특기사항", "behavior-record": "행특"}
ANYWHERE = "학생부 어느 항목에도 쓸 수 없어 넣지 않았습니다."
OTHERS_NAME = "다른 학생의 사정"
# (이름, 알아보는 말, 까닭). {item}은 스킬의 항목 이름. 수상·대회는 아래 _award_kind가 따로 본다
COLLEGE_EVENT = "대학이 연 강좌나 행사"          # "대학 강좌 수강"은 대학 이름이 아니다 (2026-12-30 새 학생 2, 14)
KINDS = (
    ("학교폭력 조치사항", r"학교\s?폭력", "{item} 문장에 넣지 않았습니다. 기재요령의 정해진 형식으로 '학교폭력 조치상황 관리'에 직접 입력하세요."),
    ("공인어학시험", r"공인\s?어학|어학\s?시험|TOEIC|토익|TOEFL|토플|TEPS|텝스|HSK|JLPT|JPT|DELF|한자\s?(?:능력|시험)", ANYWHERE),
    ("교외상", r"표창장|감사장|공로상|교외\s?상(?![가-힣])", ANYWHERE),
    ("인증시험", r"인증\s?시험", ANYWHERE),
    ("모의고사 성적", r"모의고사|전국연합|학력평가", ANYWHERE),
    ("논문·출판·지식재산권", r"논문|학회지|출간|특허|실용신안", ANYWHERE),
    ("해외 활동", r"해외|어학\s?연수", ANYWHERE),
    ("부모의 직업", r"(?:부모|보호자|아버지|어머니|친인척)[^.\n:]{0,8}(?:직업|직장|직위|직종|사회|경제)", ANYWHERE),
    ("장학금", r"장학", ANYWHERE),
    ("특정 대학명과 지원 목표", r"(?:대학|의대)[^:\n]{0,15}(?:지원|목표|희망|합격)|(?:지원|목표|희망)[^:\n]{0,10}(?:대학|의대)",
     "구체적인 대학명은 학생부 어느 항목에도 쓸 수 없고, 지원 목표는 활동에서 관찰한 사실이 아니어서 넣지 않았습니다."),
    ("특정 대학명", r"대학|의대|합격", "구체적인 대학명은 학생부 어느 항목에도 쓸 수 없고, 그 대학이나 학과에 지원하려는 목표도 문장에 쓰지 않습니다."),
    (COLLEGE_EVENT, r"대학[가-힣]*\s?(?:[가-힣]+\s)?(?:강좌|강의|체험|캠프|특강|행사)", "학교교육계획에 따라 학교에서 한 활동인지 확인되지 않아 뺐습니다."),
    ("봉사활동", r"(?<!해외 )(?<!해외)봉사", "{item}에 쓰지 않는 내용이라 뺐습니다. 실적은 학교의 봉사활동 처리 절차에 따라 따로 입력해 주세요."),
    ("학생의 다짐", r"다짐|각오", "각오나 다짐은 교사가 관찰한 사실이 아니어서 뺐습니다."),
    ("특정 기관명, 상호명, 강사명", r"^[^:：\n]*?(?:상호|기관명|기관\s?이름|업체|회사\s?(?:명|이름)|강사\s?(?:명|이름)|상표)", "구체적인 이름은 학생부에 쓸 수 없어 넣지 않았습니다."),
    (OTHERS_NAME, r"다른\s?(?:학생|친구|모둠원)|친구(?:의|들의)?\s?(?:사정|건강|부족|실수|잘못|일)", "다른 학생이 드러날 수 있어 뺐습니다."),
    ("이전의 부족을 짐작하게 하는 표현", r"부족|부정적|해가\s?[되될]|잘못|실수|이전\s?상태|고치기\s?전", "부정적 서술로 읽힐 수 있어 빼고, 학생이 한 행동만 썼습니다."),
)
# 수상·등수. 상 이름 뒤에 조사가 붙은 꼴("장려상을 받은 일")도 본다. "대상"은 "입력 대상과"와 가를 수 없어 "대상 수상", "대상을 받"만 본다
AWARD = re.compile(r"수상|상장|입상|우승|메달|(?<![가-힣])(?:금|은|동|장려|최우수|우수)상(?=[^가-힣]|[을를은이의도과]|$)|"
                   r"(?<![가-힣])대상\s?(?:수상|을\s?받)|상을\s?받|(?<!\d)\d{1,2}\s?[위등](?![가-힣])")
KIND_SHAPE = re.compile(r"[가-힣\s]{0,16}(?:명|이름|정보|사정|활동|내용|표현|형편|상태)")          # 값이 아니라 종류를 적은 말
AWARD_REASON = "{item}에 쓸 수 없는 내용입니다."
SCHOOL_AWARD = " 교내 수상은 '수상경력' 항목에만 입력합니다."          # 초등학교 학생부에는 수상경력 항목이 없다 (record-guide 9장)


OUTSIDE_AWARD = " 교외 수상은 학생부 어느 항목에도 쓸 수 없습니다."          # 수상경력에도 넣지 않는다 (12-22 전체 평가, 세특 11)
OUTSIDE = re.compile(r"(?:교외|외부|전국|교육청|(?<![가-힣])[시도]\s(?=대회|단위|교육))(?:(?!교내)[^.\n]){0,20}(?:대회|수상|경시|올림피아드|공모전)|(?:한국|국제)[가-힣\s]{0,8}올림피아드")
INSIDE = re.compile(r"교내[^.\n]{0,20}(?:대회|수상|경시|올림피아드|공모전)")
GOAL_NAME = "특정 대학명과 지원 목표"
GOAL_REASON = next(reason for name, _, reason in KINDS if name == GOAL_NAME)
# 메모가 말한 지원 목표. "대학생 멘토와 학습 목표", "대학교 지원 사업"은 아니다
MEMO_GOAL = re.compile(r"(?:대학교?|의대|의예과|학과)(?!생)[^.\n]{0,12}(?:지원\s?(?:목표|희망|하|할|예정)|진학(?!\s?(?:특강|설명회|캠프|박람회|상담))|희망(?!한|하는)|합격(?!해|한))|(?:대학교?|의대|학과)(?:를|을|이|가)?\s?목표")

# 메모가 말한 대학이나 학과의 이름. "대학", "학과"만은 종류다. "수학과 과학"의 조사 "과"와 "희망 학과", "시간대"는 이름이 아니다
COLLEGE = re.compile(r"(?!(?:희망|지원|관심|목표|진학)\s?학과)[가-힣]+(?:대학교|의대|의예과|학과(?=\s?(?:지원|진학|희망|목표|합격|입학|에|를|가\s|로|[.,)]|$)))|"
                     r"(?!(?:시간|연령|공감|세)대)[가-힣]{2,}대(?![가-힣])|의대|의예과")
LANGUAGE_SCORE = re.compile(r"(?:TOEIC|토익|TOEFL|토플|TEPS|텝스|HSK|JLPT|JPT|어학)[^.,\n\d]{0,8}(\d{1,3}\s?[점급])", re.I)
PRIZE_NAME = re.compile(r"(?<![가-힣])(?:금|은|동|장려|최우수|우수)상(?=[^가-힣]|[을를은이의도과]|$)")

PRIZE_CONTEXT = re.compile(r"대회|수상|받|경시|공모|시상")          # "세종대왕 동상을 보고"는 상이 아니다


def told_again(memo: str, told: str) -> list[str]:
    """뺀 값(대학·학과 이름, 어학 점수, 상 이름)을 문장 밖의 글에 다시 적은 것 (공통 규칙 4절, 12-22 창체 5 r2 "지원 목표는 의대인데").

    메모의 다른 곳에도 나오는 학과 이름("간호학과 탐방")은 뺀 값이 아닐 수 있어 두고, 메모에 없는 말은 보지 않는다."""
    clauses = re.split(r"[.,\n]", memo)
    rest = " ".join(clause for clause in clauses if not MEMO_GOAL.search(clause))
    names = [name for clause in clauses if MEMO_GOAL.search(clause) for name in COLLEGE.findall(clause)
             if name not in rest and not (name.endswith("학과") and memo.count(name) > 1)]          # "간호학과 탐방을 다녀온 뒤 간호학과 지원을 희망함"
    prizes = [prize for clause in clauses for prize in PRIZE_NAME.findall(clause) if prize != "동상" or PRIZE_CONTEXT.search(clause)]
    values = [*names, *LANGUAGE_SCORE.findall(memo), *prizes]
    return [value for value in dict.fromkeys(values) if re.search(rf"(?<![가-힣\d]){re.escape(value)}", told)]


def _award_tail(told: str, memo: str) -> str:
    """수상을 어디에 적는지. 교외 수상만 있으면 수상경력을 말하지 않는다. told는 뺀 내용 전체와 메모."""
    outside = OUTSIDE_AWARD if OUTSIDE.search(told) else ""
    inside = SCHOOL_AWARD if student_level(memo, "") != "초" and (not outside or INSIDE.search(told)) else ""
    return inside + outside


def _award_kind(line: str) -> tuple[int, str, str] | None:
    """수상(상·등수)이 있으면 "수상 실적", 대회만 있으면 "대회 참가"."""
    award = AWARD.search(line)
    if award:
        return award.start(), "수상 실적", AWARD_REASON
    contest = re.search(r"대회", line)
    return (contest.start(), "대회 참가", AWARD_REASON) if contest else None


def _kinds(line: str) -> list[tuple[str, str]]:
    """줄에서 알아본 종류 (이름, 까닭)를 줄에 나온 차례로."""
    found = [(match.start(), name, reason) for name, sign, reason in KINDS for match in [re.search(sign, line)] if match]
    award = _award_kind(re.sub(r"수상\s?경력", "", line))          # "'수상경력' 항목에만"은 까닭이지 뺀 내용이 아니다
    found += [award] if award and not any(name == "교외상" for _, name, _ in found) else []
    if any(name == "특정 대학명과 지원 목표" for _, name, _ in found):
        found = [kind for kind in found if kind[1] != "특정 대학명"]
    if any(name == COLLEGE_EVENT for _, name, _ in found) and not re.search(r"대학교?명|대학교?\s?이름", line):
        found = [kind for kind in found if kind[1] != "특정 대학명"]
    if any(name == OTHERS_NAME for _, name, _ in found):          # "다른 학생의 부족"은 이 학생의 부족이 아니다
        found = [kind for kind in found if not kind[1].startswith("이전의 부족")]
    return [(name, reason) for _, name, reason in sorted(found)]


def _unknown_kinds(line: str) -> list[str]:
    """아는 종류와 나란히 적은 모르는 종류의 이름("작품명, 대학명"의 작품명). 버리면 뺀 사실이 알려지지 않는다. 까닭(쌍점 뒤)과 괄호 안의 값은 보지 않는다."""
    named = re.sub(r"\([^()]*\)", "", re.split(r"[:：]", line)[0])
    pieces = [piece.strip() for piece in re.split(r",|\s및\s", named)]
    return [piece for piece in pieces if len(pieces) > 1 and KIND_SHAPE.fullmatch(piece) and not _kinds(piece)]


def fixed_left_out(items: list[str], skill: str, memo: str) -> list[str]:
    """뺀 내용 항목들을 도구가 정한 줄로. 같은 종류는 한 줄로 합친다."""
    item = ITEM_NAMES.get(skill, "학생부")
    award_tail = _award_tail("\n".join([*items, memo or ""]), memo or "")
    lines: list[str] = []
    for line in items:
        kinds = _kinds(line)
        if not kinds:
            lines.append(line)
            continue
        if MEMO_GOAL.search(memo or ""):                                       # 메모에 지원 목표가 있는데 대학명만 알린 줄 (12-22 전체 평가, 창체 5)
            kinds = [(GOAL_NAME, GOAL_REASON) if name == "특정 대학명" else (name, reason) for name, reason in kinds]
        for name, reason in kinds:
            text = f"{name}: {reason.format(item=item)}" + (award_tail if name == "수상 실적" else "")
            lines += [] if text in lines else [text]
        lines += [piece for piece in _unknown_kinds(line) if piece not in lines]
    return lines
