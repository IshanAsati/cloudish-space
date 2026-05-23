#!/usr/bin/env python3
"""
Fetch and summarize all Cloudish subdomains.

The script:
1. Reads live hosts from cloudish_live_hosts.txt (or a custom file).
2. Waits for each site to respond, retrying with backoff.
3. Extracts title, meta description, headings, and readable text.
4. Writes JSON and/or plain-text summaries.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


DEFAULT_INPUT = Path(__file__).with_name("cloudish_live_hosts.txt")
DEFAULT_JSON = Path(__file__).with_name("projects.json")
DEFAULT_TEXT = Path(__file__).with_name("projects.txt")


@dataclass
class PageSummary:
    host: str
    url: str
    status: Optional[int]
    title: str
    description: str
    headings: List[str]
    excerpt: str


class SummaryParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.description = ""
        self.headings: List[str] = []
        self.excerpt_parts: List[str] = []
        self._in_title = False
        self._heading_tag: Optional[str] = None
        self._capture_text = True

    def handle_starttag(self, tag: str, attrs) -> None:
        attrs_map = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta" and attrs_map.get("name", "").lower() == "description":
            self.description = attrs_map.get("content", "").strip()
        elif tag in {"h1", "h2"}:
            self._heading_tag = tag
        elif tag in {"script", "style", "noscript"}:
            self._capture_text = False

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        elif tag in {"h1", "h2"}:
            self._heading_tag = None
        elif tag in {"script", "style", "noscript"}:
            self._capture_text = True

    def handle_data(self, data: str) -> None:
        text = html.unescape(data).strip()
        if not text:
            return
        if self._in_title:
            self.title += text
        elif self._heading_tag:
            if text not in self.headings:
                self.headings.append(text)
        elif self._capture_text:
            self.excerpt_parts.append(text)

    def finalize(self) -> str:
        excerpt = " ".join(self.excerpt_parts)
        excerpt = re.sub(r"\s+", " ", excerpt).strip()
        return excerpt


def parse_hosts(path: Path) -> List[str]:
    hosts: List[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("Live ") or line.startswith("Other responses"):
            continue
        if "cloudish.space" not in line:
            continue
        host = line.split("->", 1)[0].strip()
        host = host.replace("http://", "").replace("https://", "").rstrip("/")
        if host and host not in hosts:
            hosts.append(host)
    return hosts


def fetch_url(url: str, timeout: float) -> tuple[Optional[int], str, str]:
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 CloudishCollector/1.0"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            return getattr(resp, "status", None), resp.geturl(), body
    except HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        return exc.code, url, body


def fetch_with_wait(host: str, timeout: float, attempts: int, delay: float) -> PageSummary:
    schemes = ("https", "http")
    last_error: Optional[Exception] = None
    for scheme in schemes:
        url = f"{scheme}://{host}/"
        previous_signature = None
        last_summary: Optional[PageSummary] = None
        for attempt in range(attempts):
            try:
                status, final_url, body = fetch_url(url, timeout)
                signature = (status, len(body), final_url)
                if body:
                    parser = SummaryParser()
                    parser.feed(body)
                    last_summary = PageSummary(
                        host=host,
                        url=final_url,
                        status=status,
                        title=parser.title.strip(),
                        description=parser.description.strip(),
                        headings=parser.headings,
                        excerpt=parser.finalize()[:1200],
                    )
                    if signature == previous_signature:
                        return last_summary
                previous_signature = signature
            except (URLError, TimeoutError, OSError) as exc:
                last_error = exc
            time.sleep(delay * (attempt + 1))
        if last_summary is not None:
            return last_summary

    raise RuntimeError(f"Failed to fetch {host}: {last_error}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Extract content from Cloudish subdomains.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Input host list")
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON, help="Output JSON path")
    parser.add_argument("--text", type=Path, default=DEFAULT_TEXT, help="Output text path")
    parser.add_argument("--timeout", type=float, default=8.0, help="Per-request timeout")
    parser.add_argument("--attempts", type=int, default=3, help="Retries per host")
    parser.add_argument("--delay", type=float, default=2.0, help="Delay between retries")
    args = parser.parse_args(argv)

    if not args.input.exists():
        print(f"Missing input file: {args.input}", file=sys.stderr)
        return 1

    hosts = parse_hosts(args.input)
    summaries: List[PageSummary] = []
    for host in hosts:
        summaries.append(fetch_with_wait(host, args.timeout, args.attempts, args.delay))

    args.json.write_text(
        json.dumps([asdict(summary) for summary in summaries], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    lines: List[str] = []
    for summary in summaries:
        lines.append(f"{summary.host}")
        lines.append(f"  url: {summary.url}")
        lines.append(f"  status: {summary.status}")
        lines.append(f"  title: {summary.title}")
        lines.append(f"  description: {summary.description}")
        if summary.headings:
            lines.append(f"  headings: {', '.join(summary.headings[:5])}")
        if summary.excerpt:
            lines.append(f"  excerpt: {summary.excerpt}")
        lines.append("")

    args.text.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Wrote {len(summaries)} summaries to {args.json} and {args.text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
