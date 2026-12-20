# Local benchmark results

Command: `.\.venv\Scripts\python.exe benchmark.py` on 20 December 2026. This is a local prototype measurement, not a production SLA or capacity claim.

| Measurement | Iterations | Median | p95 |
|---|---:|---:|---:|
| Policy evaluation | 100 | 0.0069 ms | 0.0121 ms |
| Gateway real filesystem read | 100 | 27.4078 ms | 44.0401 ms |
| SQLite audit record | 100 | 24.4348 ms | 28.2989 ms |
| MCP stdio filesystem read | 20 | 71.0000 ms | 77.9069 ms |

Environment: CPython 3.13.15, Windows 11 10.0.26300, 12 logical CPUs. `tracemalloc` reported 23,782 current bytes and 26,420 peak bytes during the local in-process benchmark region. `tracemalloc` is Python allocation telemetry, not full process resident memory.

The script launches an official-SDK MCP server once for the 20-request loop, excludes server startup from individual request samples, uses temporary synthetic state, and performs no network call. Disk, antivirus, background load, SQLite journaling, and SDK versions materially affect results; rerun the script on the target machine before comparing changes.
