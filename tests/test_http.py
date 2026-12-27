import http.client
import json
import threading
import unittest
from server import server

VALID = {"flow":"device","profile":"standard","signals":["cycle"],"events":[]}


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = server()
        cls.thread = threading.Thread(target=cls.app.serve_forever, args=(0.02,), daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.app.shutdown()
        cls.app.server_close()
        cls.thread.join(timeout=2)

    def call(self, path="/api/run", data=None, **headers):
        conn = http.client.HTTPConnection(*self.app.server_address,timeout=5)
        try:
            body = json.dumps(data).encode() if isinstance(data, (dict,list)) else data
            conn.request("GET" if body is None else "POST", path, body,
                         headers={"Content-Type":"application/json",**headers})
            r = conn.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            conn.close()

    def test_local_assets_and_policy(self):
        for asset in ("/","/style.css","/app.js"):
            code, headers, body = self.call(asset)
            self.assertEqual(code,200)
            self.assertTrue(body)
            self.assertIn("connect-src 'self'",headers["Content-Security-Policy"])
            self.assertNotIn("Set-Cookie",headers)
            self.assertNotIn("Access-Control-Allow-Origin",headers)

    def test_catalogue(self):
        c = json.loads(self.call("/api/catalogue")[2])
        self.assertEqual((len(c["flows"]),len(c["profiles"]),len(c["signals"])),(4,5,5))
        self.assertIn("simulator",c["notice"])

    def test_run_contains_replayable_evidence(self):
        code, _, body = self.call(data=VALID)
        self.assertEqual(code,200)
        x = json.loads(body)
        self.assertEqual(set(x),{"decision","benchmark","notice","mapping"})
        self.assertEqual(x["decision"]["result"]["raw"],52)
        self.assertEqual(x["decision"]["result"]["clean"],68)
        self.assertEqual(x["benchmark"]["groups"]["all"]["baseline"]["counts"]["pairs"],2520)
        self.assertEqual(x["decision"]["result"]["neutralized"],["cycle"])
        self.assertTrue(x["decision"]["synthetic"])

    def test_handoff_roundtrip(self):
        data = {**VALID,"events":["request","insufficient"]}
        review = json.loads(self.call(data=data)[2])["decision"]["review"]
        self.assertEqual([x["outcome"] for x in review["history"]], ["offer","review","decline"])
        self.assertFalse(review["pending"])

    def test_reject_extra_missing_and_invalid(self):
        for bad in ([],{}, {**VALID,"field":"untrusted_input"}, {**VALID,"profile":[]},
                    {**VALID,"flow":"other"}, {**VALID,"signals":["keys","keys"]},
                    {**VALID,"signals":[{}]}, {**VALID,"signals":"keys"},
                    {**VALID,"events":["confirm"]}, {**VALID,"events":["request","request"]},
                    {**VALID,"events":["request","confirm","insufficient"]}):
            code,_,body = self.call(data=bad)
            self.assertEqual(code,400)
            self.assertNotIn(b"untrusted_input",body)

    def test_json_encoding_and_length(self):
        for raw in (b"{", b"\xff", b'{"flow":1,"flow":2}', b'false'):
            self.assertEqual(self.call(data=raw)[0],400)
        self.assertEqual(self.call(data=b"x"*1025)[0],413)
        self.assertEqual(self.call(data=b"{}",**{"Content-Type":"text/plain"})[0],415)

    def test_no_foreign_origin_or_host(self):
        self.assertEqual(self.call(data=VALID,Origin="https://example.invalid")[0],403)
        self.assertEqual(self.call("/",Host="example.invalid")[0],403)

    def test_no_filesystem_or_query_access(self):
        for p in ("/../server.py","/web/../server.py","/api/run","/artifacts/","/?a=1"):
            self.assertEqual(self.call(p)[0],404)
        self.assertEqual(self.call("/api/catalogue",data={})[0],404)
