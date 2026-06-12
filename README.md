# 한 호수(號數) — 미니멀 다국어 블로그

심플하고 보기 편한 다국어(한·영·일) 정적 블로그 시스템. 시스템 전체가 이 문서 하나로 설명된다.

디자인 문법은 **한 호수**: 사이트 전체에 활자 크기가 사실상 하나(17px)다. 제목도 본문과 같은 크기이고, 위계는 굵기(400/700)·농담(ink/ink-soft)·여백 세 축으로만 말한다 — 목판본이 책 전체를 한 호수로 새기고 높임은 자리로 표시했던 원리. 멀리서 보면 페이지가 균질한 잿빛 직물이 된다.

## 새 사이트에 쓸 때 바꿀 것

1. `build.py` 상단 상수: `SITE_URL`, `SITE_TITLE`, `AUTHOR` (사이트명·폰트는 여기가 유일한 원본)
2. `static/robots.txt`의 Sitemap URL
3. `static/og.png` 재생성 (카카오톡 등 공유 카드, 1200x630) · `static/favicon.svg`
4. `deploy.sh` — Codeberg Pages 기준 (아래 운영 메모). 다른 호스팅이면 `public/`을 올리는 한 줄로 교체
5. 글은 `posts/`에 (지금 비어 있음). `drafts/`의 영·일 타이포 견본은 조판 확인용으로 유지
6. 의존: pandoc 단일 바이너리 (v3.10에서 검증)

## 구조

