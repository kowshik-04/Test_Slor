#!/usr/bin/env python3
"""Interactive Solr learning lab.

This script demonstrates core Solr/Lucene concepts through real REST API calls.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import requests
from docx import Document
from pypdf import PdfReader

DEFAULT_BASE_URL = "http://localhost:8983/solr"
DEFAULT_COLLECTION = "books"
DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "books.json"
DEFAULT_DOCS_DIR = Path(__file__).resolve().parents[1] / "docs"


class SolrLab:
    def __init__(self, base_url: str, collection: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.collection = collection

    @property
    def collection_url(self) -> str:
        return f"{self.base_url}/{self.collection}"

    def _print(self, title: str, payload: Any) -> None:
        print(f"\n=== {title} ===")
        print(json.dumps(payload, indent=2, ensure_ascii=True))

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        response = requests.get(path, params=params, timeout=20)
        response.raise_for_status()
        return response.json()

    def _post(self, path: str, body: Any, params: dict[str, Any] | None = None) -> dict[str, Any]:
        response = requests.post(path, json=body, params=params, timeout=20)
        response.raise_for_status()
        if response.text:
            return response.json()
        return {"status": "ok"}

    def ping(self) -> None:
        payload = self._get(f"{self.collection_url}/admin/ping")
        self._print("Ping", payload)

    def define_schema(self) -> None:
        fields = [
            {"name": "id", "type": "string", "stored": True, "indexed": True, "required": True},
            {"name": "title", "type": "text_general", "stored": True, "indexed": True},
            {"name": "author", "type": "text_general", "stored": True, "indexed": True},
            {"name": "category", "type": "string", "stored": True, "indexed": True},
            {"name": "price", "type": "pdouble", "stored": True, "indexed": True},
            {"name": "published_year", "type": "pint", "stored": True, "indexed": True},
            {"name": "in_stock", "type": "boolean", "stored": True, "indexed": True},
            {"name": "description", "type": "text_general", "stored": True, "indexed": True},
            {"name": "content", "type": "text_general", "stored": True, "indexed": True},
            {"name": "source_file", "type": "string", "stored": True, "indexed": True},
            {"name": "file_type", "type": "string", "stored": True, "indexed": True},
        ]

        for field in fields:
            try:
                payload = self._post(
                    f"{self.collection_url}/schema",
                    {"add-field": field},
                )
                self._print(f"Add field: {field['name']}", payload)
            except requests.HTTPError as exc:
                # Safe to continue for existing fields in repeat runs.
                if exc.response is not None and exc.response.status_code == 400:
                    message = exc.response.json()
                    self._print(f"Field exists or invalid ({field['name']})", message)
                else:
                    raise

    def index_documents(self, data_file: Path = DATA_FILE) -> None:
        docs = json.loads(data_file.read_text(encoding="utf-8"))
        payload = self._post(
            f"{self.collection_url}/update",
            docs,
            params={"commit": "true"},
        )
        self._print("Index documents", payload)

    def query(self, q: str = "*:*", rows: int = 10) -> None:
        payload = self._get(
            f"{self.collection_url}/select",
            {
                "q": q,
                "rows": rows,
                "wt": "json",
            },
        )
        self._print(f"Query: {q}", payload)

    def faceting(self) -> None:
        payload = self._get(
            f"{self.collection_url}/select",
            {
                "q": "*:*",
                "rows": 0,
                "facet": "true",
                "facet.field": "category",
                "facet.range": "price",
                "f.price.facet.range.start": 30,
                "f.price.facet.range.end": 70,
                "f.price.facet.range.gap": 10,
                "wt": "json",
            },
        )
        self._print("Faceting", payload)

    def highlighting(self, q: str = "description:Lucene") -> None:
        payload = self._get(
            f"{self.collection_url}/select",
            {
                "q": q,
                "hl": "true",
                "hl.fl": "description,title,content",
                "wt": "json",
            },
        )
        self._print("Highlighting", payload)

    def _extract_text(self, file_path: Path) -> str:
        extension = file_path.suffix.lower()

        if extension == ".pdf":
            reader = PdfReader(str(file_path))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages).strip()

        if extension == ".docx":
            document = Document(str(file_path))
            paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
            return "\n".join(paragraphs).strip()

        if extension in {".txt", ".md", ".csv", ".log", ".json"}:
            return file_path.read_text(encoding="utf-8", errors="ignore").strip()

        raise ValueError(f"Unsupported file type: {extension} ({file_path.name})")

    def _doc_id(self, file_path: Path) -> str:
        stat = file_path.stat()
        raw = f"{file_path.resolve()}::{stat.st_mtime_ns}::{stat.st_size}".encode("utf-8")
        digest = hashlib.sha1(raw).hexdigest()
        return f"doc-{digest}"

    def upload_file(self, file_path: Path) -> None:
        self.upload_directory(file_path.parent, exact_file=file_path)

    def upload_directory(self, docs_dir: Path = DEFAULT_DOCS_DIR, exact_file: Path | None = None) -> None:
        self.define_schema()

        if exact_file is not None:
            files = [exact_file]
        else:
            files = [p for p in docs_dir.rglob("*") if p.is_file()]

        if not files:
            self._print("Upload documents", {"status": "no_files", "directory": str(docs_dir)})
            return

        docs: list[dict[str, Any]] = []
        skipped: list[dict[str, str]] = []

        for file_path in files:
            try:
                text = self._extract_text(file_path)
                if not text:
                    skipped.append({"file": str(file_path), "reason": "empty_content"})
                    continue

                docs.append(
                    {
                        "id": self._doc_id(file_path),
                        "title": file_path.stem,
                        "author": "",
                        "category": "document",
                        "in_stock": True,
                        "description": f"Uploaded file {file_path.name}",
                        "content": text,
                        "source_file": str(file_path),
                        "file_type": file_path.suffix.lower().lstrip("."),
                    }
                )
            except Exception as exc:  # pylint: disable=broad-except
                skipped.append({"file": str(file_path), "reason": str(exc)})

        if docs:
            payload = self._post(
                f"{self.collection_url}/update",
                docs,
                params={"commit": "true"},
            )
            self._print(
                "Upload documents",
                {
                    "status": "indexed",
                    "indexed_count": len(docs),
                    "skipped_count": len(skipped),
                    "update_response": payload,
                    "skipped": skipped,
                },
            )
            return

        self._print(
            "Upload documents",
            {
                "status": "nothing_indexed",
                "indexed_count": 0,
                "skipped_count": len(skipped),
                "skipped": skipped,
            },
        )

    def terms(self, field: str = "title", prefix: str = "s") -> None:
        payload = self._get(
            f"{self.collection_url}/terms",
            {
                "terms": "true",
                "terms.fl": field,
                "terms.prefix": prefix,
                "terms.limit": 20,
                "wt": "json",
            },
        )
        self._print(f"Terms API ({field}, prefix={prefix})", payload)

    def luke(self) -> None:
        payload = self._get(
            f"{self.collection_url}/admin/luke",
            {
                "numTerms": 15,
                "wt": "json",
            },
        )
        self._print("Luke API", payload)

    def analysis(self, text: str = "Running runners run", field_type: str = "text_general") -> None:
        payload = self._get(
            f"{self.collection_url}/analysis/field",
            {
                "analysis.fieldtype": field_type,
                "analysis.fieldvalue": text,
                "wt": "json",
            },
        )
        self._print("Analysis API", payload)

    def explain(self, query_text: str = "title:lucene") -> None:
        payload = self._get(
            f"{self.collection_url}/select",
            {
                "q": query_text,
                "fl": "id,title,score",
                "debugQuery": "true",
                "wt": "json",
            },
        )
        self._print("Explain / debugQuery", payload)

    def list_collections(self) -> None:
        payload = self._get(
            f"{self.base_url}/admin/collections",
            {
                "action": "LIST",
                "wt": "json",
            },
        )
        self._print("Collections API", payload)

    def system_info(self) -> None:
        payload = self._get(
            f"{self.collection_url}/admin/system",
            {"wt": "json"},
        )
        self._print("System API", payload)

    def full_demo(self) -> None:
        self.ping()
        self.define_schema()
        self.index_documents()
        self.query("*:*")
        self.query("title:Solr")
        self.faceting()
        self.highlighting()
        self.analysis()
        self.terms("title", "l")
        self.luke()
        self.explain("description:inverted")
        self.list_collections()
        self.system_info()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Solr REST API learning lab")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--collection", default=DEFAULT_COLLECTION)
    parser.add_argument(
        "command",
        choices=[
            "ping",
            "schema",
            "index",
            "upload-file",
            "upload-dir",
            "query",
            "facet",
            "highlight",
            "terms",
            "luke",
            "analysis",
            "explain",
            "collections",
            "system",
            "demo",
        ],
        help="Action to run",
    )
    parser.add_argument("--q", default="*:*", help="Query string for query/explain commands")
    parser.add_argument("--text", default="Running runners run", help="Text for analysis API")
    parser.add_argument("--field", default="title", help="Field name for terms API")
    parser.add_argument("--prefix", default="s", help="Prefix for terms API")
    parser.add_argument("--path", default=str(DEFAULT_DOCS_DIR), help="Path to file or directory for upload")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    lab = SolrLab(args.base_url, args.collection)

    if args.command == "ping":
        lab.ping()
    elif args.command == "schema":
        lab.define_schema()
    elif args.command == "index":
        lab.index_documents()
    elif args.command == "upload-file":
        lab.upload_file(Path(args.path))
    elif args.command == "upload-dir":
        lab.upload_directory(Path(args.path))
    elif args.command == "query":
        lab.query(args.q)
    elif args.command == "facet":
        lab.faceting()
    elif args.command == "highlight":
        lab.highlighting(args.q)
    elif args.command == "terms":
        lab.terms(args.field, args.prefix)
    elif args.command == "luke":
        lab.luke()
    elif args.command == "analysis":
        lab.analysis(args.text)
    elif args.command == "explain":
        lab.explain(args.q)
    elif args.command == "collections":
        lab.list_collections()
    elif args.command == "system":
        lab.system_info()
    elif args.command == "demo":
        lab.full_demo()


if __name__ == "__main__":
    main()
