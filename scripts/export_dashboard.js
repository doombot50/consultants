// Export step: run in the browser console on https://finance.charliestephens.xyz/
// It reads the dashboard's yearly expenditure files (2016 onward), keeps payments from
// DEM-party committees plus committees with no party that don't lean Republican,
// and downloads la_dem_consultant_agg.csv (one row per payee-client pair).
//
// A no-party committee leans Republican when its name is plainly Republican, or when more
// than 65% of its traceable spending went to GOP candidates or to vendors that are paid
// more than 80% by GOP candidates. Committees with under $5K of traceable spending stay in.
// Caucus members whose committees are filed without a party are listed in KEEP and always
// stay in: a legislator's rent and dues go to vendors mostly paid by Republicans, which can
// make a Democrat's no-party committee look Republican-leaning.
(async () => {
  const FIRST_YEAR = 2016, LAST_YEAR = new Date().getFullYear();
  const KEEP = new Set(["Patricia Moore"]);   // no-party committees of caucus members (see rosters.py)
  async function loadYear(y) {
    const r = await fetch(`/data/expenditures_yr${y}.json.gz`);
    if (!r.ok) return [];
    const text = await new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).text();
    return text.split("\n").filter(Boolean).map(l => JSON.parse(l));
  }
  const all = [];
  for (let y = FIRST_YEAR; y <= LAST_YEAR; y++) for (const r of await loadYear(y)) all.push(r);

  const N = s => (s || "").toUpperCase().replace(/[^A-Z ]/g, " ").replace(/\b(JR|SR|II|III|IV)\b/g, "").replace(/\s+/g, " ").trim();
  const key = s => { const w = N(s).split(" ").filter(x => x.length > 1); return w.length ? w[0] + " " + w[w.length - 1] : ""; };

  // Party of each candidate name, so payments from PACs to candidates can be traced.
  const cp = {};
  for (const r of all) if (r.party === "DEM" || r.party === "REP") {
    const k = key(r.candidate); if (!k) continue;
    if (!cp[k]) cp[k] = r.party; else if (cp[k] !== r.party) cp[k] = "MIX";
  }
  // How much each vendor is paid by DEM vs REP candidates.
  const V = {};
  for (const r of all) {
    const v = N(r.contributor), o = V[v] || (V[v] = { d: 0, r: 0 });
    if (r.party === "DEM") o.d += +r.amount || 0;
    if (r.party === "REP") o.r += +r.amount || 0;
  }
  // Lean of each no-party committee.
  const C = {};
  for (const r of all) {
    if (r.party === "DEM" || r.party === "REP") continue;
    const c = C[r.candidate] || (C[r.candidate] = { n: r.candidate, gd: 0, gr: 0, vd: 0, vr: 0 });
    const a = +r.amount || 0, p = cp[key(r.contributor)];
    if (p === "DEM") c.gd += a; else if (p === "REP") c.gr += a;
    else { const v = V[N(r.contributor)]; if (v && v.d + v.r > 50000) { if (v.r / (v.d + v.r) > 0.8) c.vr += a; else if (v.d / (v.d + v.r) > 0.8) c.vd += a; } }
  }
  const gopName = /REPUBLICAN|\bGOP\b|CONSERVATIVE|TRUMP|MAGA|\bLABI\b|LANDRY|CASSIDY|SCALISE|PATRIOT/i;
  for (const c of Object.values(C)) {
    const sr = c.gr + c.vr, sd = c.gd + c.vd;
    c.lean = gopName.test(c.n) ? "R-name" : (sr + sd < 5000 ? "?" : (sr / (sr + sd) > 0.65 ? "R" : (sd / (sr + sd) > 0.65 ? "D" : "mix")));
  }

  // Aggregate to payee x client.
  const norm = s => N(s).replace(/\b(LLC|INC|L L C|CORP|CO|LTD|THE|GROUP)\b/g, "").replace(/\s+/g, " ").trim();
  const A = {};
  for (const r of all) {
    let kind;
    if (r.party === "DEM") kind = "DEM";
    else if (r.party === "REP") continue;
    else { const c = C[r.candidate]; if (!KEEP.has(r.candidate) && (!c || /^R/.test(c.lean))) continue; kind = "PAC"; }
    const pk = norm(r.contributor), k = pk + "\t" + r.candidate + "\t" + kind;
    const o = A[k] || (A[k] = { pk, raw: r.contributor, city: r.city || "", cl: r.candidate, kind, amt: 0, rec: 0, y0: 9999, y1: 0, n: 0 });
    const a = +r.amount || 0, y = +r.date.slice(0, 4);
    o.amt += a; if (r.date >= "2023") o.rec += a;
    if (y < o.y0) o.y0 = y; if (y > o.y1) o.y1 = y; o.n++;
  }
  const q = s => '"' + String(s).replace(/"/g, '""') + '"';
  const lines = ["payee_norm,payee_raw,city,client,kind,amount,amount_2023plus,first_year,last_year,payments"];
  for (const o of Object.values(A)) lines.push([q(o.pk), q(o.raw), q(o.city), q(o.cl), o.kind, o.amt.toFixed(2), o.rec.toFixed(2), o.y0, o.y1, o.n].join(","));
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" }));
  a.download = "la_dem_consultant_agg.csv";
  document.body.appendChild(a); a.click();
  console.log(`${lines.length - 1} payee-client rows`);
})();
