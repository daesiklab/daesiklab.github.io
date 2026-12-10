python3 build.py new 제목     # ~/writing/<id>/index.md
python3 build.py --drafts
python3 -m http.server -d public
python3 build.py deploy

draft: true    # 맨 위에 넣으면 안 올라감

---

## 소제목

**굵게** *기울임* `코드`

[링크](https://example.com)

- 목록
- 목록

> 인용

각주[^1]

[^1]: 각주 내용

```python
print("hello")
```

![캡션](그림.png)    # 그림은 글 폴더에

$e^{i\pi} + 1 = 0$

---

https://commonmark.org/help/tutorial/
