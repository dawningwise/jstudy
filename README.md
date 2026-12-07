# 중학 시험공부 노트

중학생 시험 대비용 모바일 웹. 빌드 없이 HTML/CSS/JS + JSON 데이터만으로 동작한다.

- 학습: 단원마다 **마인드맵**(개요) → 개념 카드(자세히) → 확인문제
- 시험대비: 학교별 시험 D-day, 과목별 범위 체크리스트, 범위 전체 모의고사
- 오답노트: 마지막에 틀린 문제를 모아 다시 풀기 (기록은 기기의 localStorage에만 저장)

## 실행

```bash
cd 저장소폴더
python3 -m http.server 8000      # 브라우저에서 http://localhost:8000
python3 tools/check_data.py       # 데이터 연결 검사
```

`index.html`을 파일로 직접 열면 JSON을 불러오지 못한다. 반드시 웹 서버로 연다.

## 구조

```
index.html  style.css  app.js  manifest.json
data/
  catalog.json                         학년도, 과목, 출판사, 학교 목록, 단원 목록(색인)
  schools/{학교id}.json                학교별 교과서 출판사, 시험(날짜·범위)
  units/g{학년}/{과목}/{출판사}/{단원}.json   개념 카드 + 마인드맵 + 문제
  figs/{이름}.svg                      그림 (직접 그린 SVG)
  terms/g{학년}/{과목}.json            용어 사전 (본문 속 용어에 자동 링크)
tools/check_data.py                    데이터 검사
tools/preview_figs.py                  그림 미리보기 PNG (macOS)
```

핵심 원칙: **학습 자료(단원)는 학교와 무관**하고, **시험은 학교에 속하며 단원을 id로 참조**한다.
학교를 늘릴 때는 학교 파일만 추가하고, 같은 출판사 교과서를 쓰는 학교끼리는 단원을 공유한다.

- 출판사와 상관없는 개념은 `publisher: "common"`으로 둔다.
- 학습 화면은 `common` 단원과 그 학교가 쓰는 출판사의 단원을 함께 보여준다.
- 학교의 출판사는 `textbooks.{학년도}.{학년}.{과목}`에 적는다.

## 콘텐츠 추가 방법

### 단원 추가
1. `data/units/g1/math/common/새단원.json` 작성 (기존 파일 참고)
2. `catalog.json`의 `units`에 `{id, grade, semester, subject, publisher, title, file}` 추가
3. `python3 tools/check_data.py`

단원 id는 영문 소문자·숫자·하이픈만 쓴다 (예: `g1-math-statistics`). 주소(`#unit-…`)에 그대로 쓰인다.

카드 형식:
```json
{ "title": "중앙값",
  "map": { "label": "중앙값", "leaves": ["**크기순** 정렬 후 한가운데"] },
  "body": ["문단", "..."], "formula": ["공식"], "table": {"head": [], "rows": [[]]},
  "after": ["표 아래 문단"], "figure": "cone-net", "kind": "warn" }
```
- `map`: 마인드맵의 가지(label)와 잎(leaves). 잎은 짧게, 시험에 나오는 핵심만.
- `**글자**`는 형광펜 강조, `\n`은 줄바꿈. HTML은 쓰지 않는다(화면에서 글자로 보임).
- `figure`는 `data/figs/이름.svg` 그림 이름(확장자 없이). 여러 장이면 배열.
- `kind: "warn"`은 "자주 틀리는 부분" 카드.

문제 형식:
- 객관식 `{"id":"q1","type":"choice","q":"…","choices":["…"],"answer":3,"explain":"…"}` (정답은 1부터 세는 번호)
- OX `{"type":"ox","answer":"O"}`
- 단답 `{"type":"short","answer":["0.2","1/5"],"numeric":true}` (정답 여러 개 허용, 띄어쓰기·끝 단위는 무시하고 비교, `numeric`은 숫자 키패드)
- 문제 id는 단원 안에서 바꾸지 않는다. 오답 기록이 `단원id:문제id`로 저장된다.

### 기초 다지기 단원 (시험 범위 밖)
시험 단원을 이해하는 데 필요한 앞 단원은 catalog의 단원에 `"basis": ["시험 단원 id", …]`를 적는다.
학습 화면은 다음 시험 범위 단원을 먼저, basis 단원은 "기초 다지기 · 시험 범위 밖"으로 아래에 보여 주고,
단원·시험 화면에서 서로 링크한다. 모의고사는 시험의 `units`만 쓰므로 기초 단원 문제는 섞이지 않는다.

