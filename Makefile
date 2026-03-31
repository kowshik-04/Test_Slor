.PHONY: up down venv install web demo ping schema index upload-docs upload-file search-docs query facet highlight analysis terms luke explain collections system

VENV := .venv
PYTHON := $(VENV)/bin/python3
PIP := $(VENV)/bin/pip
DOCS_DIR ?= docs
DOC_FILE ?= docs/sample.txt

up:
	docker compose up -d

down:
	docker compose down

venv:
	python3 -m venv $(VENV)

install: venv
	$(PIP) install -r requirements.txt

web: install
	$(PYTHON) app/web_app.py

demo: install
	$(PYTHON) app/solr_lab.py demo

ping:
	$(PYTHON) app/solr_lab.py ping

schema:
	$(PYTHON) app/solr_lab.py schema

index:
	$(PYTHON) app/solr_lab.py index

upload-docs:
	$(PYTHON) app/solr_lab.py upload-dir --path $(DOCS_DIR)

upload-file:
	$(PYTHON) app/solr_lab.py upload-file --path $(DOC_FILE)

search-docs:
	$(PYTHON) app/solr_lab.py query --q "content:solr"

query:
	$(PYTHON) app/solr_lab.py query --q "title:Solr"

facet:
	$(PYTHON) app/solr_lab.py facet

highlight:
	$(PYTHON) app/solr_lab.py highlight --q "description:Lucene"

analysis:
	$(PYTHON) app/solr_lab.py analysis --text "Running runners run"

terms:
	$(PYTHON) app/solr_lab.py terms --field title --prefix l

luke:
	$(PYTHON) app/solr_lab.py luke

explain:
	$(PYTHON) app/solr_lab.py explain --q "description:inverted"

collections:
	$(PYTHON) app/solr_lab.py collections

system:
	$(PYTHON) app/solr_lab.py system
