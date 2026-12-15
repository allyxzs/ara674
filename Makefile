.PHONY: build test demo grafico serve assets check clean

build:
	python3 -m compileall -q src bin/ara674
	./bin/ara674 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara674 demo

grafico:
	./bin/ara674 grafico assets/grafico.svg

serve:
	./bin/ara674 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara674 demo > /dev/null
	./bin/ara674 consultar exemplo/produtos.csv --filtro "categoria=papelaria" --filtro "preco>=10" --ordenar -preco --pagina 1 --por-pagina 2 > /dev/null
	./bin/ara674 grafico /tmp/grafico-674.svg
	diff assets/grafico.svg /tmp/grafico-674.svg

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
