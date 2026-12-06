.PHONY: run test local
run:            ## one command: build container (runs tests) then demo + benchmark
	docker build -t yubi-bond-pricer . && docker run --rm yubi-bond-pricer
test:
	PYTHONPATH=src python -m pytest -q
local:
	PYTHONPATH=src python -m bondpricer