### 시험 추가 (중간·기말)
학교 파일의 `exams`에 추가한다. `type`은 `midterm` 또는 `final`, `date`는 `"2026-12-15"` 형식(모르면 `null`).
학교 공지로 날짜와 범위를 확인했으면 `verified: true`로 바꾼다.

### 학교 추가
1. `data/schools/{지역-학교}.json` 작성
2. `catalog.json`의 `schools`에 추가

### 용어 추가
`data/terms/g{학년}/{과목}.json`의 `terms`에 넣는다. 새 파일이면 `catalog.json`의 `glossaries`에도 등록한다.

```json
{ "id": "direct-democracy", "term": "직접 민주 정치", "aka": ["직접 민주주의"],
  "def": "뜻 1~2문장, 중1 눈높이", "ex": "예시(선택)",
  "units": ["g1-soc-democracy"], "see": ["representative-democracy"], "figure": "그림이름(선택)" }
```
- 화면은 `units`에 적은 단원의 요약·카드(본문·공식·표)·풀이에서 `term`/`aka` 글자를 찾아 카드마다 처음 한 번 링크한다. 문제 지문·보기에는 걸지 않는다(답이 드러날 수 있어서).
- 긴 표기부터 찾으므로 '상대도수'와 '도수'를 함께 넣어도 된다. 한 글자 용어나, 다른 뜻의 낱말 안에 섞이는 말('정당'⊂'정당한')은 넣지 않는다.
- 뜻풀이는 교과서·사전 문장을 베끼지 않고 직접 쓴다. 단원 본문의 정의와 어긋나지 않게.
- 한자어면 `"hanja": "中心角"`(term과 글자 수 같게, 한자 아닌 부분은 그대로: `"半지름"`), `"chars": [["中", "가운데 중"], …]`(대표 훈음),
  `"gloss": "글자로 풀면 …"`(선택)을 넣는다. 순우리말·외래어·한자가 불확실한 말은 넣지 않는다.
  검사기가 각 한자의 음이 term 글자와 맞는지(두음법칙 허용), 같은 한자·같은 음의 훈음이 파일끼리 같은지 본다.
- `python3 tools/check_data.py`가 본문에 안 나오는 용어, 겹치는 표기, 없는 단원·그림을 잡아 준다.

### 학년 추가
단원 파일을 `data/units/g2/…`에 두고 `grade: 2`로 등록한다. 학년 선택은 이미 1~3학년이 있다.

## 배포

정적 파일이라 GitHub Pages, Netlify 등에 그대로 올리면 된다.
홈 화면에 추가하면 앱처럼 열린다(manifest.json).

### 그림 추가
1. `data/figs/{과목접두어}-{이름}.svg` 작성 (`math-`, `sci-`, `soc-`, `mor-`, `kor-`, `eng-`, `th-`).
   - `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 W H" role="img" aria-label="설명">`으로 시작 (W는 320~440)
   - 색은 `style.css`의 `.fig` 클래스만 쓴다: 글자 `.tb .tl .mut .tp .tr`, 선 `line .ln .thin .dash .grid .s-pen .s-red`,
     면 `.f0`~`.f4`, 채움 `.k-pen .k-red .k-ink .k-sub`. 그래야 밝은/어두운 화면 모두 읽힌다.
   - 스크립트, 외부 링크, `<image>`는 쓰지 않는다. 교과서·EBS·기출 그림을 베끼지 않고 직접 그린다.
   - 글자 크기는 CSS가 정한다(일반 15px, `.tl` 16.5px). 글자 상자·화살표 사이를 넉넉히 두고, 글자가 viewBox 밖으로 나가지 않게 한다.
   - 화면에서 그림을 누르면 전체 화면으로 열려 두 손가락 확대·끌기·두 번 톡 확대가 된다(따로 할 일 없음).
2. 카드에 `"figure": "이름"`, 문제에 `"figure"`(문제 아래, 정답이 드러나면 안 됨) 또는 `"explainFigure"`(풀이 아래).
3. `~/.venvs/codex-tools/bin/python tools/preview_figs.py /tmp/prev sci-` 로 밝은/어두운 미리보기를 보고 겹침·잘림을 고친다.
4. `python3 tools/check_data.py`

## 배포 (GitHub Pages)

빌드가 없으므로 저장소의 `main` 브랜치 루트를 그대로 Pages로 내보낸다.

```bash
python3 tools/check_data.py          # 검사 통과 후
git add -A && git commit -m "..."     # 커밋
git push                              # 1~2분 뒤 Pages에 반영
```

- `research/`(학교 문서 원본, 교과서 목차 조사 메모)는 `.gitignore`로 저장소에 올리지 않는다.
- `.nojekyll`은 GitHub Pages가 파일을 가공하지 않고 그대로 내보내게 한다.
