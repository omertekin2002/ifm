PLACE ?= IFM.rbxl

.PHONY: build watch serve studio-diff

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
