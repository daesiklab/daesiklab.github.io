# 미니멀 다국어 블로그 템플릿

심플하고 보기 편한 다국어(한·영·일) 정적 블로그 시스템. 시스템 전체가 이 문서 하나로 설명된다.
(daesik.dev용으로 만들었다가 템플릿으로 보존한 것 — 리서치 기반 설계 근거는 아래 "설계 결정" 참고.)

## 새 사이트에 쓸 때 바꿀 것

1. `build.py` 상단 상수: `SITE_URL`, `SITE_TITLE`, `AUTHOR` (사이트명·폰트는 여기가 유일한 원본)
2. `static/robots.txt`의 Sitemap URL
3. `static/og.png` 재생성 (카카오톡 등 공유 카드, 1200x630) · `static/favicon.svg`
4. `deploy.sh`의 rsync 대상 (또는 정적 호스팅에 `public/` 업로드)
5. 글은 `posts/`에 (지금 비어 있음). `drafts/`의 영·일 타이포 견본은 조판 확인용으로 유지
6. 의존: pandoc 단일 바이너리 (v3.10에서 검증)

## 구조

```
posts/        글 원본 (markdown). 파일명 = 슬러그 = URL (소문자 영문·숫자·하이픈만)
drafts/       초안. 평소 빌드에서 제외
template.html 글 페이지 골격 (pandoc 템플릿)
style.css     디자인 전부
build.py      빌드 스크립트 (~220줄, python3 표준 라이브러리만)
static/       그대로 복사되는 파일 (katex/, og.png, favicon.svg, robots.txt, 이미지)
public/       산출물 (생성됨, git 제외)
deploy.sh     빌드 + VPS 배포
```

