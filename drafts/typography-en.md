---
title: "Typography specimen — English"
date: 2026-06-12
lang: en
description: "A test post exercising every element this blog can render."
---

This is a draft that exists to exercise the reading experience. It will never be published; it lives in `drafts/` and only appears with `--drafts`. A paragraph should be comfortable to read at seventeen pixels with a line height of one point six, and a line should hold roughly sixty to seventy characters before it wraps[^1].

## Structure

Headings start at level two, since the post title owns level one. Body text is IBM Plex Sans; code is IBM Plex Mono. Here is an unordered list:

- The first item is short.
- The second item is long enough to wrap onto a second line, so that we can confirm the hanging indentation looks right when it does.
- The third has a nested level:
  - like this one,
  - and this one.

### A smaller heading

Inline elements: *emphasis*, **strong emphasis**, a [link to the feed](/atom.xml), and `inline code`. Numbers in Plex: 0123456789.

> A blockquote should recede politely — quieter in color, with a hairline at its left — while remaining perfectly legible.

```python
def build(posts):
    """Monochrome highlighting: structure via weight, not color."""
    for p in sorted(posts, key=lambda p: p["date"], reverse=True):
        render(p)  # one file in, one file out
```

Math, rendered by self-hosted KaTeX only on pages that need it: inline $e^{i\pi} + 1 = 0$, and display:

$$\nabla \cdot \mathbf{E} = \frac{\rho}{\varepsilon_0}$$

| Column | Meaning |
|--------|---------|
| `date` | ISO 8601, used for sorting |
| `lang` | `ko`, `en`, or `ja` |

A final paragraph closes the specimen. If everything above reads effortlessly, the typography is doing its job.

[^1]: Footnotes gather at the bottom, slightly smaller and softer than body text.
