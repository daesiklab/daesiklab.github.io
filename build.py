#!/usr/bin/env python3
"""한 호수(號數) 블로그 — 시스템 전부가 이 파일 하나다.

글쓰기:   posts/슬러그.md 하나 만들고 → python3 build.py
초안:     drafts/에 두면 `--drafts` 빌드에서만 보인다
미리보기: python3 -m http.server -d public
배포:     python3 build.py deploy  (소스 push + public/을 pages 브랜치로 force-push)

헌법: 산출물은 셋 — ①글 페이지 ②목록 ③피드+sitemap. 그 밖의 기능은 기본 거절.
빌드가 죽어도 산출물이 순수 HTML이므로 그날부터 손으로 고쳐도 블로그는 산다.
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ── 사이트 (새 사이트에 쓸 때 여기만 바꾼다) ─────────────────────────────
SITE_URL = "https://daesik.dev"
SITE_TITLE = "daesik.dev"
AUTHOR = "daesik"
TZ = "+09:00"

LANGS = ("ko", "en", "ja")
RESERVED = {"index", "atom", "sitemap", "robots", "favicon", "og"}
KATEX_URL = "https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/"  # 수식 페이지에만 로드됨
FONTS_URL = ("https://fonts.googleapis.com/css2"
             "?family=IBM+Plex+Mono:ital,wght@0,400;0,700;1,400"
             "&family=IBM+Plex+Sans+JP:wght@400;700"
             "&family=IBM+Plex+Sans+KR:wght@400;700"
             "&family=IBM+Plex+Sans:ital,wght@0,400;0,700;1,400"
             "&display=swap")

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public"

# ── 디자인 전부 ──────────────────────────────────────────────────────────
# 한 호수: 활자 크기는 사실상 하나(17px). 위계는 굵기·농담·여백 세 축으로만.
# 예외는 모노(날짜·코드)의 광학 보정 0.94em — 위계가 아니라 회색도 맞춤.
# 수치 근거: 한글 17px·행간 1.7·한 줄 30~40자(660px), keep-all은 한국어만
# (일본어에 켜면 줄바꿈이 사라진다), 왼끝맞춤 고정.
CSS = """\
:root {
  --bg: #ffffff;
  --ink: #1d1d1f;
  --ink-soft: #6e6e75; /* 코드 배경 위에서도 WCAG AA를 넘는 하한 */
  --rule: #e8e8e6;
  --accent: #0f62fe; /* 링크 색 — 이 변수 하나로 전체 교체 */
  --code-bg: #f5f5f3;
  --sans: "IBM Plex Sans", "IBM Plex Sans KR", "IBM Plex Sans JP",
          -apple-system, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif;
  --sans-ja: "IBM Plex Sans", "IBM Plex Sans JP", "IBM Plex Sans KR",
          -apple-system, "Hiragino Sans", "Noto Sans JP", "Yu Gothic UI", "Meiryo", sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, "D2Coding", monospace;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #141417;
    --ink: #d9d9d5;
    --ink-soft: #8e8e94;
    --rule: #2b2b2f;
    --accent: #6fa3ff;
    --code-bg: #1e1e22;
  }
}

html { font-size: 17px; }
body {
  max-width: 700px; /* 패딩 40 제외 본문 660px ≈ 한글 한 줄 35자 */
  margin: 0 auto;
  padding: 0 20px;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--sans);
  line-height: 1.6;
  overflow-wrap: break-word;
}
/* 언어별 조정 — body에만 걸어 상속시킨다 (:lang을 모든 요소에 걸면
   specificity (0,1,0)이 code·h1 같은 요소 규칙을 전부 이겨버린다) */
body:lang(ko), body:lang(ja) { line-height: 1.7; }
body:lang(ko) { word-break: keep-all; letter-spacing: -0.01em; }
body:lang(ja) { font-family: var(--sans-ja); } /* 한자 자형이 일본 폰트에서 */
[lang="ja"] { font-family: var(--sans-ja); word-break: normal; } /* 인라인 인용: keep-all 상속 차단 */
[lang="ko"] { word-break: keep-all; }
::selection { background: color-mix(in srgb, var(--accent) 20%, transparent); }

