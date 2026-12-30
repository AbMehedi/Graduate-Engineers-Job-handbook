"""Run every Python example in the handbook and check its printed output.

    python tools/check_code.py            # check all chapters
    python tools/check_code.py 03 05      # check only pages whose name starts so
    python tools/check_code.py --update   # rewrite the output blocks

Blocks on a page share one namespace and run in order. A ```text block titled
"Output" must match what the previous Python block prints. One titled "Example
output" (timings, version-dependent sizes) is run but not compared.

Pages are checked in parallel. With --update they run one at a time, so that the
timings written to the page are not distorted by other work.
"""
import contextlib
import io
import os
import re
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
BLOCK = re.compile(
    r"^(?P<ind> *)```python[^\n]*\n(?P<code>.*?)^(?P=ind)```[ ]*\n"
    r"(?P<out>\n*(?P=ind)```text title=\"(?P<kind>Output|Example output)\"\n(?P<want>.*?)^(?P=ind)```)?",
    re.S | re.M)


def check(page: Path, update: bool) -> tuple[int, list[str]]:
    """Run one page. Returns the number of blocks and any failure messages."""
    src, ns, count, errors = page.read_text(encoding="utf-8"), {"__name__": "handbook"}, 0, []

    def run(m):
        nonlocal count
        count += 1
        ind, where = m["ind"], f"{page.name}:{src[:m.start()].count(chr(10)) + 1}"
        strip = lambda t: re.sub(rf"^{ind}", "", t, flags=re.M)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(strip(m["code"]), where, "exec"), ns)
        except Exception:
            errors.append(f"FAIL {where}\n{traceback.format_exc(limit=-1)}")
            return m[0]
        got = "\n".join(l.rstrip() for l in buf.getvalue().rstrip().splitlines())
        if not m["out"]:
            if got:
                errors.append(f"FAIL {where} prints but has no output block:\n{got}")
            return m[0]
        if update:
            body = "".join(f"{ind}{l}\n" if l else "\n" for l in got.splitlines())
            a, b = m.start("want") - m.start(), m.end("want") - m.start()
            return m[0][:a] + body + m[0][b:]
        if m["kind"] == "Output" and strip(m["want"]).rstrip() != got:
            errors.append(f"FAIL {where}\n--- page\n{strip(m['want'])}--- actual\n{got}")
        return m[0]

    new = BLOCK.sub(run, src)
    if update and new != src:
        page.write_text(new, encoding="utf-8")
    return count, errors


def main() -> int:
    update = "--update" in sys.argv
    want = tuple(a for a in sys.argv[1:] if not a.startswith("--"))
    pages = [p for p in sorted(DOCS.rglob("*.md")) if not want or p.name.startswith(want)]
    # Leave a core free so that a large book does not saturate the machine.
    with ProcessPoolExecutor(1 if update else max(1, (os.cpu_count() or 2) - 1)) as pool:
        results = list(pool.map(check, pages, [update] * len(pages)))
    errors = [e for _, page_errors in results for e in page_errors]
    print("\n".join(errors + [f"{sum(n for n, _ in results)} Python blocks run, {len(errors)} failed"]))
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
