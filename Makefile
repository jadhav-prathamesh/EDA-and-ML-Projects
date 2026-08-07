# One-command pipeline runner. Usage:  make all
PYTHON ?= python3

all: pipeline tests

pipeline:
	$(PYTHON) scripts/01_prepare.py
	$(PYTHON) scripts/02_sql_analysis.py
	$(PYTHON) scripts/03_rfm.py
	$(PYTHON) scripts/05_cohort.py
	$(PYTHON) scripts/04_dashboard.py

tests:
	$(PYTHON) -m pytest tests/ -v

clean:
	rm -rf output/analytics.db output/clean output/dq_report.txt

.PHONY: all pipeline tests clean