/* 머리: 홈은 이름이 굵은 첫 줄, 글 페이지는 흐린 귀환 줄 */
.masthead { margin: 3.2rem 0 0; font-weight: 700; }
.masthead a { color: var(--ink); text-decoration: none; }
.crumb { margin: 3.2rem 0 0; }
.crumb a { color: var(--ink-soft); text-decoration: none; }
.crumb a:hover { color: var(--ink); }

/* 글 — 제목도 본문 크기, 굵기와 여백이 위계의 전부 */
article { margin-top: 3rem; }
article h1 { margin: 0; font-size: 1em; }
.meta { margin: 0.15rem 0 2.4rem; font-family: var(--mono); font-size: 0.94em; color: var(--ink-soft); }
article h2 { margin: 2.6em 0 0.8em; font-size: 1em; }
article h3 { margin: 2em 0 0.6em; font-size: 1em; color: var(--ink-soft); } /* 한 층 더는 농담으로 */
p { margin: 0 0 1.5em; }
ul, ol { margin: 0 0 1.5em; padding-left: 1.5em; }
li { margin-bottom: 0.35em; }
li > ul, li > ol { margin: 0.35em 0 0; }

article a {
  color: var(--accent);
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-decoration-color: color-mix(in srgb, var(--accent) 40%, transparent);
  text-underline-offset: 0.18em;
}
article a:hover { text-decoration-color: var(--accent); }

blockquote { margin: 0 0 1.5em; padding-left: 1.1em; border-left: 2px solid var(--rule); color: var(--ink-soft); }
hr { margin: 2.6em auto; border: 0; border-top: 1px solid var(--rule); width: 38%; }
img { max-width: 100%; height: auto; }

code, pre { font-family: var(--mono); font-size: 0.94em; letter-spacing: 0; }
code { background: var(--code-bg); padding: 0.12em 0.34em; border-radius: 4px; }
pre { margin: 0 0 1.5em; padding: 1em 1.2em; background: var(--code-bg); border-radius: 6px; overflow-x: auto; line-height: 1.55; }
pre code { font-size: 1em; background: none; padding: 0; }

.katex-display { overflow-x: auto; overflow-y: hidden; } /* 긴 수식이 모바일에서 터지지 않게 */
table { margin: 0 0 1.5em; border-collapse: collapse; display: block; overflow-x: auto; }
th, td { padding: 0.4em 0.9em 0.4em 0; border-bottom: 1px solid var(--rule); text-align: left; }
th { color: var(--ink-soft); font-weight: 400; }

.footnotes { margin-top: 3rem; color: var(--ink-soft); } /* 크기는 같고 농담만 물러난다 */
.footnotes hr { width: 38%; margin: 0 0 1.2em; }
.footnotes p { margin-bottom: 0.5em; }

/* 글 목록 */
.index { margin-top: 2.8rem; }
h2.year { margin: 2.2rem 0 0.55rem; font-family: var(--mono); font-size: 0.94em; font-weight: 400; color: var(--ink-soft); }
ul.posts { margin: 0; padding: 0; list-style: none; }
ul.posts li { display: flex; gap: 1rem; align-items: baseline; padding: 0.3rem 0; }
ul.posts time { flex: none; font-family: var(--mono); font-size: 0.94em; color: var(--ink-soft); }
ul.posts a { color: var(--ink); text-decoration: none; min-width: 0; }
ul.posts a:hover { color: var(--accent); }
.draft-tag { flex: none; font-family: var(--mono); font-size: 0.94em; color: var(--ink-soft); }

