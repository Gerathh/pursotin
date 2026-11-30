const $ = s => document.querySelector(s);
const params = new URLSearchParams(location.search);
const preview = params.has("preview");
const sample = preview || params.has("demo");
const fixture = preview ? fetch("static/example.json").then(response => {
  if (!response.ok) throw Error();
  return response.json();
}) : null;
const en = localStorage.getItem("lang") === "en";
const tr = (fi, eng) => en ? eng : fi;
const locale = en ? "en-GB" : "fi-FI";
document.documentElement.lang = en ? "en" : "fi";
const labels = {
  vapaa: tr("Valmis tulostamaan","Ready to print"), tulostaa: tr("Tulostaa","Printing"),
  valmis: tr("Noudettavissa","Ready for pickup"), hairio: tr("Häiriö","Fault"),
  waiting: tr("Odottaa yhteyttä","Waiting for connection"),
  stale: tr("Ei tuoretta tilatietoa","No recent signal"),
  keskeytynyt: tr("Keskeytynyt","Interrupted")
};
const cards = new Map();
const previous = new Map();
let connected = false;
let notifications = false;
function wall(active) {
  document.body.classList.toggle("wall",active);
  $("#wall").textContent = active ? tr("Poistu infonäytöstä","Exit wall display") : tr("Infonäyttö","Wall display");
  $("#wall").setAttribute("aria-pressed", String(active));
}
wall(false);
$("#wall").onclick = async () => {
  const active = !document.body.classList.contains("wall");
  wall(active);
  try {
    if (active) await document.documentElement.requestFullscreen();
    else if (document.fullscreenElement) await document.exitFullscreen();
  } catch { /* Display layout also works in a window. */ }
};
document.addEventListener("fullscreenchange", () => wall(Boolean(document.fullscreenElement)));
$("#lang-label").textContent = en ? "EN" : "FI";
$("#lang").setAttribute("aria-label", en ? "Switch language to Finnish" : "Vaihda kieleksi englanti");
$("#lang").title = en ? "Suomi" : "English";
$("#lang").onclick = () => { localStorage.setItem("lang", en ? "fi" : "en"); location.reload(); };
$("#mode").textContent = sample ? tr("Avaa live-taulu","Open live board") : tr("Katso esimerkki","Explore example");
$("#mode").href = preview ? "../" : sample ? "/" : "/?demo";
if (preview) $("#mode").textContent = tr("Projektin sivulle","Project website");
$("#title").textContent = tr("3D-tulostimien tilataulu","3D printer board");
$("#subtitle").textContent = sample ? tr("Esimerkkilaboratorio · Kuvitteellinen tilanne ja historia","Example lab · Fictional snapshot and history") : tr("Tulostuslaboratorion tilanne","Print laboratory status");
$("#alerts").hidden = sample || !("Notification" in window) || !window.isSecureContext;
$("#alerts").textContent = tr("Selainilmoitukset","Browser alerts");
$("#alerts").onclick = async () => {
  try {
    notifications = !notifications && await Notification.requestPermission() === "granted";
  } catch { notifications = false; }
  $("#alerts").setAttribute("aria-pressed", String(notifications));
  $("#alerts").textContent = notifications ? tr("Ilmoitukset käytössä","Alerts enabled") : tr("Ilmoitukset pois","Alerts off");
};
function clock(seconds, date=false) {
  const d = new Date(seconds*1000);
  return date ? d.toLocaleString(locale) : d.toLocaleTimeString(locale,{hour:"2-digit",minute:"2-digit"});
}
async function showHistory(details, id="") {
  if (!details.open) return;
  const box = details.querySelector(".facts:last-child");
  try {
    const params = new URLSearchParams({demo:sample?"1":"0",printer:id});
    let data;
    if (preview) {
      data=(await fixture).history[id];
    } else {
      const response = await fetch("/api/history?"+params);
      if (!response.ok) throw Error();
      data=await response.json();
    }
    const device = id => lastData[id]?.nimi ? lastData[id].nimi+" (#"+id+")" : "#"+id;
    const outcome = r => r.result === "valmis" ? tr("Onnistunut","Completed") : labels[r.result]||"—";
    const rankings = data.printers.map(r => device(r.printer)+" · "+r.jobs+" "+tr("työtä","jobs")+" · "+
      (r.seconds/3600).toFixed(1)+" h · "+tr("valmiit","completed")+" "+r.success+" · "+tr("häiriöt","faults")+" "+r.failed+
      " · "+Math.round(r.seconds/6048)+" %");
    const recent = data.recent.map(r => clock(r.end,true)+" · "+device(r.printer)+" · "+(r.file||"—")+" · "+outcome(r)+
      (r.picked ? " · "+tr("noutoviive","pickup delay")+" "+Math.round((r.picked-r.end)/60)+" min" : ""));
    box.textContent = rankings.length ? [tr("Tulostusajan mukaan · osuus viikon tunneista","By print time · share of the week"),...rankings,"",tr("Viimeisimmät työt","Recent jobs"),...recent].join("\n") : tr("Ei päättyneitä töitä viimeisen 7 päivän ajalta.","No finished jobs in the past 7 days.");
  } catch { box.textContent = tr("Historiaa ei voitu ladata.","History unavailable."); }
}
const historyPanel = $("#history");
historyPanel.querySelector("summary").textContent = tr("Laboratorion historia · 7 päivää","Lab history · 7 days");
historyPanel.ontoggle = () => showHistory(historyPanel);
function createCard(id) {
  const card = document.createElement("article");
  card.innerHTML = '<div class="yla"><h2></h2><span class="merkki"></span></div><div class="alateksti"></div><div class="rivi2"></div><div class="palkki"><div class="taytto"></div></div><p class="warning"></p><details class="secondary"><summary></summary><div class="facts sensors"></div><a class="camera" target="_blank" rel="noopener noreferrer"></a><div class="facts"></div></details><button class="nouto"></button><div class="noutoviesti" role="status"></div>';
  const details = card.querySelector("details");
  details.querySelector("summary").textContent = tr("Lisätiedot ja historia","Details and history");
  details.ontoggle = () => showHistory(details,id);
  const collect = card.querySelector("button");
  collect.textContent = tr("Merkitse noudetuksi","Mark collected");
  collect.onclick = async () => {
    const token = collect.dataset.fault;
    collect.disabled = true;
    card.dataset.busy = "1";
    try {
      const response = await fetch("/api/tulostin/"+encodeURIComponent(id)+(token?"/hairio/kuittaa":"/noudettu"),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(token?{token}:{})});
      if (!response.ok) throw Error(response.status === 401 ? tr("Kirjaudu operator-tunnuksella.","Operator login required.") : tr("Kuittaus epäonnistui.","Acknowledgement failed."));
      card.querySelector(".noutoviesti").textContent = token ? tr("Häiriö kuitattu.","Fault acknowledged.") : tr("Nouto kuitattu.","Collection confirmed.");
    } catch(e) { card.querySelector(".noutoviesti").textContent=e.message; }
    finally { delete card.dataset.busy; }
  };
  cards.set(id,card); $("#taulu").append(card);
  return card;
}
function render(data) {
  const counts = {};
  for (const [id,card] of cards) if (!(id in data)) { card.remove();cards.delete(id);previous.delete(id); }
  for (const [id,t] of Object.entries(data)) {
    const card = cards.get(id)||createCard(id);
    const state = t.fault_token ? "hairio" : t.stale || (!sample && !connected) ? "stale" : t.tila;
    counts[state] = (counts[state]||0)+1;
    const name = t.nimi || tr("Tulostin ","Printer ")+id;
    if (notifications && previous.has(id) && previous.get(id)!==state && ["valmis","hairio","vapaa"].includes(state)) new Notification(name,{body:labels[state]});
    if (previous.get(id)!==state || card.dataset.incident!==(t.fault_token || "")) card.querySelector(".noutoviesti").textContent="";
    card.dataset.incident=t.fault_token || "";
    previous.set(id,state);
    card.className = "kortti "+(Object.hasOwn(labels,state)?state:"stale");
    card.querySelector("h2").textContent=name;
    card.querySelector(".merkki").textContent=labels[state]||"—";
    card.querySelector(".alateksti").textContent=[t.malli,t.tiedosto].filter(Boolean).join(" · ");
    const hasProgress = state==="tulostaa" && Number.isFinite(Number(t.edistyminen));
    const pct = Math.max(0,Math.min(100,Number(t.edistyminen)||0));
    card.querySelector(".palkki").hidden=!hasProgress;
    card.querySelector(".taytto").style.width=pct+"%";
    const eta = t.eta_updated && Number.isFinite(Number(t.jaljella)) ? t.eta_updated+Number(t.jaljella) : null;
    card.querySelector(".rivi2").textContent = [hasProgress?pct+" %":"",state==="tulostaa" && eta ? tr("Valmistuu noin ","ETA ")+clock(eta):"",state==="tulostaa" && t.jaljella!=null ? tr("Jäljellä ","Remaining ")+Math.ceil(Number(t.jaljella)/60)+" min":""].filter(Boolean).join(" · ");
    card.querySelector(".warning").textContent=t.grammat!=null && Number(t.grammat)<100 ? tr("Filamentti vähissä","Low filament")+" · "+t.grammat+" g":"";
    if (t.fault_token) {
      const notes = [card.querySelector(".warning").textContent];
      notes.push(t.fault_acknowledged ? tr("Häiriö kuitattu","Fault acknowledged") : tr("Odottaa kuittausta","Awaiting acknowledgement"));
      if (t.stale || !connected) notes.push(labels.stale);
      card.querySelector(".warning").textContent = notes.filter(Boolean).join(" · ");
    }
    card.querySelector(".sensors").textContent=[
      [tr("Filamentti","Filament"),[t.filamentti,t.grammat==null?"":t.grammat+" g"].filter(Boolean).join(" · ")],
      [tr("Työn omistaja","Job owner"),t.omistaja],[tr("Suutin / alusta","Nozzle / bed"),(t.suutin??"—")+" / "+(t.alusta??"—")+" °C"],
      [tr("Viimeisin viesti","Last message"),t.seen?clock(t.seen,true):"—"]].map(([k,v])=>k+" · "+(v||"—")).join("\n");
    const camera=card.querySelector(".camera");
    camera.hidden=true;
    if (t.kamera) {
      try {
        const url=new URL(t.kamera);
        if (["https:","http:"].includes(url.protocol) && !url.username && !url.password) {
          camera.href=url.href;camera.hidden=false;camera.textContent=tr("Avaa kamerakuva","Open camera");
        }
      } catch { /* Incomplete camera URL. */ }
    }
    if (state==="valmis" && t.state_since && Date.now()/1000-t.state_since>=3600) {
      card.querySelector(".warning").textContent+=" · "+tr("Odottaa noutoa yli tunnin","Waiting for pickup over an hour");
      if (notifications && card.dataset.reminded!==String(t.state_since)) {
        new Notification(name,{body:tr("Työ odottaa noutoa","Print awaiting pickup")});
        card.dataset.reminded=String(t.state_since);
      }
    }
    const button=card.querySelector("button");
    button.dataset.fault=t.fault_token || "";
    button.textContent=t.fault_token ? tr("Kuittaa häiriö","Acknowledge fault") : tr("Merkitse noudetuksi","Mark collected");
    button.hidden=sample || (t.fault_token ? t.fault_acknowledged : t.tila!=="valmis");
    button.disabled=!!card.dataset.busy || (!t.fault_token && (!connected || state!=="valmis"));
  }
  $("#yhteenveto").replaceChildren(...["vapaa","tulostaa","valmis","hairio","waiting","stale"].filter(s=>!["waiting","stale"].includes(s)||counts[s]).map(s=>{
    const tile=document.createElement("div");tile.className="tilasto tilasto-"+s;
    const num=document.createElement("strong");num.textContent=counts[s]||0;
    const label=document.createElement("span");label.textContent=labels[s];tile.append(num,label);return tile;
  }));
}
let lastData={};
async function poll() {
  try {
    if (preview) {
      lastData=(await fixture).printers;
    } else {
      const res=await fetch(sample?"/api/demo":(params.has("simulator")?"/api/tilat?simulator":"/api/tilat"),{cache:"no-store",signal:AbortSignal.timeout(5000)});
      if (!res.ok) throw Error();
      lastData=await res.json();
      connected=!sample && res.headers.get("X-MQTT-Connected")==="1";
    }
    $("#connection").textContent=sample?tr("Esimerkkitiedot","Example data"):connected?(Object.keys(lastData).length?tr("Yhdistetty","Connected"):tr("Odotetaan ensimmäistä tulostinta","Waiting for first printer")):tr("MQTT-yhteys poikki","MQTT disconnected");
  } catch {connected=false;$("#connection").textContent=tr("Palvelimeen ei saada yhteyttä","Server unreachable");}
  render(lastData);
  if (!sample) setTimeout(poll,1000);
}
poll();
