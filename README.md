# 한 호수(號數) — 미니멀 다국어 블로그

심플하고 보기 편한 다국어(한·영·일) 정적 블로그. **시스템은 build.py 한 파일**이고 레포는 전부 텍스트다 — 디자인(CSS)·템플릿·빌드·배포가 그 안에 있고, 산출물은 순수 HTML이라 빌드가 죽어도 손으로 고치면 블로그는 산다.

디자인 문법 **한 호수**: 사이트 전체에 활자 크기가 사실상 하나(17px). 제목도 본문 크기이고, 위계는 굵기(400/700)·농담(ink/ink-soft)·여백으로만 말한다. 유일한 예외는 모노(날짜·코드)의 광학 보정 0.94em.

```
build.py   시스템 전부 (상수·CSS도 이 안)
posts/     글. 파일명 = 슬러그 = URL (소문자 영문·숫자·하이픈)
drafts/    초안 — 만들면 --drafts 빌드에서만 보임 (선택)
static/    이미지·og.png — 필요할 때 만들면 그대로 복사됨 (선택)
public/    산출물 (생성됨)
```

의존: pandoc 단일 바이너리(v3.10 검증) + 웹폰트·KaTeX CDN(죽어도 글은 시스템 폰트로 읽힌다).

## 쓰기

```markdown
---
title: "글 제목"            # 콜론 있으면 따옴표 필수
date: 2026-06-12
lang: ko                    # ko | en | ja — 폰트·행간·줄바꿈이 따라감
---

본문. 소제목은 ## 부터. 수식 $..$ (KaTeX). 통화 $는 \$로 이스케이프.
다른 언어 인용은 <span lang="ja">…</span>. 이미지는 static/에 두고 ![](/파일명).
```

```sh
python3 build.py            # 빌드 (검증 통과 후에만 산출물 교체)
python3 build.py --drafts   # 초안 포함
python3 -m http.server -d public   # 미리보기
python3 build.py deploy     # 소스 push + public/을 pages 브랜치로
```

**last-updated는 자동**: 발행 후 다른 날 고치면 git 이력에서 감지해 페이지·피드·sitemap에 붙는다. `updated:` 필드를 쓰면 그게 우선.

## 헌법

산출물은 셋 — ①글 페이지 ②목록 ③피드+sitemap. 새 산출물·새 옵션은 기본 거절.

## 새 사이트 체크리스트

1. build.py 상단 상수 (SITE_URL·SITE_TITLE·AUTHOR)
2. (선택) 공유 카드: `static/og.png`(1200×630)를 두면 og:image가 자동으로 붙는다
3. Codeberg: repo 만들고 `git remote add origin …` → `python3 build.py deploy`
   - Pages는 public repo만 서빙. 초안을 숨기려면 소스는 private, 산출물만 별도 public repo로: `PAGES_REPO=… python3 build.py deploy`
   - 커스텀 도메인: pages 브랜치 루트 `.domains` 파일 + CNAME
4. 네이버 서치어드바이저·구글 서치콘솔에 `SITE_URL/sitemap.xml` 제출

## 설계 근거 (요약)

타이포: 한글 17px·행간 1.7·한 줄 30~40자(660px). keep-all은 한국어만(일본어에 켜면 줄바꿈 소실), justify 금지(한글 하이픈 무동작), 언어별 CSS는 body:lang()에만(전역 :lang은 specificity로 요소 규칙을 이김). east_asian_line_breaks는 일본어 전용(한국어 하드랩 띄어쓰기 파괴). 피드는 Atom(항목별 xml:lang은 Atom만 지원, 전파는 최신 20편). 슬러그 영문 강제(한글 파일명은 NFC/NFD·URL 문제). 다크모드는 prefers-color-scheme만, JS 0.
