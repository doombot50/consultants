{
const D=window.D;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money=n=>n>=1e6?"$"+(n/1e6).toFixed(2)+"M":n>=1e4?"$"+Math.round(n/1e3)+"K":"$"+Math.round(n).toLocaleString();
const byK={};D.members.forEach(m=>byK[m.k]=m);
const last=m=>m.n.replace(/ (Jr\.|Sr\.|II|III)$/,"").split(" ").pop();
const lbl=m=>(m.ch==="senate"?"Sen. ":"Rep. ")+last(m);
const grid=document.getElementById("grid"),card=document.getElementById("card"),who=document.getElementById("who");
let ch="house",cur=null;
function seatOf(chn,s){return D.members.find(m=>m.ch===chn&&m.s===s)}
function fillWho(){who.innerHTML=D.members.filter(m=>m.ch===ch).sort((a,b)=>last(a).localeCompare(last(b))).map(m=>`<option value="${m.k}">${esc(m.n)} (District ${m.d})</option>`).join("")}
function drawGrid(){
 const C=D.ch[ch],sims={};
 if(cur) cur.sim.forEach(s=>sims[s[0]]=s[1]);
 grid.className="grid "+ch;
 const A=C.aisles||{},ncol=C.rows[0].length;
 grid.style.gridTemplateColumns=Array.from({length:ncol},(_,i)=>"minmax(0,1fr)"+(A[i+1]?(A[i+1]==="A"?" var(--aA)":" var(--aa)"):"")).join(" ");
 const ais=ci=>A[ci+1]?`<div class="aisle ${A[ci+1]}" aria-hidden="true"></div>`:"";
 grid.innerHTML=C.rows.map(r=>r.map((s,ci)=>{
  if(!s) return '<div class="seat empty"></div>'+ais(ci);
  const m=seatOf(ch,s),nm=C.seats[s],dist=C.dist[s];
  if(!m){const v=/Vacant/.test(nm);return `<div class="seat${v?" vac":""}" title="${esc(nm)}, District ${dist}, seat ${s}"><b>${dist}</b><span class="ln">${esc(v?"Vacant":nm)}</span></div>`+ais(ci)}
  const nod=!m.firms.length;let st="";
  if(cur&&!nod&&m.k!==cur.k){const v=sims[m.k]||0;st=`style="background:color-mix(in srgb,var(--blue) ${Math.round(8+92*v)}%,var(--blue0));color:${v>.35?"#fff":"var(--ink)"}"`}
  return `<button type="button" class="seat dem${nod?" nodata":""}${cur&&m.k===cur.k?" sel":""}" data-k="${m.k}" ${st} title="${esc(m.n)}, District ${m.d}, seat ${s}" aria-label="${esc(m.n)}, District ${m.d}, seat ${s}"><b>${m.d}</b><span class="ln">${esc(last(m))}</span></button>`+ais(ci);
 }).join("")).join("");
 document.getElementById("dais").innerHTML=`<strong>Rostrum</strong>${esc(C.dais)}`;
 document.getElementById("asof").textContent="Layout from the "+C.asOf+". Dashed gaps are aisles. Numbers on seats are district numbers; hover a seat for its seat number.";
 document.querySelectorAll(".tab").forEach(b=>b.setAttribute("aria-pressed",b.dataset.ch===ch));
 document.getElementById("sharedh").textContent="Firms that work for more than one "+(ch==="senate"?"senator":"representative");
 document.getElementById("shared").innerHTML=C.top.map(([f,a])=>`<tr><td data-l="Firm"><strong>${esc(f)}</strong></td><td data-l="Members">${D.members.filter(m=>m.ch===ch&&m.firms.some(x=>x[0]===f)).map(m=>`<button class="chip" data-k="${m.k}">${esc(last(m))}</button>`).join("")}</td><td class="n" data-l="Paid">${money(a)}</td></tr>`).join("")||'<tr><td colspan="3">No firm works for more than one member here.</td></tr>';
}
const R=window.R||{};
const pdf=rn=>"https://eap.ethics.la.gov/CFSearch/"+encodeURIComponent(rn)+".pdf";
const fdate=d=>{const[y,mo,da]=d.split("-");return `${+mo}/${+da}/${y}`};
const cents=n=>"$"+n.toLocaleString("en-US",{minimumFractionDigits:n%1?2:0,maximumFractionDigits:2});
function receipts(m,f){
 const list=(R[m.k]||{})[f];
 if(!list||!list.length) return `<div class="sub rc-none">No matching payment found in the current Board of Ethics filings.</div>`;
 const nf=f.toUpperCase().replace(/[^A-Z]/g,"");
 return `<details class="rc"><summary>${list.length} payment${list.length>1?"s":""} · source filings</summary><table><thead><tr><th>Date</th><th class="n">Amount</th><th>Filing</th></tr></thead><tbody>${list.map(([d,a,rn,p])=>`<tr><td>${fdate(d)}${p.toUpperCase().replace(/[^A-Z]/g,"").startsWith(nf)?"":`<span class="as">filed as ${esc(p)}</span>`}</td><td class="n">${cents(a)}</td><td><a href="${pdf(rn)}" target="_blank" rel="noopener">${esc(rn)} ↗</a></td></tr>`).join("")}</tbody></table></details>`;
}
function render(){
 const m=cur,share=m.total?Math.round(100*m.cons/m.total)+"%":"–";
 let h=`<button type="button" class="back">↑ Back to seating chart</button><h2>${esc(m.n)}</h2><p class="where">${m.ch==="senate"?"Senate":"House"} District ${m.d}, ${esc(m.c)}. Seat ${m.s}.</p>
 <div class="figs"><div>Campaign spending<strong>${m.pending?"–":money(m.total)}</strong></div><div>To consultants<strong>${m.pending?"–":money(m.cons)}</strong></div><div>Share<strong>${share}</strong></div></div>`;
 if(m.pending) h+=`<p class="empty-note">Campaign spending for this member has not been added yet.</p>`;
 else if(!m.total) h+=`<p class="empty-note">No state campaign committee for this member matched in the export.</p>`;
 else if(!m.firms.length) h+=`<p class="empty-note">No payments to consulting firms found. Spending went mostly to the payees below.</p>`;
 else{
  const top=m.firms[0][1];
  h+=`<h3>Consultants</h3>`+m.firms.map(([f,a,y0,y1])=>{
   const F=D.firms[f]||{pacs:[],npac:0};
   const others=D.members.filter(o=>o.k!==m.k&&o.firms.some(x=>x[0]===f));
   const pac=F.pacs.length?`PAC and issue clients statewide: ${F.pacs.map(p=>esc(p[0])).join(", ")}${F.npac>3?` and ${F.npac-3} more`:""}`:"";
   return `<div class="row"><span class="nm">${esc(f)}</span><span class="amt">${money(a)}</span><div class="bar"><i style="width:${Math.max(2,100*a/top)}%"></i></div><div class="sub">${y0===y1?y0:y0+"–"+y1}${others.length?". Also hired by ":""}${others.map(o=>`<button class="chip" data-k="${o.k}">${esc(lbl(o))}</button>`).join("")}</div>${pac?`<div class="sub">${pac}</div>`:""}${receipts(m,f)}</div>`;
  }).join("");
  h+=`<h3>Most similar consultant mix</h3>`+(m.sim.length?m.sim.map(([k,v,sh])=>`<div class="row"><button class="chip" data-k="${k}" style="justify-self:start;font-weight:700">${esc(byK[k].n)}<span class="tag">${byK[k].ch==="senate"?"Senate":"House"} ${byK[k].d}</span></button><span class="amt">${Math.round(v*100)}%</span><div class="bar sim"><i style="width:${Math.max(2,v*100)}%"></i></div><div class="sub">Shared: ${sh.map(esc).join(", ")}</div></div>`).join(""):`<p class="empty-note">No other Democratic legislator uses any of these firms.</p>`);
 }
 if(m.other&&m.other.length) h+=`<details style="margin-top:14px"><summary>Largest other payees</summary>${m.other.map(([n,a])=>`<div class="row"><span>${esc(n)}</span><span class="amt">${money(a)}</span></div>`).join("")}</details>`;
 const cf=n=>`<a href="https://finance.charliestephens.xyz/#/campaign/${encodeURIComponent(n)}" target="_blank" rel="noopener">${esc(n)}</a>`;
 h+=`<p class="sub cf" style="margin-top:12px">${m.committees.length?`Full campaign finance record: ${m.committees.map(cf).join("; ")}`:"Committees matched: none"}</p>`;
 card.innerHTML=h;
}
function select(k){const m=byK[k];if(!m)return;if(m.ch!==ch){ch=m.ch;fillWho()}cur=m;who.value=k;drawGrid();render();try{history.replaceState(null,"","#"+k)}catch(e){}}
const phone=matchMedia("(max-width:600px)");
const smooth=matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth";
document.addEventListener("click",e=>{if(e.target.closest(".back")){document.querySelector(".chamber").scrollIntoView({behavior:smooth});return}const b=e.target.closest("[data-k]");if(b){select(b.dataset.k);if(phone.matches)card.scrollIntoView({behavior:smooth});return}const t=e.target.closest(".tab");if(t&&t.dataset.ch!==ch){ch=t.dataset.ch;fillWho();const first=D.members.filter(m=>m.ch===ch).sort((a,b)=>b.cons-a.cons)[0];select(first.k)}});
who.addEventListener("change",()=>select(who.value));
fillWho();
const h0=location.hash.slice(1);
select(byK[h0]?h0:"h102");
window.addEventListener("hashchange",()=>{const k=location.hash.slice(1);if(byK[k]&&(!cur||cur.k!==k))select(k)});
}
