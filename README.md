# portwait-cli

`portwait` blocks until a TCP endpoint accepts a connection. Failed attempts
sleep for a delay that grows geometrically from `--interval`, which keeps a
late-starting service from being polled in a tight loop.

## Quick start

```
git clone https://github.com/hs-katerina/portwait-cli
cd portwait-cli
python -m portwait localhost:5432 --timeout 30 --interval 0.5
```

```
$ python -m portwait localhost:5432 --timeout 30 --interval 0.5
localhost:5432 accepted after 4 attempt(s) in 2.58s
$ python -m portwait localhost:5432 --timeout 3
localhost:5432 did not accept within 3.00s
```

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `target` | required unless `--file` | `host:port` to poll |
| `--file PATH` | off | read targets from a file, one per line |
| `--timeout SECONDS` | `30` | overall budget per target |
| `--interval SECONDS` | `0.5` | first backoff delay |
| `--connect-timeout SECONDS` | `0.25` | per-attempt socket timeout |
| `--json` | off | emit one JSON object per target |

## Targets file

Blank lines and lines starting with `#` are skipped. Every remaining line is
parsed as `host:port`; a malformed line aborts the run with the file name and
the line number in the message.

```
# services started alongside the app
localhost:5432
cache:6379
```

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | every target accepted before its timeout |
| `1` | at least one target timed out |
| `2` | usage error: bad target, bad flag value, unreadable file |

## Backoff notes

Delays follow `interval * 1.6 ** attempt`, clamped to 5 seconds. A timeout of
`0` performs exactly one probe and reports the result immediately, which suits
health scripts that only want a fast check.

## Tests

```
python -m unittest discover -s tests
```
