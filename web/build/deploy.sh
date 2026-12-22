#!/bin/sh
# Publishes web/dist as the only commit of the gh-pages branch, so that old model files don't pile up in the repository.
set -eu
cd "$(dirname "$0")/.."
for f in dist/index.html dist/model/scene.json dist/licenses.txt; do
  test -f "$f" || { echo "missing $f: run make web first" >&2; exit 1; }
done
# the page links to this repository: publish only what is in it
test -z "$(git status --porcelain)" || { echo "commit your changes first" >&2; exit 1; }
git fetch -q origin
test -n "$(git branch -r --contains HEAD)" || { echo "push your commit first" >&2; exit 1; }
remote=$(git remote get-url origin)
source=$(git rev-parse --short HEAD)
name=$(git config user.name) email=$(git config user.email)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -R dist/. "$tmp"
touch "$tmp/.nojekyll"
cd "$tmp"
git init -q -b gh-pages
git add -A
git -c user.name="$name" -c user.email="$email" commit -q -m "Web model from $source"
git push -q --force "$remote" gh-pages
echo "pushed gh-pages from $source"
