.PHONY: setup verify verify-fast test typecheck benchmark examples scada-check release-check workbench gui

PYTHON ?= python3

setup:
	bash scripts/setup_dev_hooks.sh

verify:
	$(PYTHON) scripts/verify_before_push.py

verify-fast:
	$(PYTHON) scripts/verify_before_push.py --fast

test:
	$(PYTHON) -m unittest discover -s tests -v

typecheck:
	mypy --ignore-missing-imports modules/*/*.py scripts/*.py vendor-drivers/*.py examples/*.py tests/*.py

benchmark:
	$(PYTHON) scripts/wirebus_cli.py benchmark

examples:
	$(PYTHON) scripts/wirebus_cli.py examples

scada-check:
	$(PYTHON) scripts/scada_health_check.py

release-check:
	$(PYTHON) scripts/release_manager.py check

workbench:
	$(PYTHON) scripts/wirebus_workbench.py --port 8765

gui:
	$(PYTHON) scripts/wirebus_workbench.py --port 8765 --open
