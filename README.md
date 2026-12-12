A saved DNS LOC record can be hard to check for valid coordinates and encoded sizes.

[![Checks](https://github.com/bde-labs/loc-rr-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/loc-rr-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/loc-rr-check loc-rr-check samples/clean.txt
pipx install git+https://github.com/bde-labs/loc-rr-check
python3 -B -m loc_rr_check samples/clean.txt
```

The clean sample prints:

```text
latitude: 12 30 15.250 N
longitude: 45 10 5.500 W
altitude: 100.50
size: 30.00
horiz: 200.00
vert: 10.00
```

## What it checks

The tool reads one saved LOC RDATA line, checks coordinate ranges, altitude and size encoding, and prints fields followed by any errors. It exits 0 for a valid line, 1 for a validation error, and 2 for a usage or read error.

## Scope and non-goals

Input is one RDATA line, optionally prefixed by LOC. DNS queries, maps, wire format, generic hexadecimal RDATA, TTL, class, and owner names are outside the scope.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
