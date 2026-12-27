"""Build a browser-only replay from every reachable, validated local API state."""
from base64 import b64encode
from gzip import compress
from itertools import combinations
from json import dumps
from pathlib import Path

from equitel.api import catalogue, evaluate
from equitel.audit import all_audits
from equitel.model import PROFILES, SERVICES, SIGNALS

ROOT = Path(__file__).resolve().parent


def cases():
    results = {}
    for flow in SERVICES:
        for profile in PROFILES:
            for length in range(len(SIGNALS) + 1):
                for flags in combinations(SIGNALS, length):
                    pending = [[]]
                    while pending:
                        events = pending.pop()
                        data = dict(flow=flow, profile=profile, signals=list(flags), events=events)
                        out = evaluate(data)
                        key = "/".join((flow, profile, ",".join(flags), ",".join(events)))
                        results[key] = out
                        pending.extend(events + [step] for step in out["review"]["next"])
    return results


def build():
    web = ROOT / "web"
    data = {"catalogue": catalogue(), "audit": all_audits(), "cases": cases()}
    snapshot = dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    payload = b64encode(compress(snapshot, compresslevel=9, mtime=0)).decode()
    template = (web / "index.html").read_text(encoding="utf-8")
    css = (web / "style.css").read_text(encoding="utf-8")
    js = (web / "app.js").read_text(encoding="utf-8")
    template = template.replace('<link rel="stylesheet" href="/style.css">', f"<style>{css}</style>")
    template = template.replace('<script src="/app.js" defer></script>', '')
    template = template.replace("</body>", '<script id="offline" type="application/octet-stream">' +
                                payload + f"</script>\n<script>{js}</script></body>")
    (ROOT / "EquiTel Guard.html").write_text(template, encoding="utf-8")
    print(f"Portable replay built with {len(data['cases'])} valid decision states.")


if __name__ == "__main__":
    build()
