"""활동지 테마의 글꼴: 글꼴 이름 ↔ 생성기 글꼴 코드, 설치 확인, 블록이 쓴 글꼴 모으기."""

from __future__ import annotations

FACES = {"맑은 고딕": "malgun", "함초롬돋움": "hcr_dotum", "함초롬바탕": "serif",
         "나눔고딕": "nanum_gothic", "나눔명조": "nanum_myeongjo", "바탕": "batang", "돋움": "dotum",
         "한컴 말랑말랑 Bold": "malang_bold", "휴먼둥근헤드라인": "human_round", "휴먼아미체": "human_ami",
         "휴먼엑스포": "human_expo", "HY엽서M": "hy_post", "HY헤드라인M": "headline", "HY견명조": "myeongjo"}
BUILT_IN_FONTS = ("serif", "myeongjo", "headline")     # 공용 생성기가 이미 아는 글꼴 코드
FACE_OF_CODE = {code: face for face, code in FACES.items() if code not in BUILT_IN_FONTS}


def _font_installed(face):
    """Windows의 시스템·사용자 글꼴 등록에서 이름을 확인한다."""
    try:
        import winreg
    except ImportError:
        return False
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts") as key:
                for index in range(winreg.QueryInfoKey(key)[1]):
                    if face.replace(" ", "").lower() in winreg.EnumValue(key, index)[0].replace(" ", "").lower():
                        return True
        except OSError:
            continue
    return False


def collect_fonts(look, installed=None):
    """테마가 고른 글꼴 → ({글꼴 코드: 글꼴 이름}, 알림). 나눔 글꼴이 PC 에 없으면 맑은 고딕으로 바꾸고 알린다."""
    installed = installed or _font_installed
    faces, notes = {}, []
    extra = [value.get("font") for value in look.styles.values() if isinstance(value, dict)]
    for face in (look.title_font, look.body_font, *extra):
        if not face:
            continue
        chosen = face
        if face.startswith("나눔") and not installed(face):
            chosen = "맑은 고딕"
            message = f"확인: 글꼴 '{face}'이 없어 맑은 고딕으로 대체함"
            if message not in notes:
                notes.append(message)
        faces[FACES[face]] = chosen
    return faces, notes


def _used_faces(node, found=None):
    """블록이 쓴 글꼴 코드 가운데 테마 글꼴(FACES)인 것: {코드: 글꼴 이름}.

    글꼴을 고르지 않은 테마도 제목·소제목에 기본 글꼴 코드를 쓰므로, 생성기가 그 코드를 알 수 있게 등록한다.
    """
    found = {} if found is None else found
    if isinstance(node, list):
        for item in node:
            _used_faces(item, found)
    elif isinstance(node, dict):
        code = node.get("font")
        if isinstance(code, str) and code in FACE_OF_CODE:
            found[code] = FACE_OF_CODE[code]
        for value in node.values():
            if isinstance(value, (list, dict)):
                _used_faces(value, found)
    return found