외부 의존은 둘: **pandoc**(단일 바이너리, `~/.local/bin/pandoc`, v3.10 — 깨지면 같은 버전을 [릴리스](https://github.com/jgm/pandoc/releases)에서 다시 받는다)과 **Google Fonts**(완전히 죽으면 시스템 폰트 폴백으로 읽히지만, 응답이 느린 장애·차단망에서는 첫 페인트가 지연된다 — 그게 거슬리는 날이 오면 woff2를 static/fonts/로 셀프호스팅하면 의존이 하나로 준다).

**동기화 규약 하나**: index 페이지의 머리/꼬리는 build.py의 `PAGE_HEAD`/`PAGE_FOOT`에 template.html과 별도로 존재한다. `<head>` 구조를 바꾸면 둘을 같이 고칠 것. 사이트명·폰트 URL은 build.py 상수가 유일한 원본이다(템플릿엔 변수로 주입).

## 글 쓰기

`posts/my-post.md` 파일 하나 만들면 끝:

```markdown
---
title: "글 제목"
date: 2026-06-12
lang: ko
---

본문. 소제목은 ## 부터. 수식은 $..$, $$..$$ (KaTeX, 셀프호스팅).
```

- `lang`: ko / en / ja — 폰트·행간·줄바꿈이 이걸 따라간다.
- 선택 필드: `updated: 2026-07-01`(수정일 — 페이지·피드·sitemap 반영), `description: "..."`(검색·카카오톡 미리보기 — 쓰는 걸 권장).
- 제목에 콜론이 있으면 따옴표로 감싼다 (`title: "결정: A인가 B인가"`).
- 본문에서 통화 달러는 이스케이프한다 (`5\$`, `\$5`) — 아니면 수식으로 오인된다.
- 글 안의 다른 언어 인용은 `<span lang="ja">…</span>`로 감싸면 폰트·자형·줄바꿈이 따라온다.

```sh
python3 build.py                   # 빌드 (입력 검증 통과 후에만 산출물 교체)
python3 build.py --drafts          # 초안 포함 빌드
python3 -m http.server -d public   # 미리보기 → localhost:8000
./deploy.sh                        # 빌드 + 배포
```

## 헌법

산출물은 셋으로 고정한다 — ①글 페이지 ②목록 ③피드+sitemap. 입력 검증·--drafts·static 복사는 이 셋의 부속이다. 새 산출물·새 입력 형식·새 옵션은 기본 거절. 빌드가 어떤 이유로든 죽으면, 산출물이 순수 HTML이므로 그날부터 손으로 고쳐도 블로그는 계속 산다.

## 설계 결정 (근거 요약)

- **다국어**: 글마다 언어가 다른 혼합 피드. 번역판이 없으므로 hreflang 불필요. 피드가 RSS 2.0이 아니라 **Atom**인 이유는 항목별 `xml:lang`을 Atom만 지원해서다. 수정(updated)의 피드 전파는 최신 20편까지.
- **타이포**: 본문 17px(KRDS·한국 매체 실측 합의값), 한글·일어 행간 1.7, 본문폭 660px(한 줄 30~40자). `keep-all`은 한국어만 — 일본어에 적용하면 줄바꿈이 사라진다. 한글에 justify 금지(하이픈이 동작하지 않아 강이 생긴다). 언어별 CSS는 `body:lang()`에만 건다 — `:lang()`을 모든 요소에 걸면 specificity가 요소 규칙을 전부 이겨버린다.
- **폰트**: IBM Plex 패밀리(Sans KR/JP/라틴/Mono) — 세 언어와 코드가 한 가족. `:lang(ja)`에서 일본 폰트 우선으로 한자 자형을 지킨다. 알려진 트레이드오프: KR 웹폰트의 한자 수록이 적어, 한국어 본문의 희귀 한자는 JP 자형으로 폴백된다.
- **`east_asian_line_breaks`는 일본어 전용**: 한국어에 켜면 하드랩된 줄의 띄어쓰기가 삭제된다.
- **front matter 파서는 둘이다**: 목록·피드는 build.py의 단순 파서, 글 페이지는 pandoc의 YAML 파서. build.py가 갈라질 입력(무인용 콜론, 잘못된 lang/date)을 빌드 전에 거절해서 발산을 막는다.
- **슬러그 영문 강제**: 한글 파일명은 macOS(NFD)/Linux(NFC) 정규화 불일치와 URL 인코딩 문제를 만든다.
- **다크모드**: `prefers-color-scheme`만으로 전환, JS 0.
- **개성은 이식하지 않는다**: 베이스는 중립으로 동결하고, 글쓰기에서 반복되는 형식이 드러나면 그때 시각 장치로 승격한다. CSS 전체가 내 것이므로 언제든 한 줄로 가능하다.

## 운영 메모

- **서버**: `deploy.sh`가 `public/`만 `vps:/srv/data/blog/public/`로 rsync(`--delete`)한다. 서버 public/에 손으로 파일을 두지 말 것 — 다음 배포에서 사라진다.
- **구 Hugo URL 리다이렉트**: 첫 배포 전에 VPS nginx에 한 번만 넣는다 (구 글 URL·피드 구독이 끊기지 않게):
  ```nginx
  location = /index.xml { return 301 /atom.xml; }
  location ~ ^/posts/([A-Za-z0-9-]+)/?$ { return 301 /$1.html; }
  location ~ ^/(en|ja|posts|categories|tags)(/.*)?$ { return 301 /; }
  ```
- **백업**: 소스의 원격 사본이 필수다. VPS에 bare repo를 만들어 push하는 방식이 외부 의존을 늘리지 않는다:
  ```sh
  ssh vps git init --bare /srv/git/blog.git
  git remote add origin vps:/srv/git/blog.git && git push -u origin master
  ```
- **검색 등록**: 네이버 서치어드바이저·구글 서치콘솔에 sitemap(`https://daesik.dev/sitemap.xml`) 제출. 소유 확인 메타태그가 필요하면 template.html과 build.py PAGE_HEAD 두 곳에 넣는다.
- **카카오톡 캐시**: OG 태그를 고친 뒤에는 [카카오 OG 캐시 삭제](https://developers.kakao.com/tool/clear/og)로 비운다.
