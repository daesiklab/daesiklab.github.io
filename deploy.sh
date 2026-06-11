#!/bin/bash
# build + deploy daesik.dev
set -e
cd "$(dirname "$0")"
python3 build.py
rsync -avz --delete public/ vps:/srv/data/blog/public/
echo "deployed."
