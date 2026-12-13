"""학습지 표(grid) 칸 정리 (Teachpod server/ws-fmt-check.js 3절 · ws-table2-check.js 를 옮김).

새 표 키(head_rows · row_lines · table · fmt · box, 칸의 cs · rs · m · bg · bd · al · va · b · img · text)가
하나도 없는 옛 표는 건드리지 않는다. 고칠 것이 없으면 값이 그대로다.
"""

from __future__ import annotations

from check_worksheet_fmt import CELL_AL, clean_fmt, clean_image_width, color, number, rnd
import make_worksheet_table as gen_table

LINE_KINDS = gen_table.LINE_KINDS            # SOLID · DOT · DASH · DOUBLE_SLIM · NONE
LINE_W = gen_table.LINE_WIDTHS               # 선 굵기 mm 단계
SIDES = ("t", "r", "b", "l")
DIAGONALS = ("d1", "d2")                     # 대각선(셀 혼자 가짐, 맞닿은 선 규칙과 무관)
CELL_VA = ("top", "middle", "bottom")
GRID_NEW = ("head_rows", "row_lines", "table", "fmt", "box")
CELL_NEW = ("text", "cs", "rs", "m", "bg", "bd", "al", "va", "b", "img")
HEAD_ROWS_MAX, ROW_LINES_MAX = 2, 10
IMG_W_DEFAULT = 60


def grid_is_new(grid: dict) -> bool:
    if any(k in grid for k in GRID_NEW):
        return True
    rows = ([grid["header"]] if isinstance(grid.get("header"), list) else []) + (
        grid["rows"] if isinstance(grid.get("rows"), list) else [])
    return any(isinstance(r, list) and any(isinstance(c, dict) and any(k in c for k in CELL_NEW) for c in r) for r in rows)


def clean_line(value):
    """선 하나 [종류, 굵기mm, 색]: 종류를 모르면 버리고, 굵기는 가까운 단계로, 색이 틀리면 버린다(NONE 은 남긴다)."""
    if not isinstance(value, list) or not value or value[0] not in LINE_KINDS:
        return None
    width, line_color = number(value[1] if len(value) > 1 else None), color(value[2] if len(value) > 2 else None)
    if width is None or width <= 0 or not line_color:
        return ["NONE", LINE_W[0], line_color or "#000000"] if value[0] == "NONE" else None
    return [value[0], min(LINE_W, key=lambda step: abs(step - width)), line_color]


def _clean_bd(bd) -> dict | None:
    if not isinstance(bd, dict):
        return None
    out = {}
    for side in SIDES:
        line = clean_line(bd.get(side))
        if line:
            out[side] = line
    for key in DIAGONALS:                    # 대각선은 켠 것(NONE 아님)만
        line = clean_line(bd.get(key))
        if line and line[0] != "NONE":
            out[key] = line
    return out or None


def _clean_img(img) -> dict | None:
    """칸 그림 {src_file(또는 src), w 10~100}. 파일 경로가 없으면 버린다."""
    if not isinstance(img, dict):
        return None
    out = {k: img[k] for k in ("src", "src_file") if isinstance(img.get(k), str) and img[k]}
    if not out:
        return None
    width = clean_image_width(img.get("w"))
    return {**out, "w": IMG_W_DEFAULT if width is None else width}


def clean_cell(cell: dict) -> dict:
    """칸 하나의 꾸밈값: bg 색 · bd 변마다 선 · al · va · b(참일 때만) · fmt · img. 틀린 값은 지운다."""
    out = dict(cell)
    for key, fixed in (("bg", color(out.get("bg"))), ("bd", _clean_bd(out.get("bd")))):
        if fixed:
            out[key] = fixed
        else:
            out.pop(key, None)
    if out.get("al") not in CELL_AL:
        out.pop("al", None)
    if out.get("va") not in CELL_VA:
        out.pop("va", None)
    if out.get("b") is not True:
        out.pop("b", None)
    if "fmt" in out:
        fixed = clean_fmt(out["fmt"])
        if fixed:
            out["fmt"] = fixed
        else:
            del out["fmt"]
    if "img" in out:
        fixed = _clean_img(out["img"])
        if fixed:
            out["img"] = fixed
        else:
            del out["img"]
    if "text" in out and not isinstance(out["text"], str):
        out["text"] = "" if out["text"] is None else str(out["text"])
    return out


