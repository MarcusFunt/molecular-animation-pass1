"""Opt-in, read-only comparison of the hosted RCSB MCP and direct APIs.

Run from the repository root with PYTHONPATH=. if necessary. No MCP dependency
is installed. The fixture contains public PDB information only.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import time
import urllib.error
import urllib.request

from bioadk.rcsb import RCSBClient
from bioadk.rcsb_query import ENTRY_ID, METHOD, build_attribute_query


ENDPOINT = "https://mcp-beta.rcsb.org/mcp"
CONDITIONS = [
    {"attribute": ENTRY_ID, "operator": "exact_match", "value": "4AKE"},
    {"attribute": METHOD, "operator": "exact_match", "value": "X-RAY DIFFRACTION"},
]


def timestamp():
    return datetime.now(timezone.utc).isoformat()


class Transport:
    """Minimal bounded MCP Streamable HTTP client for this evaluation only."""

    def __init__(self, url, timeout=30, opener=None):
        self.url = url
        self.timeout = timeout
        self.session = None
        self.protocol = None
        self.next_id = 1
        self.events = []
        self.open = opener or urllib.request.urlopen

    def send(self, method, params=None, *, notification=False):
        request_id = None if notification else self.next_id
        self.next_id += 1
        body = {"jsonrpc": "2.0", "method": method}
        if request_id is not None:
            body["id"] = request_id
        if params is not None:
            body["params"] = params
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                   "User-Agent": "BioADK-MCP-evaluation/1.0"}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        if self.protocol:
            headers["MCP-Protocol-Version"] = self.protocol
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers, method="POST")
        start = time.monotonic()
        event = {"method": method}
        try:
            with self.open(request, timeout=self.timeout) as response:
                self.session = response.headers.get("Mcp-Session-Id") or self.session
                content_type = response.headers.get("Content-Type", "")
                raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise ValueError("MCP response exceeded 2 MB")
                event.update(status=response.status, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
            if not raw:
                return None
            if "text/event-stream" in content_type:
                messages = [json.loads(line[5:].strip()) for line in raw.decode().splitlines()
                            if line.startswith("data:") and line[5:].strip()]
                message = next((m for m in messages if m.get("id") == request_id), None)
            else:
                message = json.loads(raw)
            if not isinstance(message, dict) or message.get("id") != request_id:
                raise ValueError("Invalid MCP response identity")
            if "error" in message:
                raise RuntimeError(f"MCP JSON-RPC error: {message['error']}")
            return message["result"]
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            event["error"] = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            event["seconds"] = round(time.monotonic() - start, 4)
            self.events.append(event)

    def call(self, name, arguments):
        result = self.send("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            raise RuntimeError(f"{name}: {result.get('content')}")
        if "structuredContent" in result:
            return result["structuredContent"]
        content = result.get("content", [])
        if len(content) == 1 and content[0].get("type") == "text":
            return json.loads(content[0]["text"])
        raise ValueError(f"{name}: missing structured result")


class TimedDirectClient(RCSBClient):
    def __init__(self, cache):
        super().__init__(cache)
        self.events = []

    def _request(self, url, **kwargs):
        start = time.monotonic()
        event = {"url": url}
        try:
            raw = super()._request(url, **kwargs)
            event.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
            return raw
        except RuntimeError as exc:
            event["error"] = str(exc)
            raise
        finally:
            event["seconds"] = round(time.monotonic() - start, 4)
            self.events.append(event)


def evaluate():
    result = {"schema_version": 1, "evaluated_at": timestamp(), "endpoint": ENDPOINT,
              "conditions": CONDITIONS, "return_type": "entry", "limit": 5,
              "notice": "Public archive data. Hosted version and timings are observations only."}
    transport = Transport(ENDPOINT)
    try:
        start = time.monotonic()
        initialized = transport.send("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                                     "clientInfo": {"name": "bioadk-evaluation", "version": "1.0"}})
        transport.protocol = initialized["protocolVersion"]
        transport.send("notifications/initialized", notification=True)
        inventory = transport.send("tools/list", {})
        result["server"] = {"info": initialized["serverInfo"], "protocol": transport.protocol,
                            "tool_names": sorted(t["name"] for t in inventory["tools"]),
                            "setup_seconds": round(time.monotonic() - start, 4)}
        query = transport.call("rcsb_query_attribute", {"attributes": CONDITIONS, "logical_operator": "and"})
        result["mcp_query"] = query
        result["mcp_search"] = transport.call("rcsb_search_request", {"query": query, "return_type": "entry", "limit": 5})
        result["mcp_entry"] = transport.call("rcsb_get_entries", {
            "entry_ids": ["4AKE"], "fields": "rcsb_id struct{title} exptl{method} rcsb_entry_info{resolution_combined}"})
        result["mcp_unknown"] = transport.call("rcsb_get_entries", {"entry_ids": ["0000"], "fields": "rcsb_id"})
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        result["mcp_error"] = f"{type(exc).__name__}: {exc}"
    result["mcp_events"] = transport.events
    with tempfile.TemporaryDirectory() as temp:
        direct = TimedDirectClient(temp)
        try:
            result["direct_search"] = direct.search_query(build_attribute_query(CONDITIONS), rows=5)
            entry = direct.metadata("4AKE")["metadata"]
            result["direct_entry"] = {key: entry.get(key) for key in ("rcsb_id", "struct", "exptl")}
            result["direct_entry"]["rcsb_entry_info"] = {
                "resolution_combined": entry.get("rcsb_entry_info", {}).get("resolution_combined")}
            try:
                direct.metadata("0000")
            except RuntimeError as exc:
                result["direct_unknown"] = str(exc)
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            result["direct_error"] = f"{type(exc).__name__}: {exc}"
        result["direct_events"] = direct.events
    # A controlled unreachable loopback endpoint exercises the failure path.
    local_open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
    unavailable = Transport("http://127.0.0.1:1/mcp", timeout=1, opener=local_open)
    try:
        unavailable.send("initialize", {})
        result["unavailable_test"] = {"unexpected_success": True}
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        result["unavailable_test"] = {"error_type": type(exc).__name__, "events": unavailable.events,
                                      "scope": "controlled loopback failure; hosted outage not induced"}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new evaluation JSON file")
    args = parser.parse_args()
    result = evaluate()
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    print(f"Evaluation written to {args.output}")
    if "mcp_error" in result or "direct_error" in result:
        raise SystemExit(1)
