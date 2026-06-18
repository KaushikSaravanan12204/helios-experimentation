PY ?= python3
VENV ?= ../.venv
BIN := $(VENV)/bin

.PHONY: setup test demo analyze java-test go-test r-test verify clean

setup:
	$(BIN)/python -m pip install -e . -e ../shared/forge

test:
	$(BIN)/python -m pytest tests -q

demo:
	$(BIN)/python -m xp demo --config experiments/checkout_button_v3.json --seed 7 --n 40000 --lift 0.08

analyze:
	$(BIN)/python -m xp analyze --config experiments/checkout_button_v3.json --warehouse ../03-lakehouse/.data/warehouse.duckdb

java-test:
	cd java && mvn -q -B test

go-test:
	cd go && go test ./...

r-test:
	cd r && Rscript -e "library(testthat); test_dir('tests/testthat')"

verify: test java-test go-test

clean:
	rm -rf .data java/out java/target go/bin
