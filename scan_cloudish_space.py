#!/usr/bin/env python3
"""
Find live *.cloudish.space hosts.

The script pulls subdomains from Certificate Transparency logs, resolves them,
then probes HTTPS and HTTP to see whether anything is actually being served.

Usage:
  python scan_cloudish_space.py
  python scan_cloudish_space.py --domain cloudish.space --timeout 3
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import socket
import ssl
import subprocess
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import List, Optional, Set
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


CRT_SH_URL = "https://crt.sh/?q=%25.{domain}&output=json"


class TitleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_title = False
        self.title = ""

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data


@dataclass(frozen=True)
class ProbeResult:
    host: str
    url: str
    status: Optional[int]
    title: str
    content_type: str


def fetch_crtsh_hosts(domain: str) -> Set[str]:
    url = CRT_SH_URL.format(domain=domain)
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 cloudish-scan/1.0"})
    try:
        with urlopen(req, timeout=15) as resp:
            data = resp.read().decode("utf-8", "replace")
    except Exception:
        completed = subprocess.run(
            ["curl.exe", "-L", "--max-time", "120", "-sS", "-A", "Mozilla/5.0", url],
            capture_output=True,
            text=True,
            check=False,
            timeout=150,
        )
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or "crt.sh fetch failed")
        data = completed.stdout

    try:
        rows = json.loads(data)
    except json.JSONDecodeError:
        return set()

    hosts: Set[str] = set()
    suffix = "." + domain.lower()
    for row in rows:
        name_value = row.get("name_value", "")
        for raw in name_value.splitlines():
            host = raw.strip().lower().lstrip("*.")
            if host.endswith(suffix):
                hosts.add(host)
    return hosts


def resolve_host(host: str) -> bool:
    try:
        socket.gethostbyname_ex(host)
        return True
    except OSError:
        return False


def probe_url(url: str, timeout: float) -> Optional[ProbeResult]:
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    context = ssl.create_default_context()
    try:
        with urlopen(req, timeout=timeout, context=context) as resp:
            final_url = resp.geturl()
            body = resp.read(4096).decode("utf-8", "replace")
            title = ""
            if "text/html" in resp.headers.get("Content-Type", "").lower():
                parser = TitleParser()
                parser.feed(body)
                title = parser.title.strip()
            return ProbeResult(
                host=urlparse(final_url).hostname or urlparse(url).hostname or "",
                url=final_url,
                status=getattr(resp, "status", None),
                title=title,
                content_type=resp.headers.get("Content-Type", ""),
            )
    except HTTPError as e:
        if 200 <= e.code < 600:
            body = e.read(4096).decode("utf-8", "replace")
            title = ""
            if "text/html" in e.headers.get("Content-Type", "").lower():
                parser = TitleParser()
                parser.feed(body)
                title = parser.title.strip()
            return ProbeResult(
                host=urlparse(url).hostname or "",
                url=url,
                status=e.code,
                title=title,
                content_type=e.headers.get("Content-Type", ""),
            )
        return None
    except (URLError, TimeoutError, ssl.SSLError, OSError):
        return None


def probe_host(host: str, timeout: float) -> List[ProbeResult]:
    results: List[ProbeResult] = []
    for scheme in ("https", "http"):
        result = probe_url(f"{scheme}://{host}/", timeout)
        if result is not None:
            results.append(result)
            break
    return results


def format_result(result: ProbeResult) -> str:
    parts = [result.url]
    if result.status is not None:
        parts.append(f"status={result.status}")
    if result.content_type:
        parts.append(f"type={result.content_type.split(';', 1)[0]}")
    if result.title:
        parts.append(f"title={result.title!r}")
    return " | ".join(parts)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Find live *.cloudish.space hosts.")
    parser.add_argument("--domain", default="cloudish.space", help="Base domain to scan")
    parser.add_argument("--timeout", type=float, default=3.0, help="Per-request timeout in seconds")
    parser.add_argument("--workers", type=int, default=32, help="Concurrent probe workers")
    args = parser.parse_args(argv)

    try:
        hosts = fetch_crtsh_hosts(args.domain)
    except Exception as exc:
        print(f"Failed to fetch CT data: {exc}", file=sys.stderr)
        return 1

    if not hosts:
        print("No candidate hosts found.", file=sys.stderr)
        return 2

    live_hosts: List[ProbeResult] = []
    with cf.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {}
        for host in sorted(hosts):
            if not resolve_host(host):
                continue
            futures[executor.submit(probe_host, host, args.timeout)] = host

        for future in cf.as_completed(futures):
            for result in future.result():
                live_hosts.append(result)

    for result in sorted(live_hosts, key=lambda r: r.url):
        print(format_result(result))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
