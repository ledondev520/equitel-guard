# EquiTel Guard · Fair Decisions

**直接打开 [EquiTel Guard.html](EquiTel%20Guard.html)**。这是免安装离线版，包含 Python 生成的全部 2,336 种有效案例与复核状态。它使用浏览器内置 gzip 解压，无需账号、网络或密钥。使用支持 DecompressionStream 的现代浏览器。旧版浏览器可用下面的本机服务。两种入口共用界面和指标，页脚标明运行方式。

**现场重新评分**可在 macOS 双击 [Start.command](Start.command)，或在本目录执行下面的命令。建议 Python 3.10 以上，仅用标准库。它随机选择本机回环端口，打印地址并打开默认浏览器。去掉 --open 即只打印地址。按 Ctrl+C 停止。

```sh
python3 -B server.py --open
```

### 90 秒试用

1. 初始手机分期案例月结余 €80，24 个月里逾期一次。去掉再选回 Benefit payment cycle，观察 68 分如何降到 52 分。护栏重算后仍为 68 分。
2. 试选 RTT、语音转写、键盘与账单类别。展开第二次评分说明，逐项比较。切换顶部四条业务流，每个业务有自己的最低分与权益。
3. 选 Short payment history，观察暂缓、模拟人工复核和保留的记录。也可以在已出结果的案例点 Ask for a human check。切换案例或刷新页面会重置当前复核。要保留记录，请先导出。
4. 在 Twin audit 选择一类信号或组合，查看同一业务的整批指标。点 Export JSON 或 Export HTML 保存当前案例、同业务各组计数及指标。人工模拟不会改变基准。高对比、大字、简明模式和本地英语朗读位于页首。若没有本地英语语音，文字仍可用。

### English quick start

Open the standalone HTML for an offline replay or run the command above for live Python scoring. Toggle a clue, try the short-history hold, record a simulated review and download the evidence. The five cues are synthetic interventions, never diagnoses. The stand-alone and local versions intentionally accept only preset cases. The simulator sends no applications, stores no customer data and cannot contact a real reviewer. The speech control selects local English voices only.

### Reproduce and inspect

```sh
python3 -B verify.py
python3 -B verify.py --check
```

The first command rebuilds the portable file, regenerates measurements and the benchmark, runs every unit test and the socket-restricted startup test, saves results and refreshes SHA256SUMS.txt. The second checks the complete listed file set and contents without rebuilding. Timings vary by machine. The browser screenshots, browser checks and sample exports are captured evidence from the reviewed build. The script does not recreate them. After UI changes, repeat those checks in a browser. The optional JavaScript syntax check can be run separately with `node --check web/app.js`.

| Inspect | Contents |
|---|---|
| [Benchmark and legal mapping](artifacts/BENCHMARK_AND_COMPLIANCE_REPORT.md) | Metric definitions, raw-count links, runtime, hidden proxy stress test, accessibility gaps and proposed co-design interviews |
| [Pitch and storyboard](artifacts/PITCH_SCRIPT_4MIN.md) | Two alternative language tracks, seven timed scenes |
| [HTML sample](artifacts/sample-audit.html) · [JSON sample](artifacts/sample-audit.json) | Actual downloads from the offline demo, combination test with simulated review |
| [Test report](artifacts/test_report.txt) · [Startup](artifacts/smoke.json) · [Checksums](SHA256SUMS.txt) | Offline technical evidence |
| [Desktop](artifacts/desktop.png) · [Mobile](artifacts/mobile.png) · [Large text](artifacts/review-mobile.png) · [Audit](artifacts/audit.png) | Browser captures |

### Integration boundary

GET `/api/catalogue` returns the synthetic service, profile and signal vocabulary. POST `/api/run` takes a JSON object with exactly four fields. Only the listed codes are accepted. Example body follows.

```json
{"flow":"device","profile":"standard","signals":["cycle","rtt","speech"],"events":["request","confirm"]}
```

Use an empty events array for the first decision. Replay one of the returned next actions by appending it to the existing events. Reviewers can simulate confirmed funds or a shortfall. Invalid, repeated or out-of-order steps are rejected. Events are client-supplied replay input. Anyone using this demo can play the reviewer. This is unsuitable for authenticated production use.

The [model](equitel/model.py) holds demonstration weights. The [guard](equitel/guard.py) accepts a scoring callable and does not read model weights. The [audit](equitel/audit.py) uses only synthetic records. [Cards](equitel/cards.py) use templates. [API](equitel/api.py) checks every input. The service binds only to IPv4 loopback, does not log requests, writes no case data and serves an explicit list of assets. Do not connect sensitive data, customer accounts or live credit models.

No independent WCAG 2.2 AA or EAA certification, disabled community evaluation, live deployment, real-world fairness result or competition submission is claimed.
