#!/usr/bin/env python3
"""한 호수(號數) 블로그 — 시스템 전부가 이 파일 하나다.

글쓰기:   python3 build.py new 제목 → posts/<id>.md 생김 → 쓰고 → python3 build.py
          (id·hash는 빌드가 새김. 본문이 바뀌면 updated=그날)
초안:     drafts/에 두면 `--drafts` 빌드에서만 보인다
미리보기: python3 -m http.server -d public
배포:     python3 build.py deploy  (소스 push + public/을 pages 브랜치로 force-push)

헌법: 산출물은 셋 — ①글 페이지 ②목록 ③피드+sitemap. 그 밖의 기능은 기본 거절.
빌드가 죽어도 산출물이 순수 HTML이므로 그날부터 손으로 고쳐도 블로그는 산다.
"""
import hashlib
import html
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

# ── 사이트 (새 사이트에 쓸 때 여기만 바꾼다) ─────────────────────────────
SITE_URL = "https://daesiklab.github.io"
SITE_TITLE = "daesik"
AUTHOR = "daesik"
TZ = "+09:00"

LANGS = ("ko", "en", "ja")
RESERVED = {"index", "atom", "sitemap", "robots", "favicon", "og"}
KATEX_URL = "https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/"  # 수식 페이지에만 로드됨

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public"

# ── 디자인 전부 ──────────────────────────────────────────────────────────
# 한 호수: 활자 크기는 사실상 하나(17px). 위계는 굵기·농담·여백 세 축으로만.
# 예외는 모노(날짜·코드)의 광학 보정 0.94em — 위계가 아니라 회색도 맞춤.
# 수치 근거: 한글 17px·행간 1.7·한 줄 30~40자(660px), keep-all은 한국어만
# (일본어에 켜면 줄바꿈이 사라진다), 왼끝맞춤 고정.
CSS = """\
body { max-width: 640px; margin: 3rem auto; padding: 0 20px; font: 17px/1.7 system-ui, sans-serif; color: #111; background: #fff; word-break: keep-all; }
a { color: inherit; }
.masthead a, .crumb a, ul.posts a, footer.site a { text-decoration: none; }
.meta, time, h2.year, .draft-tag, footer.site, .footnotes { color: #777; }
article h1, h2, h3 { font-size: 1em; }
article { margin-top: 2.5rem; }
.meta { margin: 0 0 2rem; }
ul.posts { padding: 0; list-style: none; }
ul.posts time { display: inline-block; width: 4em; }
h2.year { font-weight: normal; margin: 2rem 0 .5rem; }
pre, code { background: #f4f4f4; }
pre { padding: .8em 1em; overflow-x: auto; }
figure { margin: 1.5em 0; }
figcaption { color: #777; font-size: .9em; }
img { max-width: 100%; }
footer.site { margin: 4rem 0; display: flex; gap: 1rem; }
"""

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='12' fill='%231d1d1f'/%3E"
           "%3Ctext x='32' y='46' font-family='ui-monospace,monospace' font-size='38'"
           " fill='%23fff' text-anchor='middle'%3Ed%3C/text%3E%3C/svg%3E")

HEAD_COMMON = ("""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href=\"""" + FAVICON + """\">
<link rel="alternate" type="application/atom+xml" title=\"""" + SITE_TITLE + """\" href="/atom.xml">
<style>
""" + CSS + "</style>")