def _int(value, maximum: int) -> int:
    n = number(value)
    return min(rnd(n), maximum) if n is not None and rnd(n) >= 2 else 1


def fix_spans(all_rows: list, ncols: int) -> list:
    """합친 범위: 표 밖으로 나가면 줄이고 앞 칸과 겹치면 줄인다. 가려진 자리는 {m:1}, 주인 없는 {m:1} 은 빈 글 칸.
    각 칸의 주인(행, 열) 표를 돌려준다."""
    nrows = len(all_rows)
    owner: list[list] = [[None] * ncols for _ in range(nrows)]
    for r in range(nrows):
        for c in range(ncols):
            if owner[r][c]:
                continue
            cell = all_rows[r][c]
            if isinstance(cell, dict) and cell.get("m"):
                all_rows[r][c] = cell = {"text": ""}
            owner[r][c] = (r, c)
            if not isinstance(cell, dict):
                continue
            cs, rs = _int(cell.get("cs"), ncols - c), _int(cell.get("rs"), nrows - r)
            cs = next((k for k in range(1, cs) if owner[r][c + k]), cs)
            for j in range(1, rs):
                if any(owner[r + j][c + k] for k in range(cs)):
                    rs = j
                    break
            nxt = {k: v for k, v in cell.items() if k not in ("cs", "rs")}
            nxt.update({k: v for k, v in (("cs", cs), ("rs", rs)) if v > 1})
            all_rows[r][c] = nxt
            for j in range(rs):
                for k in range(cs):
                    if j or k:
                        owner[r + j][c + k] = (r, c)
                        all_rows[r + j][c + k] = {"m": 1}
    return owner


def _as_cell(cell) -> dict:
    """선을 적으려면 칸이 객체여야 한다: 글 칸은 {text}, 빈 답 칸은 {answer: None}."""
    if isinstance(cell, dict):
        return cell
    return {"text": cell} if isinstance(cell, str) and cell else {"answer": None}


def _edges(owner: list, nrows: int, ncols: int):
    """맞닿은 두 변의 쌍 (칸 a, 변, 칸 b, 변)."""
    for r in range(nrows):
        for c in range(ncols):
            a = owner[r][c]
            if c + 1 < ncols and owner[r][c + 1] != a:
                yield a, "r", owner[r][c + 1], "l"
            if r + 1 < nrows and owner[r + 1][c] != a:
                yield a, "b", owner[r + 1][c], "t"


def join_borders(all_rows: list, owner: list, ncols: int) -> None:
    """맞닿은 선 규칙: 맞닿은 두 변(합친 칸이면 닿는 모든 변)을 한 묶음으로 보고,
    값이 있는 것 가운데 가장 뒤(아래쪽·오른쪽) 칸의 값으로 묶음을 같게 맞춘다."""
    nrows = len(all_rows)
    parent: dict = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, side_a, b, side_b in _edges(owner, nrows, ncols):
        parent[find((*a, side_a))] = find((*b, side_b))
    groups: dict = {}
    for r in range(nrows):
        for c in range(ncols):
            if owner[r][c] == (r, c):
                for side in SIDES:
                    groups.setdefault(find((r, c, side)), []).append((r, c, side))
    for members in groups.values():
        if len(members) < 2:
            continue
        win = None
        for r, c, side in members:
            cell = all_rows[r][c]
            if isinstance(cell, dict) and isinstance(cell.get("bd"), dict) and cell["bd"].get(side):
                win = cell["bd"][side]
        if win:
            for r, c, side in members:
                cell = _as_cell(all_rows[r][c])
                bd = dict(cell.get("bd") or {}) if isinstance(cell.get("bd"), dict) else {}
                if bd.get(side) != win:
                    bd[side] = list(win)
                    all_rows[r][c] = {**cell, "bd": bd}


