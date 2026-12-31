"""바140 (r53 11사례×10, 세특 1): 고치기 전의 잘못을 드러내는 말.

도구가 "고침"을 어색한 말로만 막고 "한자어 동사 + 함"으로 바꾸라 해서, AI가 "잘못된 곳을 찾아 수정함"으로 바꾸어 통과했다.
공통 규칙 3장 "고친 일": 풀이·계산·답의 잘못을 고친 일은 '수정함', '보완함'으로 바꿔도 틀렸었다는 뜻이 남는다.
글·설계·발표 자료를 의견에 따라 다듬은 일은 '수정함'으로 쓸 수 있다."""
import pytest

from record_lint import lint


def prior(text: str) -> list[dict]:
    return [issue for issue in lint(text) if issue["code"] == "negative" and issue.get("kind") == "고치기 전의 잘못"]


def style_words(text: str) -> list[str]:
    return [issue["word"] for issue in lint(text) if issue["code"] == "style"]


R53_FINALS = (
    "검산하면서 자기 풀이의 잘못된 곳을 찾아 수정함.",
    "검산하면서 자기 풀이의 잘못된 곳을 찾아 스스로 수정함.",
    "정한 순서에 따라 풀이한 뒤 검산하면서 자기 풀이의 잘못된 곳을 찾아 수정함.",
    "검산하면서 자신의 풀이를 다시 살펴 잘못된 곳을 찾아 수정함.",
    "검산하며 자신의 풀이를 다시 살펴 고칠 곳을 찾아 바로잡음.",
)


def test_r53_sentences_that_passed_are_now_blocked_as_prior_error():
    for sentence in R53_FINALS:
        assert prior(sentence), sentence


def test_error_words_are_blocked_whatever_the_fix_verb():
    for sentence in ("검산 과정에서 틀린 부분을 찾아 다시 풀이함.", "풀이의 오류를 발견하여 정정함.", "계산 실수를 줄이기 위해 단계를 나누어 적음.",
                     "오답의 원인을 분석하여 정리함.", "검산하며 풀이의 단계를 수정함.", "검산한 뒤 답을 고쳐 제출함.",
                     "친구 풀이의 오류를 찾아 설명함.", "실험 결과를 다시 확인하여 잘못된 값을 바로잡음."):
        assert prior(sentence), sentence


def test_message_leads_to_an_action_not_a_synonym():
    issue = prior("검산하면서 자기 풀이의 잘못된 곳을 찾아 수정함.")[0]
    assert "수정함" in issue["message"] and "점검" in issue["message"] and "확인" in issue["message"]


def test_goch_im_is_not_told_to_become_a_sino_korean_verb_when_it_hides_an_error():
    """"고침"을 '한자어 동사 + 함'으로 바꾸라고 하면 "수정함"이 된다. 잘못을 고친 문장에서는 그 알림을 내지 않는다."""
    assert prior("검산하면서 자기 풀이의 잘못된 곳을 찾아 고침.")
    assert "고침" not in style_words("검산하면서 자기 풀이의 잘못된 곳을 찾아 고침.")
    lone = [issue for issue in lint("광합성 실험에서 변인 통제표를 고쳐 발표함.") if issue["code"] == "style"]
    assert lone and "발표 자료" in lone[0]["message"] and "점검" in lone[0]["message"]


def test_good_and_outside_material_sentences_pass():
    for sentence in ("검산 과정에서 풀이 단계를 점검하여 나눗셈 결과를 확인함.", "검산하면서 자기 풀이를 단계별로 점검하여 결과를 확인함.",
                     "동료 의견을 받아 글의 결론을 수정함.", "피드백을 반영하여 보고서를 수정하고 보완함.",
                     "광합성 실험에서 변인 통제표를 스스로 수정하여 발표함.", "기사 속 잘못된 정보를 찾아 출처와 비교하여 판단함.",
                     "통계 자료의 오류를 분석하여 발표함.", "논리적 오류의 유형을 정리하여 사례를 들어 설명함.", "잘못 알려진 과학 상식을 조사하여 발표함.",
                     "실수의 범위에서 이차방정식의 근을 구함.", "두 실수를 수직선 위에 나타내어 크기를 비교함.", "측정값의 오차를 줄이기 위해 세 번 측정함.",
                     "수정란의 발생 과정을 관찰하여 기록함.", "헌법 수정 과정을 조사하여 발표함."):
        assert not prior(sentence), sentence


def test_same_meaning_words_are_blocked_too():
    """main r54: 낱말 하나만 막으면 같은 뜻의 다른 말로 바꾸어 통과한다."""
    from record_lint import lint
    for text in ("실험 보고서의 미흡한 부분을 보완함.", "자료 정리에서 누락된 값을 채워 넣음.", "광합성에 대한 오개념을 바로 세움.",
                 "발표 자료의 오타를 찾아 수정함.", "단위를 헷갈리지 않도록 표를 만들어 확인함.", "질량과 무게를 혼동한 부분을 점검함.",
                 "계산에서 빠뜨린 단계를 채움."):
        assert any(issue.get("kind") == "고치기 전의 잘못" for issue in lint(text)), text
    for text in ("기사 속 오개념을 찾아 친구들에게 설명함.", "흔히 알려진 통념의 오류를 자료로 따져 봄."):
        assert not any(issue.get("kind") == "고치기 전의 잘못" for issue in lint(text)), text


