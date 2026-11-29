#!/usr/bin/env python3
"""Pull Clicktide's REAL Square reader (squareOrders + helpers) out of platform-sync/index.ts into a
standalone TypeScript module, unchanged, so it can run against the Square SANDBOX offline.
Usage: square_extract.py <platform-sync/index.ts> <out.ts>"""
import re, sys

s = open(sys.argv[1], encoding="utf-8").read()


def block(start_pat):
    m = re.search(start_pat, s, re.M)
    if not m:
        raise SystemExit("not found: " + start_pat)
    i = m.start()
    j = s.index("{\n", m.start())  # the body's opening brace ends the signature line (skips "= {}" defaults)
    depth, k = 0, j
    while True:
        if s[k] == "{":
            depth += 1
        elif s[k] == "}":
            depth -= 1
            if depth == 0:
                return s[i:k + 1]
        k += 1


def line(pat):
    m = re.search(pat, s, re.M)
    if not m:
        raise SystemExit("not found: " + pat)
    end = s.index("\n", m.start())
    return s[m.start():end]


parts = [
    "type J = Record<string, unknown>;",
    "type Conn = any; type Addr = any; type Who = any; type Order = any;",
    line(r"^const SQUARE_VERSION ="),
    line(r"^const MAX_PAGES ="),
    line(r"^const FETCH_TIMEOUT_MS ="),
    line(r"^type FetchStats ="),
    line(r"^type FetchOpts ="),
    line(r"^const defaultOpts ="),
    block(r"^function pageGuard\("),
    block(r"^function lastPage\("),
    line(r"^const obj ="), line(r"^const arr ="), line(r"^const str ="), line(r"^const iso ="),
    block(r"^class ProviderError extends Error \{"),
    block(r"^async function fetchT\("),
    block(r"^function cleanAddr\("),
    block(r"^function squareCustomer\("),
    block(r"^function squareHeaders\("),
    block(r"^async function squareOrders\("),
    "export { squareOrders, defaultOpts };",
]
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(parts) + "\n")
print("extracted", len(parts), "pieces")