```
posts/        글 원본 (markdown). 파일명 = 슬러그 = URL (소문자 영문·숫자·하이픈만)
drafts/       초안. 평소 빌드에서 제외
template.html 글 페이지 골격 (pandoc 템플릿)
style.css     디자인 전부
build.py      빌드 스크립트 (~270줄, python3 표준 라이브러리만)
static/       그대로 복사되는 파일 (katex/, og.png, favicon.svg, robots.txt, 이미지)
public/       산출물 (생성됨, git 제외)
deploy.sh     빌드 + Codeberg Pages 배포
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
- **last-updated는 자동**: 글을 발행 후 다른 날 고치면 git 이력에서 감지해 "updated YYYY-MM-DD"가 페이지·피드·sitemap에 붙는다 (첫 커밋은 '씀'이지 '고침'이 아니므로 새 글엔 안 붙는다). 손으로 적은 `updated:` 필드가 있으면 그게 우선.
- 선택 필드: `description: "..."`(검색·카카오톡 미리보기 — 쓰는 걸 권장).
- 제목에 콜론이 있으면 따옴표로 감싼다 (`title: "결정: A인가 B인가"`).
- 본문에서 통화 달러는 이스케이프한다 (`5\$`, `\$5`) — 아니면 수식으로 오인된다.
- 글 안의 다른 언어 인용은 `<span lang="ja">…</span>`로 감싸면 폰트·자형·줄바꿈이 따라온다.

```sh
python3 build.py                   # 빌드 (입력 검증 통과 후에만 산출물 교체)
python3 build.py --drafts          # 초안 포함 빌드
python3 -m http.server -d public   # 미리보기 → localhost:8000
./deploy.sh                        # 빌드 + 소스 push + Pages 배포
```

## 헌법

산출물은 셋으로 고정한다 — ①글 페이지 ②목록 ③피드+sitemap. 입력 검증·--drafts·static 복사·git에서 읽는 updated는 이 셋의 부속이다. 새 산출물·새 입력 형식·새 옵션은 기본 거절. 빌드가 어떤 이유로든 죽으면, 산출물이 순수 HTML이므로 그날부터 손으로 고쳐도 블로그는 계속 산다.

## 설계 결정 (근거 요약)

- **한 호수**: 크기 위계의 폐지. 어떤 심플 블로그(bear, danluu, sivers)도 끝까지 버리지 않는 "큰 제목" 관습을 제거 — 첫눈엔 잘 짜인 조용한 페이지, 두 번째에 "제목이 본문과 같은 크기인데 헤맨 적이 없네"가 온다. IBM Plex의 400/700 대비는 한글·한자에서 획 밀도가 확 바뀌어 크기 없이도 또렷하다. 유일한 크기 예외는 모노(날짜·코드)의 광학 보정 0.94em — 위계가 아니라 회색도 맞춤. 알려진 비용: h3 이하 깊은 위계가 필요한 긴 기술 글에서는 스캔이 한 박자 느려진다(h3는 굵기+농담으로 구분).
- **다국어**: 글마다 언어가 다른 혼합 피드. 번역판이 없으므로 hreflang 불필요. 피드가 RSS 2.0이 아니라 **Atom**인 이유는 항목별 `xml:lang`을 Atom만 지원해서다. 수정(updated)의 피드 전파는 최신 20편까지.
- **타이포 수치**: 본문 17px(KRDS·한국 매체 실측 합의값), 한글·일어 행간 1.7, 본문폭 660px(한 줄 30~40자). `keep-all`은 한국어만 — 일본어에 적용하면 줄바꿈이 사라진다. 한글에 justify 금지(하이픈이 동작하지 않아 강이 생긴다). 언어별 CSS는 `body:lang()`에만 건다 — `:lang()`을 모든 요소에 걸면 specificity가 요소 규칙을 전부 이겨버린다.
- **폰트**: IBM Plex 패밀리(Sans KR/JP/라틴/Mono) — 세 언어와 코드가 한 가족. `:lang(ja)`에서 일본 폰트 우선으로 한자 자형을 지킨다. 알려진 트레이드오프: KR 웹폰트의 한자 수록이 적어, 한국어 본문의 희귀 한자는 JP 자형으로 폴백된다.
- **`east_asian_line_breaks`는 일본어 전용**: 한국어에 켜면 하드랩된 줄의 띄어쓰기가 삭제된다.
- **front matter 파서는 둘이다**: 목록·피드는 build.py의 단순 파서, 글 페이지는 pandoc의 YAML 파서. build.py가 갈라질 입력(무인용 콜론, 잘못된 lang/date)을 빌드 전에 거절해서 발산을 막는다.
- **updated는 git이 안다**: 손으로 관리하는 수정일은 잊힌다(기억력을 믿지 않는 설계). `git log` 1회 호출로 글별 '고친 날들'을 모으고, rename은 alias 사슬로 추적한다(`--follow`의 O(글×커밋) 비용 회피). git이 없으면 조용히 생략 — 빌드는 실패하지 않는다.
- **슬러그 영문 강제**: 한글 파일명은 macOS(NFD)/Linux(NFC) 정규화 불일치와 URL 인코딩 문제를 만든다.
- **다크모드**: `prefers-color-scheme`만으로 전환, JS 0.

## 운영 메모 — Codeberg Pages

- **구조**: 소스는 main 브랜치, 사이트는 `pages` 브랜치(Codeberg Pages가 자동 서빙). `deploy.sh`가 빌드 → 소스 push → `public/`을 pages 브랜치로 force-push(단일 커밋 스냅숏 — 이력은 main이 가진다).
- **주소**: repo 이름이 `pages`면 `https://USER.codeberg.page/`, 그 외엔 `https://USER.codeberg.page/REPO/`. 커스텀 도메인은 pages 브랜치 루트에 `.domains` 파일(한 줄에 도메인 하나) + DNS에서 `USER.codeberg.page`로 CNAME.
- **초안 노출 주의**: Pages는 public repo만 서빙한다. 소스 repo가 public이면 `drafts/`도 공개된다 — 초안을 숨기려면 소스는 private repo에 두고, 산출물만 별도 public repo로: `PAGES_REPO=git@codeberg.org:USER/pages.git ./deploy.sh`.
- **탈출 비용 0**: Codeberg가 사라져도 `public/`은 순수 정적 파일이라 아무 서버에나 rsync 한 줄로 이주 가능.
- **검색 등록**: 네이버 서치어드바이저·구글 서치콘솔에 sitemap(`SITE_URL/sitemap.xml`) 제출. 소유 확인 메타태그가 필요하면 template.html과 build.py PAGE_HEAD 두 곳에 넣는다.
- **카카오톡 캐시**: OG 태그를 고친 뒤에는 [카카오 OG 캐시 삭제](https://developers.kakao.com/tool/clear/og)로 비운다.
