
#!/usr/bin/env bash

sphinx-apidoc -f -o ./rst_source/api/auto ../src/VeraGridEngine --tocfile modules \
  '**/__pycache__' '**/setup.py'

#sphinx-build -b html -E . _build/html
sphinx-build -b html . build/html
#sphinx-build -b latex -E . _build/latex
#pdflatex -interaction=nonstopmode _build/latex
