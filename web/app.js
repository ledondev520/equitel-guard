"use strict";
const $ = id => document.getElementById(id);
const put = (id, text) => { $(id).textContent = text; };
const make = (tag, text) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
};
const svgNS = "http://www.w3.org/2000/svg";
function vector(tag, attrs) {
  const node = document.createElementNS(svgNS, tag);
  for (const [key, val] of Object.entries(attrs)) node.setAttribute(key, val);
  return node;
}
const icons = {
  device: "M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2ZM10 18h4",
  credit: "M4 5h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2ZM2 10h20M6 15h4",
  collections: "M4 5h16v16H4ZM8 2v6M16 2v6M4 11h16M9 16l2 2 4-4",
  retention: "M12 21 3 12a5.5 5.5 0 0 1 9-7 5.5 5.5 0 0 1 9 7Z"
};
const states = {offer:"Offer", decline:"Decline", review:"Human check"};
const steps = {
  proxy_effect:"The score changed when the clues were removed.",
  unchanged:"The second check found no change.",
  near_boundary:"The score is near the cut-off.",
  short_history:"Too few months of payment history.",
  customer_request:"A human check was requested.",
  reviewer_verified_budget:"The reviewer confirmed funds.",
  reviewer_found_shortfall:"The reviewer found a shortfall."
};
const metrics = [
  ["dpd", "Approval gap (DPD)", "Gap in offers", true],
  ["frr_gap", "False rejection gap", "Gap in wrong refusals", true],
  ["cfr", "Harmful flips (CFR)", "Offers lost due to clues", false],
  ["pending", "Awaiting review", "People still waiting", false],
  ["eligible_unserved", "Eligible without an offer", "Eligible but still waiting or declined", false],
  ["false_offer", "Offer to ineligible cases", "Offers outside the test rules", false]
];
let catalogue, snapshots, flow = "device", events = [], current, sequence = 0;
let speaking = null;
const plain = () => document.documentElement.classList.contains("plain");
const announce = text => put("status", text);
function explainMap(id, data) {
  $(id).replaceChildren();
  for (const [key, value] of Object.entries(data)) {
    const p = make("p");
    p.append(make("strong", key + ". "), value);
    $(id).append(p);
  }
}
async function json(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error("Offline server not available");
  return response.json();
}
async function loadData() {
  const embedded = $("offline");
  if (embedded) {
    const bytes = Uint8Array.from(atob(embedded.textContent), char => char.charCodeAt(0));
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    snapshots = await new Response(stream).json();
    catalogue = snapshots.catalogue;
  } else {
    catalogue = await json("/api/catalogue");
  }
}
async function compute(data) {
  if (!snapshots) return json("/api/run", {method:"POST", headers:{"Content-Type":"application/json"},
    body:JSON.stringify(data)});
  const key = [data.flow,data.profile,data.signals.join(","),data.events.join(",")].join("/");
  const decision = snapshots.cases[key];
  if (!decision) throw new Error("Unknown case");
  return {decision, benchmark:snapshots.audit[data.flow], notice:catalogue.notice, mapping:catalogue.mapping};
}
function meter(id, score, threshold, label) {
  const svg = vector("svg", {viewBox:"0 0 220 119", "aria-hidden":"true"});
  const arc = {d:"M14 108 A96 96 0 0 1 206 108", fill:"none", "stroke-width":15, pathLength:100};
  svg.append(vector("path", {...arc,stroke:"var(--track)"}),
             vector("path", {...arc,stroke:"var(--gauge)", "stroke-dasharray":score+" 100"}));
  svg.append(vector("path", {d:"M1 108H27",transform:"rotate("+threshold*1.8+" 110 108)",
    stroke:"var(--ink)", "stroke-width":3.5}));
  const value = make("div", score);
  value.className = "value";
  value.prepend(Object.assign(make("span",label+" score "), {className:"sr"}));
  value.append(make("small","/100"));
  $(id).replaceChildren(svg, value);
}
function paintDecision() {
  const {decision:d} = current;
  const {result:r, review, card} = d;
  const flags = r.neutralized;
  const delta = r.clean - r.raw;
  put("facts", "€"+d.facts.spare+" left per month · "+d.facts.late+" late in "+d.facts.months+" months");
  put("hint", flags.length ? flags.map(key => catalogue.signals[key][1]).join(" ") :
    "No extra clues. Both scores use the same financial facts.");
  meter("rawMeter",r.raw,r.threshold,"Original");
  meter("cleanMeter",r.clean,r.threshold,"Second");
  put("rawState",states[r.baseline]);
  put("cleanState",(events.length ? "Initial result · " : "")+states[r.guarded]);
  put("rawNote",plain() ? "This check used all clues." :
    "Cut-off "+r.threshold+" · "+(flags.length ? "Includes selected clues" : "No clues selected"));
  put("cleanNote",plain() ? steps[r.reason] :
    "Cut-off "+r.threshold+" · "+(delta ? "+"+delta+" points after recheck" : "No score change"));
  put("verdict",card.title);
  put("explain",[card.role,card.facts,card.explanation].join(" "));
  put("next",card.next_step);
  put("readability","Reading ease ≈ "+card.readability.score+" · Flesch");
  $("request").hidden = !review.next.includes("request");
  $("operator").hidden = !review.next.includes("confirm");
  $("restart").hidden = !events.length;
  put("simulation",review.scope);
  $("timeline").replaceChildren(...(review.history.length > 1 || review.pending ?
    review.history.map(x => make("li",states[x.outcome]+" · "+steps[x.basis])) : []));
  put("reference","With no clues, the same model scored "+r.clean+" out of 100. "+steps[r.reason]);
  $("effects").replaceChildren(...r.remove_one.map(x =>
    make("li",x.label+" removed alone · "+x.score_without+" points (+"+x.change_if_removed+").")));
}
function paintBatch() {
  const b = current.benchmark, group = $("slice").value;
  const pair = b.groups[group], {pairs, eligible} = pair.baseline.counts;
  put("scope",catalogue.flows[b.flow].name+" / Synthetic benchmark");
  put("batchTitle", plain() ? "What changed for people with the same budget?" : "Twin audit");
  put("batchNote","Each pair has the same payment facts. Only the extra clues change. This batch is separate from your case and any manual review.");
  put("sample",pairs.toLocaleString("en-US")+" pairs · "+eligible+" meet the test rules · "+$("slice").selectedOptions[0].text);
  $("metrics").replaceChildren();
  for (const [key, name, easy, gap] of metrics) {
    const box = make("section");
    box.className = "metric";
    box.append(make("h3",plain() ? easy : name));
    for (const phase of ["baseline","guarded"]) {
      const rate = pair[phase][key];
      const label = make("p",phase === "baseline" ? "Without guard" : "With guard");
      label.append(make("strong",rate == null ? "No data" :
        (100*rate).toFixed(2)+(gap ? " pp" : "%")));
      const svg = vector("svg", {viewBox:"0 0 100 8",preserveAspectRatio:"none","aria-hidden":"true"});
      svg.append(vector("rect",{width:100,height:8,fill:"var(--track)"}),
        vector("rect",{width:Math.abs(100*rate),height:8,fill:phase === "baseline"?"var(--rust)":"var(--teal)"}));
      box.append(label,svg);
    }
    $("metrics").append(box);
  }
  put("caveat","Gaps use percentage points (pp), with clues minus without. Bars show size only. A hold is neither an offer nor a refusal. Zero gap is expected for known clues and does not prove fairness in the real world.");
  explainMap("definitions",{
    "Test rules":"At least €"+b.eligibility.min_spare_eur+" left per month and at most "+b.eligibility.max_late+
      (b.eligibility.max_late === 1 ? " late payment." : " late payments.")+" These made-up rules label the test cases only.",
    "Gaps":b.method.dpd+" "+b.method.frr_gap,
    "Harmful flips":b.method.cfr,
    "Pending":b.method.pending,
    "Eligible without an offer":b.method.eligible_unserved,
    "Offers outside the rules":b.method.false_offer,
    "Limits":"The test has no human participants. Shared errors can persist. The guard can increase offers outside the synthetic rules. A live pilot needs user testing and risk review."
  });
}
function stopVoice() {
  if (speaking) {
    speaking = null;
    window.speechSynthesis.cancel();
  }
  put("speechLabel","Read card");
}
function speak() {
  if (speaking) return stopVoice();
  if (!current) return;
  const voice = window.speechSynthesis?.getVoices().find(v => v.localService && /^en(-|$)/i.test(v.lang));
  if (!voice || !window.SpeechSynthesisUtterance) {
    put("error","No local English voice is ready. Use the text on the decision card.");
    $("error").hidden = false;
    $("cardTitle").focus();
    return;
  }
  $("error").hidden = true;
  const utterance = new SpeechSynthesisUtterance(current.decision.card.text);
  utterance.voice = voice;
  utterance.lang = voice.lang;
  utterance.onend = utterance.onerror = event => {
    if (speaking !== utterance) return;
    speaking = null;
    put("speechLabel","Read card");
    if (event.type === "error") announce("Voice stopped. The full text is on the card.");
  };
  speaking = utterance;
  put("speechLabel","Stop reading");
  window.speechSynthesis.speak(utterance);
}
function lockActions(busy) {
  for (const id of ["request","confirm","insufficient","restart","json","html","read"]) $(id).disabled = busy;
}
async function refresh(newEvents = [], focusCard = false) {
  const token = ++sequence;
  stopVoice();
  $("lab").setAttribute("aria-busy","true");
  $("error").hidden = true;
  lockActions(true);
  const signals = [...$("signals").querySelectorAll(":checked")].map(box => box.value);
  const request = {flow,profile:$("profile").value,signals,events:newEvents};
  for (const btn of $("flows").children) btn.setAttribute("aria-pressed",String(btn.value === flow));
  try {
    const response = await compute(request);
    if (token !== sequence) return;
    events = newEvents;
    current = {...response,request};
    paintDecision();
    paintBatch();
    lockActions(false);
    for (const id of ["results","benchmark","trace"]) $(id).hidden = false;
    const d = current.decision;
    announce(d.service+". Without guard, "+states[d.result.baseline]+". With guard, "+
      states[d.result.guarded]+". "+d.card.title);
    if (focusCard) $("cardTitle").focus();
  } catch {
    if (token !== sequence) return;
    current = null;
    for (const id of ["results","benchmark","trace"]) $(id).hidden = true;
    put("error","The case could not be loaded. Check the local server or reopen the offline file, then reset the case.");
    $("error").hidden = false;
  } finally {
    if (token === sequence) $("lab").setAttribute("aria-busy","false");
  }
}
function exportFile(format) {
  if (!current) return;
  const record = {...current, exported_at_utc:new Date().toISOString(), selected_group:$("slice").value,
    execution:snapshots?"Offline replay":"Local Python", synthetic_only:true};
  const data = JSON.stringify(record,null,2);
  let body = data;
  if (format === "html") {
    const doc = document.implementation.createHTMLDocument("EquiTel Guard · Audit record");
    doc.documentElement.lang = "en";
    doc.head.prepend(Object.assign(make("meta"), {name:"viewport",content:"width=device-width,initial-scale=1"}));
    doc.head.insertAdjacentHTML("afterbegin",'<meta charset="utf-8">');
    doc.head.append(make("style","body{font:1.05rem/1.6 system-ui;color:#102f2c;background:#fff;max-width:68ch;margin:auto;padding:1rem;overflow-wrap:anywhere}pre{white-space:pre-wrap;font-size:1rem}summary{cursor:pointer;padding:1rem 0}summary:focus{outline:3px solid #5632d9}"));
    const main = make("main"), d = record.decision;
    main.append(make("h1","EquiTel Guard · "+d.service),make("p",record.notice),make("p",record.exported_at_utc),
      make("h2","Decision card"),make("p",d.card.text),make("p",d.review.scope),
      make("h2","Score check"),make("p","Without guard "+d.result.raw+" ("+d.result.baseline+
        "). With guard "+d.result.clean+" ("+d.result.guarded+"). Cut-off "+d.result.threshold+"."),
      make("h2","Review history"));
    for (const h of d.review.history) main.append(make("p",states[h.outcome]+" · "+steps[h.basis]));
    main.append(make("h2","Twin audit"),make("p",$("sample").textContent));
    for (const metric of $("metrics").children) main.append(make("h3",metric.firstChild.textContent),
      ...[...metric.querySelectorAll("p")].map(p=>make("p",p.firstChild.textContent+" "+p.lastChild.textContent)));
    main.append(make("p",$("caveat").textContent),$("definitions").cloneNode(true),make("h2","Legal scope"),$("mapping").cloneNode(true));
    const raw = make("details");
    raw.append(make("summary","Complete machine-readable evidence"),make("pre",data));
    main.append(raw);
    doc.body.append(main);
    body = "<!doctype html>\n"+doc.documentElement.outerHTML;
  }
  const url = URL.createObjectURL(new Blob([body],{type:format==="html"?"text/html;charset=utf-8":"application/json"}));
  const anchor = make("a");
  anchor.href = url;
  anchor.download = "EquiTel-"+flow+"."+format;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
  announce(format.toUpperCase()+" report prepared.");
}
function populate() {
  put("notice",catalogue.notice);
  put("mode",snapshots?"Offline replay · Synthetic cases":"Local Python · Synthetic cases");
  for (const [key,item] of Object.entries(catalogue.flows)) {
    const btn = make("button",item.name);
    btn.value = key;
    const icon = vector("svg",{width:21,height:21,viewBox:"0 0 24 24","aria-hidden":"true"});
    icon.append(vector("path",{d:icons[key],stroke:"currentColor",fill:"none","stroke-width":1.8,"stroke-linejoin":"round"}));
    btn.prepend(icon);
    btn.onclick = () => { flow = key; refresh(); };
    $("flows").append(btn);
  }
  for (const [key,item] of Object.entries(catalogue.profiles)) $("profile").add(new Option(item.name,key));
  $("slice").add(new Option("All clues","all"));
  for (const [key,[label]] of Object.entries(catalogue.signals)) {
    const box = Object.assign(make("input"),{type:"checkbox",value:key,checked:key==="cycle"});
    const node = make("label");
    node.className = "choice";
    node.append(box,label);
    $("signals").append(node);
    $("slice").add(new Option(label,key));
  }
  $("slice").add(new Option("Two or more clues","combined"));
  $("slice").onchange = () => { paintBatch(); announce($("sample").textContent); };
  $("profile").onchange = $("signals").onchange = () => refresh();
  $("reset").onclick = () => {
    $("profile").value = "standard";
    for (const box of $("signals").querySelectorAll("input")) box.checked = box.value === "cycle";
    $("slice").value = "all";
    refresh();
  };
  for (const key of ["request","confirm","insufficient","restart"]) {
    $(key).onclick = () => refresh(key === "restart" ? [] : [...events,key],true);
  }
  for (const key of ["large","contrast","plain"]) $(key).onclick = () => {
    const active = document.documentElement.classList.toggle(key);
    $(key).setAttribute("aria-pressed",String(active));
    if (key === "plain" && current) {
      if (active) $("slice").value = "all";
      paintDecision();
      paintBatch();
    }
  };
  for (const key of ["html","json"]) $(key).onclick = () => exportFile(key);
  $("read").onclick = speak;
  window.speechSynthesis?.getVoices();
  window.addEventListener("pagehide",stopVoice);
  explainMap("mapping",catalogue.mapping);
}
async function start() {
  lockActions(true);
  try {
    await loadData();
    populate();
    await refresh();
  } catch {
    put("error","The demo could not start. Use a current browser with gzip support or run the local Python server.");
    $("error").hidden = false;
    $("lab").setAttribute("aria-busy","false");
  }
}
start();