def test_errors_that_are_the_lesson_content_pass():
    """스킬 예문(record-subject-patterns.md, record-examples.md)과 '해결함' 속 '결함'은 막지 않는다 (지난 완성본 444줄 대조)."""
    from record_lint import lint
    for text in ("헷갈리기 쉬운 가나 글자를 카드로 만들어 매일 복습함.", "수업 후 오류 목록을 정리하며 스스로 해결 방법을 찾음.",
                 "친구의 코드에서 논리 오류를 찾아 원인을 설명함.", "기록 업무에서 실수를 줄이는 방법을 질문함.", "모둠원과 과제를 해결함."):
        assert not any(issue.get("kind") == "고치기 전의 잘못" for issue in lint(text)), text


def test_prohibited_topics_with_spacing_and_korean_spelling_are_blocked():
    """main r54: 띄어 쓴 꼴('방과 후 학교', '봉사 활동', '학교 폭력')과 한글 표기('토익', '엄마'), '1등 했다'도 같은 소재다."""
    from record_lint import lint
    for text in ("방과 후 학교 수업에서 코딩을 배움.", "지역 봉사 활동에 꾸준히 참여함.", "학교 폭력 예방 캠페인을 기획함.", "토익 점수를 높이려고 단어를 외움.",
                 "엄마와 함께 박물관을 찾아 유물을 관찰함.", "교내 글짓기에서 1등 하여 발표함.", "영재 교육 프로그램에서 실험을 설계함."):
        assert any(issue["code"] == "prohibited" for issue in lint(text)), text
    for text in ("방과 후에 남아 실험 결과를 정리함.", "엄마 닭과 병아리의 행동을 관찰하여 기록함."):
        assert not any(issue["code"] == "prohibited" for issue in lint(text)), text


def test_review_cases_r54():
    """코드 검토: '고쳤음'도 고친 말이고, 바깥 자료의 잘못을 바로잡는 활동·문법 오류는 배우는 내용이다."""
    from record_lint import lint
    assert any(issue.get("kind") == "고치기 전의 잘못" for issue in lint("검산하며 풀이를 고쳤음."))
    for text in ("띄어쓰기 오류를 바로잡는 국어 활동에 참여함.", "문법 오류가 있는 문장을 찾아 까닭을 설명함.", "소설 속 인물의 잘못된 선택을 분석함."):
        assert not any(issue.get("kind") == "고치기 전의 잘못" for issue in lint(text)), text


def test_lesson_content_is_not_blocked_r55():
    """r54 목록 5번: 교과 내용 헛막음. 같은 낱말이 학생의 일로 쓰이면 그대로 막는다."""
    from record_lint import lint
    for text in ("세계 대공황이 각국 경제에 준 영향을 조사함.", "사교육비 통계를 그래프로 나타내 지역별 차이를 설명함.", "올림픽 메달 수를 국가별로 비교하여 표로 정리함.",
                 "경기 부진이 고용에 미치는 영향을 분석함.", "조선이 서양 문물을 받아들였으나 근대화가 늦어진 원인을 분석함.",
                 "노동 환경이 개선되는 과정을 조사하여 발표함."):
        assert not lint(text), (text, lint(text))
    for text in ("공황 장애 진단을 받은 뒤에도 꾸준히 출석함.", "사교육으로 익힌 풀이를 발표함.", "수학 대회에서 메달을 받음.",
                 "학습이 부진하였으나 꾸준히 복습함.", "발표를 두려워했으나 끝까지 마침.", "태도가 개선됨."):
        assert lint(text), text


@pytest.mark.parametrize("text", ["사진을 찍어 재는 방법으로 바꾼 뒤 흔들림이 줄었다고 전함.", "어느 쪽을 쓸지 막혔다고 말한 뒤 군청 자료를 씀."])
def test_words_copied_from_the_memo_are_told_with_a_better_form(text):
    assert any("그대로 옮겨" in issue["message"] for issue in lint(text))


@pytest.mark.parametrize("text", ["흔들림이 줄어든 점을 설명함.", "안내문의 내용을 학급에 전함.", "평균을 냈다고 답함."])
def test_plain_record_endings_are_not_told(text):
    assert not any("그대로 옮겨" in issue["message"] for issue in lint(text))


@pytest.mark.parametrize("text", ["안내 방송을 맡아 운동장 대신 강당에 모인다고 전함.", "안내 방송에서 행사가 끝났다고 전함."])
def test_an_announcement_by_the_student_is_not_a_copied_memo(text):
    assert not any("그대로 옮겨" in issue["message"] for issue in lint(text))
