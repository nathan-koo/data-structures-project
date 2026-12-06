.PHONY: demo real test bootstrap loc

demo:
	python3 smartparlay.py data/kc_buf_wk11.json

real:
	python3 smartparlay.py data/nyj_kc_wk9.json

test:
	python3 -m unittest discover -s tests -t . -v

bootstrap:
	python3 bootstrap.py

loc:
	@wc -l smartparlay.py bootstrap.py tests/test_smartparlay.py
