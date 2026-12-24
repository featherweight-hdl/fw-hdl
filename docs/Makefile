# Build the fw-hdl docs. Run under the workspace env:
#   direnv exec . make -C docs html     (from packages/fw-hdl)
SPHINXBUILD ?= sphinx-build
SPHINXOPTS  ?=

html:
	$(SPHINXBUILD) -b html $(SPHINXOPTS) . _build/html

clean:
	rm -rf _build

.PHONY: html clean
