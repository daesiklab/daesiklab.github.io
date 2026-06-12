#!/usr/bin/env python3
"""daesik.dev 빌드 스크립트.

헌법: 산출물은 셋으로 고정한다 — ① 글 페이지(pandoc 변환) ② 목록(index.html)
③ 피드+sitemap(atom.xml, sitemap.xml). 입력 검증·--drafts·static 복사는 이 셋의
부속이다. 새 산출물·새 입력 형식·새 옵션은 기본 거절. 욕심은 글로 쓴다.

사용법:   python3 build.py            # posts/ 빌드
         python3 build.py --drafts   # drafts/ 포함(목록에 draft 표시, 피드 제외)
미리보기: python3 -m http.server -d public

주의: index의 머리/꼬리는 이 파일의 PAGE_HEAD/PAGE_FOOT에 있다.
template.html의 <head> 구조를 고치면 여기도 같이 고칠 것.
(사이트명·폰트 URL은 아래 상수가 유일한 원본이고 템플릿엔 변수로 들어간다.)
"""
import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

SITE_URL = "https://daesik.dev"
SITE_TITLE = "daesik.dev"
AUTHOR = "daesik"
TZ = "+09:00"
LANGS = ("ko", "en", "ja")
RESERVED = {"index", "atom", "sitemap", "style", "robots", "favicon", "og"}
FONTS_URL = ("https://fonts.googleapis.com/css2"
             "?family=IBM+Plex+Mono:ital,wght@0,400;0,700;1,400"
             "&family=IBM+Plex+Sans+JP:wght@400;700"
             "&family=IBM+Plex+Sans+KR:wght@400;700"
             "&family=IBM+Plex+Sans:ital,wght@0,400;0,700;1,400"
             "&display=swap")

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public"

PAGE_HEAD = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE_TITLE}</title>
<meta property="og:type" content="website">
<meta property="og:title" content="{SITE_TITLE}">
<meta property="og:url" content="{SITE_URL}/">
<meta property="og:image" content="{SITE_URL}/og.png">
<link rel="canonical" href="{SITE_URL}/">
<link rel="icon" href="/favicon.svg">
<link rel="stylesheet" href="/style.css">
<link rel="alternate" type="application/atom+xml" title="{SITE_TITLE}" href="/atom.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS_URL}">
</head>
<body>
<p class="masthead"><a href="/">{SITE_TITLE}</a></p>
<main class="index">
"""

PAGE_FOOT = f"""</main>
<footer class="site">
<a href="/">{SITE_TITLE}</a>
<a href="/atom.xml">feed</a>
</footer>
</body>
</html>
"""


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


def pandoc(src, lang, extra=(), output=None):
    # east_asian_line_breaks는 일본어 전용 — 한국어에 켜면 하드랩된 줄의 띄어쓰기가 삭제된다
    fmt = "markdown+east_asian_line_breaks" if lang == "ja" else "markdown"
    cmd = ["pandoc", str(src), "--from", fmt, "--wrap=none",
           "--katex=/katex/", "--syntax-highlighting=monochrome", *extra]
    try:
        if output:
            subprocess.run(cmd + ["--output", str(output)], check=True)
            return None
        return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    except subprocess.CalledProcessError as e:
        if e.stderr:
            sys.stderr.write(e.stderr)
        sys.exit(f"{src}: pandoc 변환 실패")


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


def build_pages(posts):
    for p in posts:
        extra = ["--standalone", "--template", str(ROOT / "template.html"),
                 "-V", f"slug={p['slug']}", "-V", f"site-url={SITE_URL}",
                 "-V", f"site-title={SITE_TITLE}", "-V", f"fonts-url={FONTS_URL}"]
        if "updated" in p:
            extra += ["-V", f"updated={p['updated']}"]
        pandoc(p["_path"], p["lang"], extra=extra, output=OUT / (p["slug"] + ".html"))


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
    (OUT / "index.html").write_text(PAGE_HEAD + "\n".join(rows) + "\n" + PAGE_FOOT, encoding="utf-8")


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
    sitemap = ('<?xml version="1.0" encoding="utf-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "\n".join(urls) + "\n</urlset>\n")
    (OUT / "sitemap.xml").write_text(sitemap, encoding="utf-8")


def main():
    with_drafts = "--drafts" in sys.argv

    # 검증을 전부 통과한 뒤에만 기존 산출물을 지운다
    posts = [front_matter(p) for p in sorted((ROOT / "posts").glob("*.md"))]
    if with_drafts:
        posts += [front_matter(p) | {"_draft": True} for p in sorted((ROOT / "drafts").glob("*.md"))]
    slugs = [p["slug"] for p in posts]
    if len(slugs) != len(set(slugs)):
        sys.exit(f"슬러그 중복: {sorted(s for s in slugs if slugs.count(s) > 1)}")
    if (ROOT / "static" / "style.css").exists():
        sys.exit("static/style.css는 루트 style.css와 충돌한다 — 하나만 두라")
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    resolve_updated(posts)

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    shutil.copy(ROOT / "style.css", OUT / "style.css")
    build_pages(posts)
    build_index(posts)
    published = [p for p in posts if not p.get("_draft")]
    build_feed(published)
    build_sitemap(published)
    print(f"빌드 완료: 글 {len(published)}편"
          + (f" + 초안 {len(posts) - len(published)}편" if with_drafts else "") + " → public/")


if __name__ == "__main__":
    main()
