.PHONY: install run test benchmark

install:
	python -m pip install .

run: install
	PYTHONPATH=src python -m yubi_portfolio.main --clients 50 --months 24

test:
	python -m pip install -e '.[dev]'
	PYTHONPATH=src python -m pytest -q

benchmark: install
	PYTHONPATH=src python benchmarks/run_benchmark.py