def _fit(row, ncols: int) -> list:
    cells = (row if isinstance(row, list) else [])[:ncols]
    cells += [{"text": ""} for _ in range(ncols - len(cells))]
    return [clean_cell(c) if isinstance(c, dict) else c for c in cells]


def _table_keys(grid: dict, out: dict, head_count: int) -> None:
    """표 전체 값: head_rows(0~2) · row_lines(줄마다 1~10) · table.follow · box · fmt · widths."""
    nrows = len(out["rows"])
    if "head_rows" in grid:
        n = number(grid["head_rows"])
        if n is not None and 0 <= rnd(n) <= HEAD_ROWS_MAX:
            out["head_rows"] = min(rnd(n), head_count + nrows)
        else:
            del out["head_rows"]
    if "row_lines" in grid:
        lines = grid["row_lines"]
        fixed = [max(1, min(ROW_LINES_MAX, rnd(number(v) if number(v) is not None else 1))) for v in lines[:nrows]] \
            if isinstance(lines, list) else []
        if fixed:
            out["row_lines"] = fixed
        else:
            del out["row_lines"]
    if "table" in grid:
        table = grid["table"]
        if isinstance(table, dict) and isinstance(table.get("follow"), bool):
            out["table"] = {"follow": table["follow"]}
        else:
            del out["table"]
    if "box" in grid and grid["box"] is not True:
        del out["box"]
    if "fmt" in grid:
        fixed = clean_fmt(grid["fmt"])
        if fixed:
            out["fmt"] = fixed
        else:
            del out["fmt"]


def _widths(grid: dict, out: dict, ncols: int) -> None:
    """widths: 칸 수와 같은 개수의 양수만. 합이 99~101 이 아니면 100 으로 맞춘다."""
    if "widths" not in grid:
        return
    w = grid["widths"]
    if not (isinstance(w, list) and len(w) == ncols and all(number(v) is not None and number(v) > 0 for v in w)):
        del out["widths"]
        return
    total = sum(number(v) for v in w)
    if not 99 <= total <= 101:
        out["widths"] = [round(number(v) / total * 100, 2) for v in w]


def _lone_imgs(grid: dict) -> dict:
    """칸 수를 못 읽는 표: 칸 그림 값만 정리한다."""
    def fix(row):
        if not isinstance(row, list):
            return row
        return [clean_cell(c) if isinstance(c, dict) and "img" in c else c for c in row]
    out = dict(grid)
    if "header" in grid:
        out["header"] = fix(grid["header"])
    out["rows"] = [fix(r) for r in grid["rows"]]
    return out


def clean_grid(grid: dict) -> dict:
    """표 하나를 정리한 새 표. 새 키가 없는 옛 표이거나 rows 가 목록이 아니면 받은 표 그대로."""
    if not grid_is_new(grid) or not isinstance(grid.get("rows"), list):
        return grid
    head = grid["header"] if isinstance(grid.get("header"), list) and grid["header"] else None
    first = next((row for row in grid["rows"] if isinstance(row, list)), [])     # 목록이 아닌 줄은 건너뛰고 칸 수를 읽는다
    ncols = len(head) if head else len(first)
    if not ncols:
        return _lone_imgs(grid)
    out = dict(grid)
    all_rows = [_fit(r, ncols) for r in ([head] if head else []) + grid["rows"]]
    owner = fix_spans(all_rows, ncols)
    join_borders(all_rows, owner, ncols)
    if head:
        out["header"] = all_rows[0]
    out["rows"] = all_rows[1:] if head else all_rows
    _table_keys(grid, out, 1 if head else 0)
    _widths(grid, out, ncols)
    return out