/* 꼬리 */
footer.site { margin: 5.5rem 0 3rem; color: var(--ink-soft); display: flex; gap: 1.2rem; }
footer.site a { color: inherit; text-decoration: none; }
footer.site a:hover { color: var(--ink); }
"""

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='12' fill='%231d1d1f'/%3E"
           "%3Ctext x='32' y='46' font-family='ui-monospace,monospace' font-size='38'"
           " fill='%23fff' text-anchor='middle'%3Ed%3C/text%3E%3C/svg%3E")

HEAD_COMMON = ("""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href=\"""" + FAVICON + """\">
<link rel="alternate" type="application/atom+xml" title=\"""" + SITE_TITLE + """\" href="/atom.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href=\"""" + FONTS_URL + """\">
<style>
""" + CSS + "</style>")

FOOTER = (f'<footer class="site">\n<a href="/">{SITE_TITLE}</a>\n'
          '<a href="/atom.xml">feed</a>\n</footer>')

# 공유 카드는 선택사항 — static/og.png를 두면 태그가 생기고, 없으면 조용히 생략
OG_IMG = (f'\n<meta property="og:image" content="{SITE_URL}/og.png">'
          if (ROOT / "static" / "og.png").exists() else "")

# 글 페이지 (pandoc 템플릿 — $변수$는 pandoc 문법)
POST_TEMPLATE = ("""<!DOCTYPE html>
<html lang="$lang$">
<head>
<title>$title$ · """ + SITE_TITLE + """</title>
""" + HEAD_COMMON + """
$if(description)$
<meta name="description" content="$description$">
<meta property="og:description" content="$description$">
$endif$
<meta property="og:type" content="article">
<meta property="og:title" content="$title$">
<meta property="og:url" content=\"""" + SITE_URL + """/$slug$.html">
<meta property="og:site_name" content=\"""" + SITE_TITLE + """\">""" + OG_IMG + """
<link rel="canonical" href=\"""" + SITE_URL + """/$slug$.html">
$if(highlighting-css)$
<style>
$highlighting-css$
</style>
$endif$
$math$
</head>
<body>
<p class="crumb"><a href="/">""" + SITE_TITLE + """</a></p>
<main>
<article>
<h1>$title$</h1>
<p class="meta"><time datetime="$date$">$date$</time>$if(updated)$ · updated <time datetime="$updated$">$updated$</time>$endif$</p>
$body$
</article>
</main>
""" + FOOTER + """
</body>
</html>
""")


def page_index(rows):
    return ("<!DOCTYPE html>\n<html lang=\"ko\">\n<head>\n"
            + f"<title>{SITE_TITLE}</title>\n" + HEAD_COMMON + f"""
<meta property="og:type" content="website">
<meta property="og:title" content="{SITE_TITLE}">
<meta property="og:url" content="{SITE_URL}/">{OG_IMG}
<link rel="canonical" href="{SITE_URL}/">
</head>
<body>
<p class="masthead"><a href="/">{SITE_TITLE}</a></p>
<main class="index">
""" + rows + "\n</main>\n" + FOOTER + "\n</body>\n</html>\n")


# ── 입력 ─────────────────────────────────────────────────────────────────
def front_matter(path):
    if not re.fullmatch(r"[a-z0-9-]+", path.stem):
        sys.exit(f"{path}: 파일명(슬러그)은 영문 소문자·숫자·하이픈만 — URL·NFC/NFD 문제를 막는다")
    if path.stem in RESERVED or (ROOT / "static" / (path.stem + ".html")).exists():
        sys.exit(f"{path}: 슬러그 '{path.stem}'은 예약돼 있다")
    text = path.read_text(encoding="utf-8-sig")
    if not text.startswith("---"):
        sys.exit(f"{path}: front matter(---)가 없다")
    if "\n---" not in text[3:]:
        sys.exit(f"{path}: front matter를 닫는 ---가 없다")
    meta = {}
    for line in text[3:].split("\n---", 1)[0].strip().splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]  # 따옴표는 한 겹만 벗긴다
        else:
            value = value.split(" #")[0].strip()  # YAML 인라인 주석 제거
            if ": " in value:
                sys.exit(f"{path}: {key.strip()} 값에 콜론이 있다 — 따옴표로 감싸라"
                         " (pandoc의 YAML 해석과 갈라진다)")
        meta[key.strip()] = value
    for key in ("title", "date", "lang"):
        if key not in meta:
            sys.exit(f"{path}: front matter에 {key}가 필요하다")
    if meta["lang"] not in LANGS:
        sys.exit(f"{path}: lang은 {'/'.join(LANGS)} 중 하나 (지금: {meta['lang']!r})")
    for key in ("date", "updated"):
        if key in meta and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta[key]):
            sys.exit(f"{path}: {key}는 YYYY-MM-DD 형식 (지금: {meta[key]!r})")
    meta["slug"] = path.stem
    meta["url"] = f"{SITE_URL}/{path.stem}.html"
    meta["_path"] = path
    return meta


