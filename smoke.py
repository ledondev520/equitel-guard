"""Launch an isolated Python worker, prohibit non-loopback socket operations, use HTTP."""
import http.client
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def offline(event, args):
    if event in {"socket.connect", "socket.bind", "socket.sendto"} and args[1][0] != "127.0.0.1":
        raise PermissionError("Only loopback traffic is allowed in this test")
    if event == "socket.getaddrinfo" and args[0] != "127.0.0.1":
        raise PermissionError("No external DNS")


def smoke():
    worker = subprocess.Popen([sys.executable,"-I","-B",str(ROOT / "smoke.py"),"child"],
                              cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                              env={k:v for k,v in os.environ.items() if k in {"PATH","SYSTEMROOT","LANG"}})
    try:
        url = worker.stdout.readline().strip()
        if not url.startswith("http://127.0.0.1:"):
            raise RuntimeError("Loopback startup failed")
        port = int(url.rstrip("/").rsplit(":",1)[-1])
        def request(path, data=None):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            try:
                body = json.dumps(data) if data is not None else None
                conn.request("POST" if data else "GET",path,body,{"Content-Type":"application/json"})
                res = conn.getresponse()
                if res.status != 200:
                    raise RuntimeError("Response was not successful")
                return res.read()
            finally:
                conn.close()
        assets = {path:len(request(path)) for path in ("/","/app.js","/style.css")}
        if not all(assets.values()):
            raise RuntimeError("Empty asset")
        cat = json.loads(request("/api/catalogue"))
        states = {}
        for flow in cat["flows"]:
            req = dict(flow=flow,profile="standard",signals=["cycle"],events=[])
            a = json.loads(request("/api/run",req))
            r = a["decision"]["result"]
            if r["baseline"] != "decline" or r["guarded"] != "offer":
                raise RuntimeError("Unexpected starting outcome")
            req["events"] = ["request","insufficient"]
            b = json.loads(request("/api/run",req))
            if b["decision"]["review"]["current"] != "decline" or a["benchmark"] != b["benchmark"]:
                raise RuntimeError("Review replay mismatch")
            states[flow] = [r["raw"], r["clean"], "override verified"]
        print(json.dumps({"ok":True,"mode":"isolated child, loopback socket policy, no API keys",
                          "asset_bytes":assets,"services":states},indent=2))
    finally:
        worker.terminate()
        _, errors = worker.communicate(timeout=5)
        if errors:
            raise RuntimeError("Worker printed errors")


if __name__ == "__main__":
    sys.addaudithook(offline)
    if sys.argv[1:] == ["child"]:
        sys.path.insert(0,str(ROOT))
        sys.argv = ["server.py"]
        runpy.run_path(str(ROOT / "server.py"), run_name="__main__")
    else:
        smoke()
