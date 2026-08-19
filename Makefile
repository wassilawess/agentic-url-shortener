install:
	python -m pip install -e .

test:
	pytest -q

run:
	uvicorn app.main:app --reload

scenarios:
	python -m scripts.run_scenarios
