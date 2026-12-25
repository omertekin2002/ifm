PLACE ?= IFM.rbxl

.PHONY: build watch serve studio-diff web web-model web-deploy collision

WEB_PYTHON ?= $(HOME)/.cache/ifm-dem/venv/bin/python

build:
	@mkdir -p build
	rojo build default.project.json -o build/IFM.rbxl

watch:
	@mkdir -p build
	rojo build default.project.json -o build/IFM.rbxl --watch

serve:
	rojo serve live.project.json --address 127.0.0.1 --port 34872

# Run syncback on a copy so a saved place can never overwrite local edits.
studio-diff:
	@set -eu; \
	tmp=$$(mktemp -d); \
	trap 'rm -rf "$$tmp"' EXIT; \
	cp -R default.project.json src "$$tmp/"; \
	rojo syncback "$$tmp/default.project.json" --input "$(PLACE)" --non-interactive; \
	diff -ruN -x '*.meta.json' -x .DS_Store src "$$tmp/src" || test $$? -eq 1

# The web page: same model files as Roblox, packed for the browser. Output in web/dist.
web: web-model
	cd web && npm run build

web-model:
	$(WEB_PYTHON) -I web/build/convert.py
	cd web && npm ci --no-fund --no-audit && npm run pack

# Invisible floors and walls for Roblox, from the packed model, then compared with what is drawn.
collision:
	tools/heavy.sh --need 1200 --without-studio node --max-old-space-size=2200 tools/campus/collision.mjs
	tools/heavy.sh --need 600 node tools/campus/collision.test.mjs

web-deploy: web
	sh web/build/deploy.sh
