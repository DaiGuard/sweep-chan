.PHONY: help doctor graph-validate graph-ready graph-render impact verify verify-changed loop cad-check

PYTHON ?= python3
VERIFY_SCRIPT := .agents/skills/verify-workspace/scripts/verify.py
GRAPH_SCRIPT := .agents/skills/graph-ops/scripts/graph_cli.py
CAD_SCRIPT := .agents/skills/cad-to-sim/scripts/check_cad_links.py

help:
	@echo "RoboSweep 2027 (sweep-chan) Harness / Graph / Loop Commands:"
	@echo "  make doctor          - Check installed toolchains (pio, uv, g++, kicad-cli, ...)"
	@echo "  make graph-validate  - Validate docs/graph/{dependencies,tasks,workflows}.yaml"
	@echo "  make graph-ready     - List tasks ready to start (all dependencies done)"
	@echo "  make graph-render    - Regenerate docs/graph/README.md Mermaid diagrams"
	@echo "  make impact TARGET=x - Show blast radius and recommended verify scopes for TARGET"
	@echo "  make cad-check       - Verify CAD relative symlinks under simulation/assets/"
	@echo "  make verify          - Run full workspace verification (scope=all)"
	@echo "  make verify-changed  - Run graph-scoped verification for currently changed files"
	@echo "  make loop            - Inner Loop check (alias for verify-changed + state recording)"

doctor:
	@$(PYTHON) $(VERIFY_SCRIPT) --doctor

graph-validate:
	@$(PYTHON) $(GRAPH_SCRIPT) validate

graph-ready:
	@$(PYTHON) $(GRAPH_SCRIPT) ready

graph-render:
	@$(PYTHON) $(GRAPH_SCRIPT) render

impact:
	@if [ -z "$(TARGET)" ]; then echo "Usage: make impact TARGET=common/protocol/"; exit 2; fi
	@$(PYTHON) $(GRAPH_SCRIPT) impact "$(TARGET)"

cad-check:
	@$(PYTHON) $(CAD_SCRIPT)

verify:
	@$(PYTHON) $(VERIFY_SCRIPT) --scope all

verify-changed:
	@$(PYTHON) $(VERIFY_SCRIPT) --changed

loop: verify-changed
