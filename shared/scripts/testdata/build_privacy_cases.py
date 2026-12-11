# -*- coding: utf-8 -*-
"""가명화 정확도 시험 데이터(privacy_accuracy.json)를 다시 만든다: python build_privacy_cases.py
이름은 모두 지어낸 흔한 글자 조합이며 실존 인물·실제 학생 자료와 무관하다. 결과 JSON 을 그대로 저장소에 둔다."""
import json
from pathlib import Path

ROSTER = [("김하늘", "A"), ("이보람", "B"), ("박서윤", "C"), ("최도현", "D"), ("정민재", "E"), ("강시우", "F"),
          ("조은채", "G"), ("윤재하", "H"), ("장하준", "I"), ("임수정", "J"), ("한지안", "K"), ("오예린", "L"),
          ("서태오", "M"), ("신라온", "N"), ("권나래", "O"), ("황보도윤", "P"), ("남궁서진", "Q"), ("문채원", "R"),
          ("양시현", "S"), ("송이슬", "T"), ("홍다온", "U"), ("배한결", "V"), ("노바다", "W"), ("류가온", "X")]
COMPOUND = {"황보", "남궁"}


def given(name: str) -> str:
    return name[2:] if name[:2] in COMPOUND else name[1:]


def batchim(word: str) -> bool:
    code = ord(word[-1]) - 0xAC00
    return 0 <= code < 11172 and code % 28 != 0


def josa(word: str, with_final: str, without_final: str) -> str:
    return word + (with_final if batchim(word) else without_final)


FULL = [
    lambda n: f"{josa(n, '은', '는')} 모둠 활동에서 자료 조사를 맡았다.",
    lambda n: f"{josa(n, '이', '가')} 발표를 마친 뒤 질문에 답했다.",
    lambda n: f"담임 교사가 {josa(n, '을', '를')} 불러 진로 상담을 했다.",
    lambda n: f"{josa(n, '과', '와')} 짝이 되어 실험을 진행함.",
    lambda n: f"{n} 학생은 수업 태도가 성실함.",
    lambda n: f"발표자: {n}",
    lambda n: f"({n}, 2모둠) 제출 완료",
    lambda n: f"“{n}”라고 적힌 이름표를 붙였다.",
    lambda n: f"{n}님께 안내문을 전달함.",
]
GIVEN = [
    lambda g: f"{josa(g, '이', '가')} 실험 결과를 표로 정리함.",
    lambda g: f"{josa(g, '은', '는')} 질문을 자주 하며 수업에 참여함.",
    lambda g: f"{josa(g, '을', '를')} 칭찬해 주었다.",
    lambda g: f"{josa(g, '과', '와')} 모둠을 이루어 토의함.",
    lambda g: f"{g}에게 피드백을 줌.",
    lambda g: f"{g}의 발표 자료가 돋보임.",
    lambda g: f"{g}도 끝까지 과제를 제출함.",
    lambda g: f"{g}만 결과를 다르게 해석함.",
    lambda g: f"{josa(g, '아', '야')}, 이리 와서 확인해 보렴.",
    lambda g: f"{g}한테 물어보면 알 수 있음.",
    lambda g: f"{g}처럼 꾸준히 기록하면 좋음.",
    lambda g: f"{g}님이 도와줌.",
    lambda g: f"{g}랑 같은 모둠이 되었다.",
    lambda g: f"{g}(이)가 칠판 앞에 나감.",
]
HARD = [      # 줄임말·붙여 쓴 꼴: 받침 있는 이름의 '이는→인', '이를→일'
    lambda g: f"{g}인 발표를 먼저 했다.",
    lambda g: f"{g}일 도와 주었다.",
    lambda g: f"{g}이가요 정리했어요.",
]


