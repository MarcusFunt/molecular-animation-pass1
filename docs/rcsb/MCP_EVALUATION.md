# RCSB MCP evaluation

## Decision

Document the official server as an optional interactive interface. Keep BioADK's direct RCSB clients as the production path. No MCP dependency or production adapter is required.

The server provides useful query builders, search, entry and assembly inspection, and sequence-coordinate lookups. BioADK already captures the raw direct API responses and pins the local inputs needed to reproduce a shot. The MCP wrapper adds a separate service boundary and does not replace those records.

## Observations

The hosted endpoint reported version 0.23.0 on 16 December 2026. Its initialization and tool listing exposed 36 tools. The [official repository](https://github.com/rcsb/rcsb-mcp) identifies the hosted service as beta, without a stability guarantee. Its [package definition](https://github.com/rcsb/rcsb-mcp/blob/master/pyproject.toml) requires Python 3.10 or later and bounds the MCP dependency below version 2. The [MIT license](https://github.com/rcsb/rcsb-mcp/blob/master/LICENSE.md) covers the server code. Consult the [RCSB policies](https://www.rcsb.org/pages/policies) for archive attribution and image use.

The [evaluation fixture](mcp-evaluation.json) records the query, server-reported version, tool names, response sizes, hashes, timings, returned data and errors. The test requested 4AKE with X-ray diffraction, then fetched its title, method and resolution. Both paths returned 4AKE, ADENYLATE KINASE, X-RAY DIFFRACTION and 2.2 Å. The unknown ID 0000 appeared in the MCP not-found list and the direct endpoint returned HTTP 404.

On this run initialization, notification and tool discovery took about 1.24 seconds. The tool inventory was about 73 KB. The MCP search response was 2,437 bytes and the selected entry response 1,229 bytes. The direct search and unfiltered REST entry response were 178 and 11,517 bytes respectively. These calls have different response shapes, so the sizes do not establish an overall efficiency ranking. Timings are one observation and vary with the service and network.

The hosted connection required no installation or account. An unreachable loopback endpoint exercised the timeout path without disturbing the hosted service. The hosted version cannot be pinned by the client. A local installation can be pinned to a package version, with dependencies locked separately. Local installation was documented and was not performed in this evaluation.

## Optional connection

Use the [hosted streamable HTTP endpoint](https://mcp-beta.rcsb.org/mcp) in a compatible MCP client, subject to the beta limitations above. The official README also documents local stdio using `uvx rcsb-mcp==0.23.0`. Keep this connection optional and review its client configuration before use.

For a new measurement, run the following from the repository root in the scientific environment. The output must be a new file.

```powershell
$env:PYTHONPATH = (Get-Location).Path
python tools/evaluate_rcsb_mcp.py --output mcp-evaluation-new.json
```

The script performs read-only queries for public archive records. It exits unsuccessfully if the hosted or direct API fails and retains the partial result. The timeout check is a controlled local failure and does not simulate an actual outage of the hosted service.
