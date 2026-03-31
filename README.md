# Apache Solr + Lucene Learning Lab

This project gives you a **hands-on playground** to understand:
- Solr indexing and querying
- Lucene inverted index concepts
- Most commonly used Solr REST APIs
- Relevance debugging and text analysis pipeline

## 1) What You Are Building

A local Solr application with:
- A running Solr node in Docker (`books` collection)
- A Python app that calls Solr REST APIs
- A sample dataset (`data/books.json`)
- Commands to run each API independently

## 2) Quick Start

### Prerequisites
- Docker Desktop
- Python 3.10+

### Run

```bash
make up
make install
make demo
```

`make install` creates a local virtual environment (`.venv`) and installs dependencies there.

Open Solr Admin UI:
- http://localhost:8983/solr/

Open Visual Learning UI:
- http://localhost:5050/

Stop later:

```bash
make down
```

## 3) Lucene Inverted Index in Simple Terms

When you index a document, Lucene does:
1. Tokenization: split text into tokens
2. Normalization: lowercase, remove punctuation, etc.
3. Filtering: stemming, stopwords, synonyms (if configured)
4. Build inverted index: map from **term -> list of docs containing term**

Classic forward view:
- Doc1: "solr lucene"
- Doc2: "lucene index"

Inverted view:
- solr -> [Doc1]
- lucene -> [Doc1, Doc2]
- index -> [Doc2]

That is why full-text search is fast.

## 4) REST APIs Demonstrated

These are covered by `app/solr_lab.py`:

### Core collection APIs
- `GET /solr/{collection}/admin/ping`
- `POST /solr/{collection}/update?commit=true`
- `GET /solr/{collection}/select`

### Schema APIs
- `POST /solr/{collection}/schema` (`add-field`)

### Analysis + index internals APIs
- `GET /solr/{collection}/analysis/field`
- `GET /solr/{collection}/terms`
- `GET /solr/{collection}/admin/luke`

### Relevance and explainability
- `GET /solr/{collection}/select?debugQuery=true`

### Admin APIs
- `GET /solr/admin/collections?action=LIST`
- `GET /solr/{collection}/admin/system`

## 5) Run APIs One by One

```bash
make ping
make schema
make index
make query
make facet
make highlight
make analysis
make terms
make luke
make explain
make collections
make system
```

## 5.1) Upload PDFs and Documents

Put files inside [docs/sample.txt](docs/sample.txt) folder (you can add your own files).

Supported file types currently:
- `.pdf`
- `.docx`
- `.txt`, `.md`, `.csv`, `.log`, `.json`

No-command browser flow:
1. Run `make up`
2. Run `make web`
3. Open http://localhost:5050/
4. Use upload/search/analyzer/inverted-index panels in the UI

Index all files in `docs/`:

```bash
make upload-docs
```

Index all files in your own folder:

```bash
make upload-docs DOCS_DIR="/absolute/path/to/your/folder"
```

Index one file:

```bash
make upload-file
```

Index one specific file:

```bash
make upload-file DOC_FILE="/absolute/path/to/your/file.pdf"
```

Search inside uploaded document content:

```bash
make search-docs
python3 app/solr_lab.py query --q "content:lucene"
python3 app/solr_lab.py highlight --q "content:inverted"
```

You can also pass a custom path:

```bash
python3 app/solr_lab.py upload-file --path /absolute/path/to/file.pdf
python3 app/solr_lab.py upload-dir --path /absolute/path/to/folder
```

## 6) Suggested Learning Order

1. `make schema` and inspect fields in Admin UI
2. `make index` then `make query`
3. `make analysis` to see tokenization/stemming
4. `make terms` and `make luke` for index internals
5. `make explain` for relevance scoring details
6. Try your own queries with:

```bash
python3 app/solr_lab.py query --q "title:Lucene AND in_stock:true"
```

## 7) About "All Solr APIs"

Solr has many APIs across:
- collection management
- schema/config
- query parsers/components
- replication/cloud internals
- metrics and security

This lab focuses on the most important APIs for understanding Solr and Lucene deeply.
After mastering this, you can extend into:
- JSON Request API (`/query`)
- More complex faceting and aggregations
- Suggesters/spellcheck
- SolrCloud APIs (`CLUSTERSTATUS`, shard operations)

## 8) File Structure

```text
.
├── app/
│   └── solr_lab.py
├── data/
│   └── books.json
├── docker-compose.yml
├── Makefile
├── requirements.txt
└── README.md
```

## 9) Troubleshooting

- If Solr is not ready yet, wait 10-20 seconds then retry.
- If schema fields already exist, the script prints the 400 response and continues.
- If `make install` fails due to Python setup issues, recreate venv and retry:

```bash
rm -rf .venv
make install
```

- If a file is skipped during upload, the script prints the exact reason (unsupported file type, empty content, parse error).
- Legacy `.doc` is not supported in this basic app. Use `.docx` or convert `.doc` to PDF/DOCX first.
- If `http://localhost:5050/` does not open, ensure `make web` is running in a terminal.