def git_updated():
    """글 파일별 '고친 날들'(YYYY-MM-DD 집합)을 git 한 번 호출로 수집.
    rename은 alias 사슬로 추적(--follow의 O(글×커밋) 비용 회피). git 없으면 {}."""
    try:
        out = subprocess.run(
            ["git", "log", "--find-renames=40%", "--no-merges",
             "--name-status", "--date=short", "--format=%x01%ad"],
            cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    days, alias = {}, {}  # alias: 과거 경로 → 현재 경로 (로그는 최신→과거 순)
    for block in out.split("\x01"):
        lines = block.strip().splitlines()
        if not lines:
            continue
        day, *entries = lines
        for e in entries:
            parts = e.split("\t")
            if parts[0][:1] == "R" and len(parts) == 3:
                cur = alias.get(parts[2], parts[2])
                alias[parts[1]] = cur
                if parts[0] != "R100":  # 순수 이동은 '고침'이 아니다
                    days.setdefault(cur, set()).add(day)
            elif parts[0][:1] in "AM" and len(parts) == 2:
                cur = alias.get(parts[1], parts[1])
                days.setdefault(cur, set()).add(day)
    return days


def resolve_updated(posts):
    """updated가 front matter에 없으면 git에서 도출 — 서로 다른 날의 손질이
    2번 이상이고 마지막 손질이 작성일보다 뒤일 때만 (첫 커밋은 '씀'이지 '고침'이 아니다)."""
    gitdays = git_updated()
    for p in posts:
        if "updated" in p:
            continue
        ds = sorted(gitdays.get(p["_path"].relative_to(ROOT).as_posix(), ()))
        if len(ds) >= 2 and ds[-1] > p["date"]:
            p["updated"] = ds[-1]


# ── 변환 ─────────────────────────────────────────────────────────────────
def pandoc(src, lang, extra=(), output=None):
    # east_asian_line_breaks는 일본어 전용 — 한국어에 켜면 하드랩된 줄의 띄어쓰기가 삭제된다
    fmt = "markdown+east_asian_line_breaks" if lang == "ja" else "markdown"
    cmd = ["pandoc", str(src), "--from", fmt, "--wrap=none",
           f"--katex={KATEX_URL}", "--syntax-highlighting=monochrome", *extra]
    try:
        if output:
            subprocess.run(cmd + ["--output", str(output)], check=True)
            return None
        return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    except subprocess.CalledProcessError as e:
        if e.stderr:
            sys.stderr.write(e.stderr)
        sys.exit(f"{src}: pandoc 변환 실패")


def build_pages(posts):
    tpl = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8")
    tpl.write(POST_TEMPLATE)
    tpl.close()
    try:
        for p in posts:
            extra = ["--standalone", "--template", tpl.name, "-V", f"slug={p['slug']}"]
            if "updated" in p:
                extra += ["-V", f"updated={p['updated']}"]
            pandoc(p["_path"], p["lang"], extra=extra, output=OUT / (p["slug"] + ".html"))
    finally:
        os.unlink(tpl.name)


def build_index(posts):
    rows, year = [], None
    for p in posts:
        y = p["date"][:4]
        if y != year:
            if year:
                rows.append("</ul>")
            rows.append(f'<h2 class="year">{y}</h2>\n<ul class="posts">')
            year = y
        lang = f' lang="{p["lang"]}"' if p["lang"] != "ko" else ""
        draft = ' <span class="draft-tag">draft</span>' if p.get("_draft") else ""
        rows.append(f'<li><time datetime="{p["date"]}">{p["date"][5:]}</time>'
                    f'<a href="/{p["slug"]}.html"{lang}>{html.escape(p["title"])}</a>{draft}</li>')
    if year:
        rows.append("</ul>")
    (OUT / "index.html").write_text(page_index("\n".join(rows)), encoding="utf-8")


def rfc3339(d):
    return f"{d}T00:00:00{TZ}"


def build_feed(posts):
    recent = posts[:20]  # 수정(updated)의 피드 전파도 최신 20편까지만
    entries = []
    for p in recent:
        body = pandoc(p["_path"], p["lang"])
        # 피드 리더에는 base URI가 없다 — 루트 상대경로를 절대화
        body = body.replace('src="/', f'src="{SITE_URL}/').replace('href="/', f'href="{SITE_URL}/')
        entries.append(f"""<entry xml:lang="{p['lang']}">
<title>{html.escape(p['title'])}</title>
<link href="{p['url']}"/>
<id>{p['url']}</id>
<published>{rfc3339(p['date'])}</published>
<updated>{rfc3339(p.get('updated', p['date']))}</updated>
<content type="html">{html.escape(body)}</content>
</entry>""")
    updated = rfc3339(max((p.get("updated", p["date"]) for p in recent), default="2026-01-01"))
    feed = f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="ko" xml:base="{SITE_URL}/">
<title>{SITE_TITLE}</title>
<link href="{SITE_URL}/"/>
<link rel="self" href="{SITE_URL}/atom.xml"/>
<id>{SITE_URL}/</id>
<author><name>{AUTHOR}</name></author>
<updated>{updated}</updated>
{chr(10).join(entries)}
</feed>
"""
    (OUT / "atom.xml").write_text(feed, encoding="utf-8")


def build_sitemap(posts):
    last = max((p.get("updated", p["date"]) for p in posts), default=None)
    urls = [f"<url><loc>{SITE_URL}/</loc>"
            + (f"<lastmod>{last}</lastmod>" if last else "") + "</url>"]
    urls += [f"<url><loc>{p['url']}</loc><lastmod>{p.get('updated', p['date'])}</lastmod></url>"
             for p in posts]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")


# ── 배포 (Codeberg Pages: public/을 pages 브랜치로 단일 커밋 force-push) ──
def deploy():
    repo = os.environ.get("PAGES_REPO") or subprocess.run(
        ["git", "remote", "get-url", "origin"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["git", "push", "origin", "HEAD"], cwd=ROOT, check=True)
    tmp = Path(tempfile.mkdtemp())
    shutil.copytree(OUT, tmp, dirs_exist_ok=True)
    for cmd in (["git", "init", "-q", "-b", "pages"], ["git", "add", "-A"],
                ["git", "commit", "-qm", "deploy"], ["git", "push", "-qf", repo, "pages"]):
        subprocess.run(cmd, cwd=tmp, check=True)
    shutil.rmtree(tmp)
    print("deployed.")


def main():
    with_drafts = "--drafts" in sys.argv

    # 검증을 전부 통과한 뒤에만 기존 산출물을 지운다
    posts = [front_matter(p) for p in sorted((ROOT / "posts").glob("*.md"))]
    if with_drafts and (ROOT / "drafts").exists():
        posts += [front_matter(p) | {"_draft": True} for p in sorted((ROOT / "drafts").glob("*.md"))]
    slugs = [p["slug"] for p in posts]
    if len(slugs) != len(set(slugs)):
        sys.exit(f"슬러그 중복: {sorted(s for s in slugs if slugs.count(s) > 1)}")
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    resolve_updated(posts)

    if OUT.exists():
        shutil.rmtree(OUT)
    if (ROOT / "static").exists():
        shutil.copytree(ROOT / "static", OUT)
    else:
        OUT.mkdir()
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    build_pages(posts)
    build_index(posts)
    published = [p for p in posts if not p.get("_draft")]
    build_feed(published)
    build_sitemap(published)
    print(f"빌드 완료: 글 {len(published)}편"
          + (f" + 초안 {len(posts) - len(published)}편" if with_drafts else "") + " → public/")
    if "deploy" in sys.argv:
        deploy()


if __name__ == "__main__":
    main()
