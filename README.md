# blog-daesik

https://daesiklab.github.io — pandoc + build.py 한 파일.

## 흐름

```
~/writing/            대충 메모. 아무 규칙 없음
     │  다듬을 만하면
     ▼
drafts/<id>/          python3 build.py new 제목
  index.md            본문 + 그림을 여기로
  그림.png            python3 build.py --drafts 로 미리보기
     │  다 됐으면
     ▼
posts/<id>/           mv drafts/<id> posts/
     │
     ▼
daesiklab.github.io   python3 build.py deploy
```

- `~/writing`, `drafts/`는 git에 없음 → PC 백업 필수
- `posts/`는 커밋됨 (공개 저장소)
- 글 하나 = 폴더 하나. 그림은 그 폴더에 두고 `![](그림.png)`
- 주소는 `/<id>/`. 제목을 바꿔도 안 바뀜
- `id`, `hash`, `updated`는 빌드가 알아서 적음. 본문이 바뀐 날이 `updated`
- 목록은 최근 변경순

## 명령

```sh
python3 build.py new 제목          # drafts/<id>/index.md
python3 build.py --drafts          # 초안 포함 빌드
python3 -m http.server -d public   # 미리보기 localhost:8000
python3 build.py deploy            # 빌드 + push + pages 브랜치
```

문법은 WRITING.md.

## 구조

```
build.py   전부 (CSS, 템플릿 포함)
posts/     공개 글
drafts/    초안 (gitignore)
static/    그대로 복사됨 (옛 주소 리다이렉트 등)
public/    빌드 결과
```

의존: pandoc. 수식 있는 글만 KaTeX CDN.
