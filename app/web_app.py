#!/usr/bin/env python3
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests
from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

from solr_lab import DEFAULT_BASE_URL, DEFAULT_COLLECTION, SolrLab

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "docs" / "uploaded"
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "md", "csv", "log", "json"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024


class SolrClient:
    def __init__(self, base_url: str, collection: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.collection = collection

    @property
    def collection_url(self) -> str:
        return f"{self.base_url}/{self.collection}"

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        response = requests.get(path, params=params, timeout=30)
        response.raise_for_status()
        return response.json()


def get_config() -> tuple[str, str]:
    base_url = os.getenv("SOLR_BASE_URL", DEFAULT_BASE_URL)
    collection = os.getenv("SOLR_COLLECTION", DEFAULT_COLLECTION)
    return base_url, collection


def get_client() -> SolrClient:
    base_url, collection = get_config()
    return SolrClient(base_url, collection)


def allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    extension = filename.rsplit(".", 1)[1].lower()
    return extension in ALLOWED_EXTENSIONS


@app.route("/")
def index() -> str:
    return render_template("index.html")


@app.route("/api/health")
def health() -> Any:
    client = get_client()
    payload = client.get(f"{client.collection_url}/admin/ping")
    return jsonify(payload)


@app.route("/api/upload", methods=["POST"])
def upload_documents() -> Any:
    if "files" not in request.files:
        return jsonify({"error": "No files part in request"}), 400

    files = request.files.getlist("files")
    if not files:
        return jsonify({"error": "No files selected"}), 400

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []
    rejected: list[dict[str, str]] = []

    for file_storage in files:
        if not file_storage.filename:
            continue

        if not allowed_file(file_storage.filename):
            rejected.append({"file": file_storage.filename, "reason": "unsupported_file_type"})
            continue

        filename = secure_filename(file_storage.filename)
        path = UPLOAD_DIR / filename
        file_storage.save(path)
        saved_paths.append(path)

    if not saved_paths:
        return jsonify({"error": "No supported files to upload", "rejected": rejected}), 400

    base_url, collection = get_config()
    lab = SolrLab(base_url, collection)

    indexed: list[str] = []
    failures: list[dict[str, str]] = []

    for path in saved_paths:
        try:
            lab.upload_file(path)
            indexed.append(str(path))
        except Exception as exc:  # pylint: disable=broad-except
            failures.append({"file": str(path), "reason": str(exc)})

    return jsonify(
        {
            "indexed_files": indexed,
            "failures": failures,
            "rejected": rejected,
        }
    )


@app.route("/api/search")
def search_documents() -> Any:
    q = request.args.get("q", "*:*")
    rows = int(request.args.get("rows", "20"))

    client = get_client()
    payload = client.get(
        f"{client.collection_url}/select",
        {
            "q": q,
            "rows": rows,
            "fl": "id,title,category,source_file,file_type,score",
            "hl": "true",
            "hl.fl": "content,title,description",
            "hl.simple.pre": "<mark>",
            "hl.simple.post": "</mark>",
            "wt": "json",
        },
    )
    return jsonify(payload)


@app.route("/api/analyze")
def analyze_text() -> Any:
    text = request.args.get("text", "Running runners run")
    field_type = request.args.get("field_type", "text_general")

    client = get_client()
    payload = client.get(
        f"{client.collection_url}/analysis/field",
        {
            "analysis.fieldtype": field_type,
            "analysis.fieldvalue": text,
            "wt": "json",
        },
    )
    return jsonify(payload)


@app.route("/api/terms")
def terms_view() -> Any:
    field = request.args.get("field", "content")
    prefix = request.args.get("prefix", "")
    limit = int(request.args.get("limit", "30"))

    client = get_client()
    payload = client.get(
        f"{client.collection_url}/terms",
        {
            "terms": "true",
            "terms.fl": field,
            "terms.prefix": prefix,
            "terms.limit": limit,
            "wt": "json",
        },
    )
    return jsonify(payload)


@app.route("/api/inverted")
def inverted_preview() -> Any:
    field = request.args.get("field", "content")
    prefix = request.args.get("prefix", "")
    limit = int(request.args.get("limit", "12"))

    client = get_client()
    terms_payload = client.get(
        f"{client.collection_url}/terms",
        {
            "terms": "true",
            "terms.fl": field,
            "terms.prefix": prefix,
            "terms.limit": limit,
            "wt": "json",
        },
    )

    term_list = terms_payload.get("terms", {}).get(field, [])
    pairs: list[tuple[str, int]] = []
    for i in range(0, len(term_list), 2):
        if i + 1 < len(term_list):
            pairs.append((term_list[i], term_list[i + 1]))

    preview: list[dict[str, Any]] = []

    for term, doc_freq in pairs:
        docs_payload = client.get(
            f"{client.collection_url}/select",
            {
                "q": f"{field}:{term}",
                "fl": "id,title,source_file",
                "rows": 5,
                "wt": "json",
            },
        )
        docs = docs_payload.get("response", {}).get("docs", [])
        preview.append(
            {
                "term": term,
                "doc_frequency": doc_freq,
                "sample_docs": docs,
            }
        )

    return jsonify({"field": field, "prefix": prefix, "preview": preview})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=True)
