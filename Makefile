.PHONY: run test
run:
	PYTHONPATH=src python -m yubi_portfolio.main --clients 50 --months 24

test:
	PYTHONPATH=src python -m pytest -q
