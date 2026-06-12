#!/bin/bash
# build + deploy — Codeberg Pages
# 산출물 public/을 PAGES_REPO의 pages 브랜치로 민다 (매번 단일 커밋으로 force-push —
# 이력은 소스 repo가 가지므로 pages 브랜치는 스냅숏이면 충분하다).
# 소스 repo를 private으로 두려면 PAGES_REPO를 별도의 public repo로 지정:
#   PAGES_REPO=git@codeberg.org:USER/pages.git ./deploy.sh
set -e
cd "$(dirname "$0")"
PAGES_REPO=${PAGES_REPO:-$(git remote get-url origin)}

python3 build.py
git push origin HEAD   # 소스 + 백업

TMP=$(mktemp -d)
cp -r public/. "$TMP"/
git -C "$TMP" init -q -b pages
git -C "$TMP" add -A
git -C "$TMP" commit -qm "deploy"
git -C "$TMP" push -qf "$PAGES_REPO" pages
rm -rf "$TMP"
echo "deployed."
