#!/usr/bin/env python3
"""data/ 폴더의 JSON이 서로 맞게 연결되어 있는지 검사한다.

사용법: python3 tools/check_data.py   (프로젝트 루트에서)
문제가 없으면 0, 있으면 1로 끝난다.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []


def err(msg):
    errors.append(msg)


# 링크(#exam-ID, #mock-시험ID--과목)에 들어가는 id: artifact 링크는 영문·숫자·하이픈 해시만 넘겨주고,
# '--'는 시험과 과목의 구분자라 id 안에 쓰면 안 됨
LINK_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def check_link_id(kind, v):
    if not LINK_ID.match(str(v)):
        err(f"{kind} id는 영문 소문자·숫자·하이픈 하나씩만 (링크에 쓰임): {v}")


FIG_DIR = ROOT / "data" / "figs"
used_figs = set()


def check_figs(where, v):
    names = v if isinstance(v, list) else [v]
    for n in names:
        if not isinstance(n, str) or not (FIG_DIR / f"{n}.svg").exists():
            err(f"{where}: 그림 파일 없음 data/figs/{n}.svg")
        else:
            used_figs.add(n)


def load(rel):
    p = ROOT / rel
    if not p.exists():
        err(f"파일 없음: {rel}")
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        err(f"JSON 문법 오류: {rel} ({e})")
        return None


cat = load("data/catalog.json")
if cat is None:
    sys.exit("\n".join(errors))

subjects = cat["subjects"]
for k in subjects:
    check_link_id("과목", k)
publishers = cat["publishers"]
unit_ids = set()
q_total = 0

for m in cat["units"]:
    uid = m["id"]
    check_link_id("단원", uid)
    if uid in unit_ids:
        err(f"단원 id 중복: {uid}")
    unit_ids.add(uid)
    if m["subject"] not in subjects:
        err(f"{uid}: 없는 과목 {m['subject']}")
    if m["publisher"] not in publishers:
        err(f"{uid}: publishers에 없는 출판사 {m['publisher']}")
    u = load(m["file"])
    if u is None:
        continue
    if u.get("id") != uid:
        err(f"{m['file']}: 파일 안의 id({u.get('id')})가 catalog의 id({uid})와 다름")
    for i, c in enumerate(u.get("cards", [])):
        if "title" not in c:
            err(f"{uid} 카드 {i}: title 없음")
        if "map" not in c:
            err(f"{uid} 카드 {i} '{c.get('title')}': 마인드맵용 map 없음")
        if "figure" in c:
            check_figs(f"{uid} 카드 {i}", c["figure"])
    seen = set()
    for q in u.get("questions", []):
        qid = q.get("id")
        where = f"{uid}:{qid}"
        if qid in seen:
            err(f"문제 id 중복: {where}")
        seen.add(qid)
        t = q.get("type")
        if t == "choice":
            n = len(q.get("choices", []))
            if not (2 <= n <= 6):
                err(f"{where}: 보기 개수 {n}")
            if not isinstance(q.get("answer"), int) or not (1 <= q["answer"] <= n):
                err(f"{where}: choice 정답은 1~{n} 사이 번호여야 함")
        elif t == "ox":
            if q.get("answer") not in ("O", "X"):
                err(f"{where}: ox 정답은 'O' 또는 'X'")
        elif t == "short":
            if not isinstance(q.get("answer"), list) or not q["answer"]:
                err(f"{where}: short 정답은 문자열 배열")
        else:
            err(f"{where}: 알 수 없는 문제 유형 {t}")
        for k in ("figure", "explainFigure"):
            if k in q:
                check_figs(f"{where} {k}", q[k])
        if not q.get("explain"):
            err(f"{where}: 풀이(explain) 없음")
        # 객관식 보기는 화면에서 섞이므로 풀이·문제에서 보기 번호(①~⑤)로 가리키면 안 됨
        if t == "choice" and not q.get("fixedOrder") and any(c in (q.get("explain", "") + q.get("q", "")) for c in "①②③④⑤"):
            err(f"{where}: 보기가 섞이므로 ①~⑤로 보기를 가리키지 말 것 (보기 내용으로 쓰거나 fixedOrder: true)")
        q_total += 1

for s in cat["schools"]:
    sch = load(s["file"])
    if sch is None:
        continue
    if sch.get("id") != s["id"]:
        err(f"{s['file']}: 학교 id 불일치")
    for year, grades in sch.get("textbooks", {}).items():
        for g, subj_map in grades.items():
            for subj, pub in subj_map.items():
                if pub not in publishers:
                    err(f"{s['id']} {year} {g}학년 {subj}: publishers에 없는 출판사 {pub}")
    ex_ids = set()
    for e in sch.get("exams", []):
        if e["id"] in ex_ids:
            err(f"시험 id 중복: {e['id']}")
        ex_ids.add(e["id"])
        check_link_id("시험", e["id"])
        if e.get("type") not in ("midterm", "final"):
            err(f"{e['id']}: type은 midterm 또는 final")
        for es in e["subjects"]:
            if es["subject"] not in subjects:
                err(f"{e['id']}: 없는 과목 {es['subject']}")
            for uid in es.get("units", []):
                if uid not in unit_ids:
                    err(f"{e['id']}: 등록되지 않은 단원 {uid}")

# 용어 사전: data/terms/g학년/과목.json. 본문(요약·카드·풀이)에 나오는 용어에 자동으로 링크가 걸린다.
# 링크는 **강조** 경계를 넘지 못하므로 그 안쪽 조각 단위로 찾는다(app.js linkTerms와 같은 규칙).
TERM_DIR = ROOT / "data" / "terms"
term_total = 0


def unit_texts(u):
    out = [u.get("summary", "")]
    for c in u.get("cards", []):
        out += c.get("body", []) + c.get("after", []) + c.get("formula", [])
        out += [str(x) for row in c.get("table", {}).get("rows", []) for x in row]
    out += [q.get("explain", "") for q in u.get("questions", [])]
    return [seg for t in out for seg in re.split(r"\*\*|\n", t or "") if seg]


units_by_id = {m["id"]: m for m in cat["units"]}
listed = {g["file"] for g in cat.get("glossaries", [])}
for g in cat.get("glossaries", []):
    if not (ROOT / g["file"]).exists():
        err(f"catalog glossaries: 파일 없음 {g['file']}")
for f in sorted(TERM_DIR.glob("g*/*.json")):
    rel = f.relative_to(ROOT).as_posix()
    if rel not in listed:
        err(f"{rel}: catalog.json의 glossaries에 등록되지 않음")
    gl = load(rel)
    if gl is None:
        continue
    sj, gr = gl.get("subject"), gl.get("grade")
    if sj not in subjects or rel != f"data/terms/g{gr}/{sj}.json":
        err(f"{rel}: subject/grade가 파일 위치(data/terms/g학년/과목.json)와 다름")
    my_units = [m for m in cat["units"] if m["subject"] == sj and m["grade"] == gr]
    texts = {}
    for m in my_units:
        u = load(m["file"])
        texts[m["id"]] = unit_texts(u) if u else []
    all_text = [t for ts in texts.values() for t in ts]
    ids, surfaces = set(), {}
    terms = gl.get("terms", [])
    for t in terms:
        tid = t.get("id")
        where = f"{rel} {tid}"
        check_link_id("용어", tid)
        if tid in ids:
            err(f"용어 id 중복: {where}")
        ids.add(tid)
        if not t.get("def"):
            err(f"{where}: 뜻(def) 없음")
        names = [t.get("term", "")] + t.get("aka", [])
        for n in names:
            if len(n) < 2:
                err(f"{where}: 용어는 두 글자 이상 ({n!r})")
            if n in surfaces:
                err(f"{where}: '{n}'이(가) {surfaces[n]}와 겹침")
            surfaces[n] = tid
        for uid in t.get("units", []):
            if uid not in texts:
                err(f"{where}: 이 과목·학년에 없는 단원 {uid}")
        if "figure" in t:
            check_figs(where, t["figure"])
        # 링크는 units에 적은 단원에서만 걸린다 (units가 비면 과목 전체)
        scope = [x for uid in t.get("units", []) for x in texts.get(uid, [])] if t.get("units") else all_text
        if not any(n in s for n in names for s in scope):
            err(f"{where}: '{t.get('term')}'(또는 aka)가 자기 단원 본문·표·풀이에 한 번도 안 나옴 (링크가 걸리지 않음)")
    for t in terms:
        for s in t.get("see", []):
            if s not in ids:
                err(f"{rel} {t.get('id')}: see에 없는 용어 {s}")
    term_total += len(terms)

# 그림 파일: 직접 그린 SVG만. 스크립트·외부 연결·이벤트 속성 금지, viewBox 필수
for f in sorted(FIG_DIR.glob("*.svg")):
    t = f.read_text(encoding="utf-8")
    if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", f.stem):
        err(f"그림 이름은 영문 소문자·숫자·하이픈: {f.name}")
    if not t.lstrip().startswith("<svg") or "viewBox=" not in t.split(">", 1)[0]:
        err(f"{f.name}: <svg viewBox=...>로 시작해야 함")
    if re.search(r"<script|<foreignObject|\bon[a-z]+\s*=|(?:href|src)\s*=\s*[\"'](?!#)|<image\b", t, re.I):
        err(f"{f.name}: 스크립트·이벤트 속성·외부 링크·이미지 삽입은 쓸 수 없음")
    if "aria-label=" not in t.split(">", 1)[0]:
        err(f"{f.name}: <svg>에 그림을 설명하는 aria-label 필요")
unused = sorted({f.stem for f in FIG_DIR.glob("*.svg")} - used_figs)
if unused:
    print("참고: 아무 데서도 쓰지 않는 그림", ", ".join(unused))

if errors:
    print("문제 발견:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"OK: 학교 {len(cat['schools'])}곳, 단원 {len(unit_ids)}개, 문제 {q_total}개, 그림 {len(used_figs)}개, 용어 {term_total}개")
