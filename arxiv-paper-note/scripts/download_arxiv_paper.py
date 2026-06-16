#!/usr/bin/env python3
"""Download an arXiv paper PDF and metadata for note generation."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path


ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_API = "https://export.arxiv.org/api/query"
ARXIV_ID_RE = re.compile(r"(?P<id>\d{4}\.\d{4,5})(?:v\d+)?")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paper", help="arXiv ID, abs URL, or pdf URL.")
    parser.add_argument("--output-dir", default="/tmp/arxiv-paper-note", help="Directory for PDF and metadata.")
    return parser.parse_args()


def normalize_arxiv_id(value: str) -> str:
    match = ARXIV_ID_RE.search(value)
    if not match:
        raise ValueError(f"cannot find arXiv ID in: {value}")
    return match.group("id")


def request_bytes(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "cursor-arxiv-paper-note/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read()


def text_of(entry: ET.Element, tag: str) -> str:
    value = entry.findtext(f"{ATOM_NS}{tag}") or ""
    return re.sub(r"\s+", " ", value).strip()


def fetch_metadata(arxiv_id: str) -> dict[str, object]:
    params = {"id_list": arxiv_id}
    url = f"{ARXIV_API}?{urllib.parse.urlencode(params)}"
    root = ET.fromstring(request_bytes(url).decode("utf-8"))
    entry = root.find(f"{ATOM_NS}entry")
    if entry is None:
        raise ValueError(f"arXiv metadata not found for {arxiv_id}")

    categories = [
        category.attrib.get("term", "")
        for category in entry.findall(f"{ATOM_NS}category")
        if category.attrib.get("term")
    ]
    authors = [text_of(author, "name") for author in entry.findall(f"{ATOM_NS}author")]

    return {
        "arxiv_id": arxiv_id,
        "title": text_of(entry, "title"),
        "authors": authors,
        "summary": text_of(entry, "summary"),
        "published": text_of(entry, "published"),
        "updated": text_of(entry, "updated"),
        "categories": categories,
        "abs_url": f"https://arxiv.org/abs/{arxiv_id}",
        "pdf_url": f"https://arxiv.org/pdf/{arxiv_id}",
    }


def main() -> int:
    args = parse_args()

    try:
        arxiv_id = normalize_arxiv_id(args.paper)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / f"{arxiv_id}.pdf"
    metadata_path = output_dir / f"{arxiv_id}.json"

    try:
        metadata = fetch_metadata(arxiv_id)
        pdf_bytes = request_bytes(str(metadata["pdf_url"]))
    except Exception as exc:
        print(f"failed to download arXiv paper {arxiv_id}: {exc}", file=sys.stderr)
        return 1

    pdf_path.write_bytes(pdf_bytes)
    metadata["pdf_path"] = str(pdf_path)
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"pdf_path": str(pdf_path), "metadata_path": str(metadata_path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
