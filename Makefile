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

# Each step is skipped if nothing it reads or wrote has changed. FORCE=1 runs them all.
WEB_CACHE ?= $(HOME)/.cache/ifm-dem
web-model:
	tools/if-changed.sh npm web/package.json web/package-lock.json --out web/node_modules/.package-lock.json -- npm --prefix web ci --no-fund --no-audit
	tools/if-changed.sh convert web/build/convert.py tools/campus/looks.py tools/campus/floor_surface.py tools/campus/ramps.json assets/looks.json assets/tree-manifest.json \
		studio/uploads/models studio/uploads/trees/Trees.glb studio/uploads/trees/v2 $(WEB_CACHE)/terrain-built.json $(WEB_CACHE)/wide/cover.json --out web/.raw -- $(WEB_PYTHON) -I web/build/convert.py $(WEB_CACHE)
	tools/if-changed.sh pack web/.raw web/build/pack.mjs web/src/cars.js web/package-lock.json studio/uploads/vehicles --out web/public/model web/public/licenses.txt -- npm --prefix web run pack

# Invisible floors and walls for Roblox, from the packed model, then compared with what is drawn.
collision:
	tools/heavy.sh --need 1200 --without-studio node --max-old-space-size=2200 tools/campus/collision.mjs
	tools/heavy.sh --need 600 node tools/campus/collision.test.mjs

web-deploy: web
	sh web/build/deploy.sh