def build() -> dict:
    names = []
    for i, (full, _) in enumerate(ROSTER):
        g = given(full)
        names.append({"text": FULL[i % len(FULL)](full), "token": full, "form": "full"})
        names.append({"text": FULL[(i + 4) % len(FULL)](full), "token": full, "form": "full"})
        for step in (0, 5, 9):
            names.append({"text": GIVEN[(i + step) % len(GIVEN)](g), "token": g, "form": "given"})
        if i % 4 == 0:
            names.append({"text": f"{full[0]} {g}{'은' if batchim(g) else '는'} 모둠장을 맡았다.", "token": f"{full[0]} {g}",
                          "form": "spaced"})
        if batchim(g) and i % 2 == 0:
            names.append({"text": HARD[(i // 2) % 2](g), "token": g, "form": "hard"})
        if i % 6 == 1:
            names.append({"text": HARD[2](g), "token": g, "form": "hard"})
    outside = [f"{n}{p} 발표를 맡았다." for n, p in (("표지안", "이"), ("나도겸", "이"), ("마세린", "이"), ("추하람", "이"),
                                                 ("피서아", "가"), ("방도율", "이"), ("탁이준", "이"), ("공유나", "가"))]
    outside += [f"{n}님께 안내문을 전달함." for n in ("표지안", "나도겸", "마세린", "추하람")]
    nonnames = []
    plain = ["김치를 담그는 과정을 조사함.", "이등변삼각형의 성질을 확인함.", "박수를 치며 격려함.", "최대공약수를 구하는 방법을 배움.",
             "정사각형의 넓이를 구함.", "강수량이 많은 지역을 찾음.", "조사 결과를 표로 정리함.", "윤리적 판단의 기준을 이야기함.",
             "장마철에는 습도가 높다.", "임진강 유역의 지형을 살핌.", "한글의 창제 원리를 설명함.", "오존층이 얇아지는 까닭을 조사함.",
             "서술형 문항에 답을 씀.", "신호등의 색을 관찰함.", "권리와 의무의 관계를 토의함.", "문학 작품의 갈래를 구분함.",
             "양서류와 파충류를 비교함.", "송편을 빚는 명절 풍습을 알아봄.", "홍수 피해를 줄이는 방법을 찾음.", "배추 모종을 심고 관찰함.",
             "노랑 물감과 파랑 물감을 섞음.", "류머티즘 같은 낱말은 낯설다.", "서울과 부산의 기온을 비교함.", "강원도 홍천에서 현장 체험을 함.",
             "한강 둔치에서 자전거를 탐.", "이천 쌀과 안성 배를 소개함.", "진주성과 수원 화성을 견학함.", "제주도 한라산의 화산 지형을 조사함.",
             "경주 불국사로 수학여행을 다녀옴.", "체육대회에서 이어달리기를 함.", "한마음 축제 준비 모임을 가짐.", "소풍 장소를 투표로 정함.",
             "독서 토론 대회에 참가함.", "과학의 날 행사에서 로켓을 날림.", "학부모 공개 수업 안내문을 보냄.", "졸업 앨범 사진을 찍음.",
             "광합성에 필요한 조건을 실험함.", "수증기가 물로 변하는 것을 응결이라 한다.", "삼각형의 내각의 합은 180도이다.",
             "신라와 백제의 문화를 비교함.", "조선 시대의 신분 제도를 정리함.", "민주주의의 원리를 토의함.", "한국 전쟁 이후의 사회 변화를 살핌.",
             "황사가 심한 날의 생활 수칙을 정함.", "남극과 북극의 환경을 비교함.", "3학년 2반 15번 학생의 과제 안내", "2026학년도 1학기 평가 계획",
             "정수와 유리수의 덧셈을 연습함.", "최소 공배수를 이용해 문제를 풂.", "양의 수와 음의 수를 구분함.", "전자 기기의 사용 시간을 줄임.",
             "문장 부호의 쓰임을 익힘.", "남쪽 지방은 겨울에도 따뜻하다.",
             "곱셈과 나눗셈의 관계를 설명함.", "온도계로 물의 온도를 측정함.", "식물의 뿌리와 줄기의 구실을 비교함.", "도서관에서 책을 빌려 독후감을 씀.",
             "급식 시간에 질서를 지킴.", "미술 시간에 수채화를 그림.", "음악 시간에 리코더를 연주함.", "방과 후 코딩 교실에 참여함.",
             "민요의 가락과 장단을 익힘.", "지구의 자전과 공전을 모형으로 설명함.", "분수의 크기를 비교함.", "시장에서 물건을 사고파는 역할극을 함.",
             "환경 보호 포스터를 그림.", "학급 회의에서 규칙을 정함."]
    for text in plain:
        nonnames.append({"text": text, "category": "plain"})
    # 명단 학생의 부르는 이름과 같은 흔한 낱말을 낱말 그대로 쓴 글: 명단만으로는 사람인지 낱말인지 가릴 수 없다
    collide = ["하늘이 맑아서 야외 수업을 함.", "하늘은 푸르고 구름은 하얗다.", "하늘을 올려다보며 별을 관찰함.", "보람을 느낀 순간을 글로 씀.",
               "보람은 노력한 만큼 따라온다.", "수정은 꽃가루가 암술머리에 붙는 일이다.", "수정이 끝난 꽃은 열매를 맺는다.",
               "이슬이 맺히는 아침을 관찰함.", "이슬은 밤에 식은 공기에서 생긴다.", "나래를 펴는 새의 모습을 그림.",
               "한결 나아진 글씨체를 칭찬함.", "한결은 변함없는 마음을 뜻한다.", "바다는 지구 표면의 대부분을 차지한다.",
               "바다를 보호하는 방법을 토의함.", "바다에서 소금을 얻는 과정을 배움.", "하늘과 땅 사이의 공간을 그림.",
               "수정을 마친 계획서를 제출함.", "보람이 있는 일을 찾아 봉사함.", "서쪽 하늘에 노을이 졌다고 썼다.",
               "이슬은 풀잎 끝에 맺힌 물방울이다.", "바다에 사는 생물을 조사함.", "한결 쉬워진 문제를 풀었다고 적음."]
    for text in collide:
        nonnames.append({"text": text, "category": "collide"})
    # 이름이 낱말 안에 들어 있는 꼴: 낱말 경계 규칙으로 바꾸지 않아야 한다
    inside = ["하늘색 물감으로 밑그림을 칠함.", "밤하늘의 별자리를 관찰함.", "보람찬 하루였다고 적음.", "수정액으로 틀린 곳을 고침.",
              "바다거북의 한살이를 조사함.", "한결같이 노력하는 모습이 좋다.", "이슬비가 내리는 날 우산을 챙김.", "하늘다람쥐를 도감에서 찾음.",
              "바다낚시 체험을 다녀옴.", "가을하늘이 높고 푸르다.", "파란하늘 그림을 그림.", "나래새 군락을 관찰함.", "하늘공원에서 억새를 구경함.",
              "보람상자에 칭찬 쪽지를 넣음.", "바다사자의 생김새를 그림.", "수정체는 눈의 렌즈 구실을 한다."]
    for text in inside:
        nonnames.append({"text": text, "category": "inside"})
    return {"roster": [[full, f"학생{pseudo}"] for full, pseudo in ROSTER], "name_cases": names,
            "outside_cases": [{"text": t} for t in outside], "nonname_cases": nonnames}


if __name__ == "__main__":
    data = build()
    path = Path(__file__).with_name("privacy_accuracy.json")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(data["name_cases"]), len(data["nonname_cases"]), len(data["outside_cases"]))
