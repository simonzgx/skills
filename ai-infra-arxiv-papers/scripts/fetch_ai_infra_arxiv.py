#!/usr/bin/env python3
"""Fetch recent AI Infra papers from arXiv and rank them by relevance."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Iterable


ARXIV_API = "https://export.arxiv.org/api/query"
ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"

SEARCH_QUERY = (
    "(cat:cs.DC OR cat:cs.PF OR cat:cs.LG OR cat:cs.AI OR cat:cs.CL OR cat:cs.NI)"
    " AND "
    "(all:LLM OR all:\"large language model\" OR all:inference OR all:serving "
    "OR all:training OR all:GPU OR all:accelerator OR all:distributed "
    "OR all:systems OR all:throughput OR all:latency OR all:cache "
    "OR all:parallelism OR all:scheduler OR all:deployment OR all:quantization)"
)

KEYWORD_WEIGHTS = {
    "llm": 4,
    "large language model": 4,
    "foundation model": 3,
    "inference": 5,
    "serving": 5,
    "deployment": 4,
    "throughput": 4,
    "latency": 4,
    "batching": 4,
    "kv cache": 5,
    "speculative decoding": 5,
    "prefill": 4,
    "decoding": 3,
    "distributed training": 5,
    "data parallel": 4,
    "tensor parallel": 4,
    "pipeline parallel": 4,
    "parallelism": 3,
    "scheduler": 4,
    "scheduling": 4,
    "gpu": 4,
    "tpu": 4,
    "accelerator": 4,
    "memory": 3,
    "communication": 3,
    "bandwidth": 3,
    "quantization": 3,
    "compression": 2,
    "systems": 4,
    "ml systems": 5,
    "benchmark": 2,
    "datacenter": 4,
    "cluster": 3,
    "compiler": 3,
    "runtime": 4,
}

NEGATIVE_KEYWORDS = {
    "medical image",
    "disease",
    "clinical",
    "protein",
    "molecule",
    "remote sensing",
    "weather",
    "recommendation",
    "sentiment",
    "survey",
}


@dataclass
class Paper:
    arxiv_id: str
    title: str
    summary: str
    authors: list[str]
    published: str
    updated: str
    categories: list[str]
    abs_url: str
    pdf_url: str
    score: int
    matched_keywords: list[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=3, help="Only keep papers from the last N days.")
    parser.add_argument("--limit", type=int, default=20, help="Number of ranked papers to output.")
    parser.add_argument("--max-results", type=int, default=100, help="Number of arXiv results to fetch before filtering.")
    parser.add_argument("--output", default="", help="Write JSON to this path instead of stdout.")
    return parser.parse_args()


def fetch_feed(max_results: int) -> str:
    params = {
        "search_query": SEARCH_QUERY,
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    url = f"{ARXIV_API}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"User-Agent": "cursor-ai-infra-arxiv-skill/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def text_of(entry: ET.Element, tag: str) -> str:
    value = entry.findtext(f"{ATOM_NS}{tag}") or ""
    return normalize_space(value)


def normalize_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def parse_arxiv_id(abs_url: str) -> str:
    return abs_url.rstrip("/").rsplit("/", 1)[-1]


def parse_datetime(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def score_paper(title: str, summary: str) -> tuple[int, list[str]]:
    text = f"{title}\n{summary}".lower()
    score = 0
    matched: list[str] = []

    for keyword, weight in KEYWORD_WEIGHTS.items():
        if keyword in text:
            score += weight
            matched.append(keyword)

    for keyword in NEGATIVE_KEYWORDS:
        if keyword in text:
            score -= 4

    return score, matched


def iter_papers(feed_xml: str, cutoff: dt.datetime) -> Iterable[Paper]:
    root = ET.fromstring(feed_xml)
    for entry in root.findall(f"{ATOM_NS}entry"):
        published = text_of(entry, "published")
        updated = text_of(entry, "updated")
        if parse_datetime(published) < cutoff:
            continue

        abs_url = text_of(entry, "id")
        title = text_of(entry, "title")
        summary = text_of(entry, "summary")
        authors = [text_of(author, "name") for author in entry.findall(f"{ATOM_NS}author")]
        categories = [category.attrib.get("term", "") for category in entry.findall(f"{ATOM_NS}category")]
        pdf_url = ""

        for link in entry.findall(f"{ATOM_NS}link"):
            if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                pdf_url = link.attrib.get("href", "")
                break

        score, matched_keywords = score_paper(title, summary)
        if score <= 0:
            continue

        yield Paper(
            arxiv_id=parse_arxiv_id(abs_url),
            title=title,
            summary=summary,
            authors=authors,
            published=published[:10],
            updated=updated[:10],
            categories=[category for category in categories if category],
            abs_url=abs_url,
            pdf_url=pdf_url or abs_url.replace("/abs/", "/pdf/"),
            score=score,
            matched_keywords=matched_keywords,
        )


def main() -> int:
    args = parse_args()
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=max(args.days, 1))

    try:
        feed_xml = fetch_feed(args.max_results)
    except Exception as exc:
        print(f"failed to fetch arXiv feed: {exc}", file=sys.stderr)
        return 1

    papers = sorted(
        iter_papers(feed_xml, cutoff),
        key=lambda paper: (paper.score, paper.published),
        reverse=True,
    )[: max(args.limit, 1)]

    payload = [paper.__dict__ for paper in papers]
    output = json.dumps(payload, ensure_ascii=False, indent=2)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(output)
            handle.write("\n")
    else:
        print(output)

    print(
        f"fetched {len(papers)} AI Infra candidates from the last {args.days} day(s)",
        file=sys.stderr,
    )
    time.sleep(3)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