FOOTER = '<footer class="site">\n<a href="/atom.xml">feed</a>\n</footer>'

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
<p class="crumb"><a href="/">←</a></p>
<main>
<article>
<h1>$title$</h1>
<p class="meta">created <time datetime="$date$">$date$</time>$if(updated)$ · updated <time datetime="$updated$">$updated$</time>$endif$</p>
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
<main class="index">
""" + rows + "\n</main>\n" + FOOTER + "\n</body>\n</html>\n")


# ── 입력 ─────────────────────────────────────────────────────────────────
def stamp(path, text, key, value):
    """front matter의 key 줄을 value로 바꾸거나(없으면 맨 위에) 넣고 파일에 쓴다."""
    head, rest = text[3:].split("\n---", 1)
    lines = [l for l in head.split("\n") if not l.startswith(key + ":")]
    lines.insert(1, f"{key}: {value}")
    text = "---" + "\n".join(lines) + "\n---" + rest
    path.write_text(text, encoding="utf-8")
    return text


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
    # 빌드가 파일에 직접 새긴다: id(처음 한 번, 영구), hash(본문 지문) — 본문이 바뀌면 updated=오늘
    body_hash = hashlib.sha256(text[3:].split("\n---", 1)[1].encode()).hexdigest()[:12]
    if "id" not in meta:
        meta["id"] = secrets.token_hex(4)
        text = stamp(path, text, "id", meta["id"])
    if meta.get("hash") != body_hash:
        if "hash" in meta:
            meta["updated"] = date.today().isoformat()
            text = stamp(path, text, "updated", meta["updated"])
        text = stamp(path, text, "hash", body_hash)
    meta["slug"] = meta["id"]
    meta["url"] = f"{SITE_URL}/{meta['id']}.html"
    meta["_path"] = path
    return meta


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
            if p.get("updated", p["date"]) != p["date"]:  # 같은 날 고친 건 표시 안 함
                extra += ["-V", f"updated={p['updated']}"]
            pandoc(p["_path"], p["lang"], extra=extra, output=OUT / (p["slug"] + ".html"))
    finally:
        os.unlink(tpl.name)


def build_index(posts):
    rows, year = [], None
    for p in posts:
        d = p.get("updated", p["date"])
        y = d[:4]
        if y != year:
            if year:
                rows.append("</ul>")
            rows.append(f'<h2 class="year">{y}</h2>\n<ul class="posts">')
            year = y
        lang = f' lang="{p["lang"]}"' if p["lang"] != "ko" else ""
        draft = ' <span class="draft-tag">draft</span>' if p.get("_draft") else ""
        rows.append(f'<li><time datetime="{d}">{d[5:]}</time>'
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
    if sys.argv[1:2] == ["new"]:  # python3 build.py new "제목" → posts/<id>.md
        pid = secrets.token_hex(4)
        f = ROOT / "posts" / f"{pid}.md"
        f.write_text(f'---\nid: {pid}\ntitle: "{" ".join(sys.argv[2:]) or "제목"}"\n'
                     f"date: {date.today().isoformat()}\nlang: ko\n---\n\n", encoding="utf-8")
        return print(f)
    with_drafts = "--drafts" in sys.argv

    # 검증을 전부 통과한 뒤에만 기존 산출물을 지운다
    posts = [front_matter(p) for p in sorted((ROOT / "posts").glob("*.md"))]
    if with_drafts and (ROOT / "drafts").exists():
        posts += [front_matter(p) | {"_draft": True} for p in sorted((ROOT / "drafts").glob("*.md"))]
    slugs = [p["slug"] for p in posts]
    if len(slugs) != len(set(slugs)):
        sys.exit(f"슬러그 중복: {sorted(s for s in slugs if slugs.count(s) > 1)}")
    posts.sort(key=lambda p: (p.get("updated", p["date"]), p["slug"]), reverse=True)  # 최근 손댄 글이 위

    if OUT.exists():
        shutil.rmtree(OUT)
    if (ROOT / "static").exists():
        shutil.copytree(ROOT / "static", OUT)
    else:
        OUT.mkdir()
    for d in ["posts"] + ["drafts"] * with_drafts:  # 글 옆에 둔 이미지·첨부파일은 그대로 복사
        for f in (ROOT / d).glob("*"):
            if f.is_file() and f.suffix != ".md":
                shutil.copy(f, OUT / f.name)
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
