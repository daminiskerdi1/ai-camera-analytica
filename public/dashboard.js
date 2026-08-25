const state = {page: 'overview', locationId: 1, days: 1, locations: []};
const content = document.querySelector('#content');
const selector = document.querySelector('#location-select');
const fmt = new Intl.NumberFormat('en-US');

async function api(path, options) {
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Request failed');
  return result;
}

function toast(message) {
  const node = document.querySelector('#toast'); node.textContent = message; node.classList.add('show');
  setTimeout(() => node.classList.remove('show'), 2400);
}

function pageHead(title, subtitle, actions = '') {
  return `<div class="page-head"><div><h1>${title}</h1><p>${subtitle}</p></div>${actions}</div>`;
}

function status(value) { return `<span class="status ${value}">${value}</span>`; }

async function loadLocations() {
  state.locations = await api('/api/locations');
  selector.innerHTML = state.locations.map(x => `<option value="${x.id}">${x.name} • ${x.city}</option>`).join('');
  selector.value = state.locationId;
}

function drawChart(canvas, rows, xKey, yKey, color = '#0d805c') {
  const ratio = window.devicePixelRatio || 1;
  const width = canvas.clientWidth, height = canvas.clientHeight;
  canvas.width = width * ratio; canvas.height = height * ratio;
  const ctx = canvas.getContext('2d'); ctx.scale(ratio, ratio); ctx.clearRect(0, 0, width, height);
  const pad = {l: 36, r: 12, t: 10, b: 30}; const w = width-pad.l-pad.r, h = height-pad.t-pad.b;
  const values = rows.map(x => Number(x[yKey])); const max = Math.max(...values, 1);
  ctx.strokeStyle = '#e3eae7'; ctx.lineWidth = 1; ctx.fillStyle = '#718078'; ctx.font = '11px system-ui';
  for (let i=0;i<4;i++){ const y=pad.t+h*(i/3); ctx.beginPath();ctx.moveTo(pad.l,y);ctx.lineTo(width-pad.r,y);ctx.stroke();ctx.fillText(Math.round(max*(1-i/3)),2,y+4); }
  if (!rows.length) return;
  const points = rows.map((row,i)=>({x:pad.l+(w*(i/Math.max(rows.length-1,1))),y:pad.t+h-(Number(row[yKey])/max*h)}));
  const gradient=ctx.createLinearGradient(0,pad.t,0,height-pad.b);gradient.addColorStop(0,'rgba(13,128,92,.28)');gradient.addColorStop(1,'rgba(13,128,92,0)');
  ctx.beginPath();ctx.moveTo(points[0].x,height-pad.b);points.forEach(p=>ctx.lineTo(p.x,p.y));ctx.lineTo(points.at(-1).x,height-pad.b);ctx.closePath();ctx.fillStyle=gradient;ctx.fill();
  ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));ctx.strokeStyle=color;ctx.lineWidth=3;ctx.lineJoin='round';ctx.stroke();
  ctx.fillStyle='#718078'; rows.forEach((row,i)=>{if(i % Math.ceil(rows.length/6)===0)ctx.fillText(String(row[xKey]).slice(-5),points[i].x-12,height-8);});
}

async function renderOverview() {
  const data = await api(`/api/dashboard?location_id=${state.locationId}&days=${state.days}`);
  const ranges = `<div class="range-tabs">${[[1,'Today'],[7,'7 days'],[30,'30 days']].map(([d,l])=>`<button class="range-btn ${state.days===d?'active':''}" data-days="${d}">${l}</button>`).join('')}</div>`;
  content.innerHTML = pageHead('Overview', 'Anonymous operational insights from your connected cameras.', ranges) + `
    <div class="kpi-grid">
      <article class="card kpi"><div class="kpi-label">VISITORS</div><div class="kpi-value">${fmt.format(data.kpis.visitors)}</div><div class="kpi-meta">${data.kpis.visitor_change >= 0 ? '↑' : '↓'} ${Math.abs(data.kpis.visitor_change)}% vs previous period</div></article>
      <article class="card kpi"><div class="kpi-label">PEAK HOUR</div><div class="kpi-value">${data.kpis.peak_hour}</div><div class="kpi-meta">Highest visitor flow</div></article>
      <article class="card kpi"><div class="kpi-label">AVERAGE DWELL</div><div class="kpi-value">${data.kpis.avg_dwell}<small style="font-size:15px"> min</small></div><div class="kpi-meta">Time spent on location</div></article>
      <article class="card kpi"><div class="kpi-label">OCCUPANCY PEAK</div><div class="kpi-value">${fmt.format(data.kpis.occupancy_peak)}</div><div class="kpi-meta">${data.camera_health.online}/${data.camera_health.total} cameras online</div></article>
    </div>
    <div class="dashboard-grid"><article class="card chart-card"><div class="card-title"><h3>Visitor trend</h3><span>${state.days===1?'By hour':'Last 7 days'}</span></div><canvas id="traffic-chart"></canvas></article>
    <article class="card chart-card"><div class="card-title"><h3>Zone dwell time</h3><span>minutes</span></div><div class="zone-list">${data.zones.length ? data.zones.map((z,i)=>`<div class="zone-row"><div class="zone-label"><b>${z.zone}</b><span>${z.dwell} min</span></div><div class="progress"><i style="width:${Math.min(100,z.dwell/90*100)}%"></i></div></div>`).join('') : '<p>No zone data.</p>'}</div></article></div>`;
  const rows = state.days===1 ? data.hourly : data.daily;
  requestAnimationFrame(()=>drawChart(document.querySelector('#traffic-chart'), rows, state.days===1?'hour':'day', 'visitors'));
  document.querySelectorAll('[data-days]').forEach(btn=>btn.onclick=()=>{state.days=Number(btn.dataset.days);renderOverview();});
}

async function renderAnalytics() {
  const data = await api(`/api/dashboard?location_id=${state.locationId}&days=7`);
  content.innerHTML = pageHead('Analytics', 'Seven-day flow and engagement analysis.', `<a class="btn btn-secondary" href="/api/export/traffic.csv?location_id=${state.locationId}">Export CSV</a>`) + `<div class="card chart-card"><div class="card-title"><h3>Daily visitors</h3><span>7-day view</span></div><canvas id="daily-chart"></canvas></div><div class="dashboard-grid"><article class="card chart-card"><div class="card-title"><h3>Hourly pattern</h3><span>aggregated</span></div><canvas id="hourly-chart"></canvas></article><article class="card chart-card"><div class="card-title"><h3>Key observation</h3></div><h2 style="font-size:28px;margin-top:38px">Peak demand centers around ${data.kpis.peak_hour}.</h2><p style="color:var(--muted);line-height:1.7">Use this window to align staffing, service capacity and promotional activity with measured visitor flow.</p></article></div>`;
  requestAnimationFrame(()=>{drawChart(document.querySelector('#daily-chart'),data.daily,'day','visitors');drawChart(document.querySelector('#hourly-chart'),data.hourly,'hour','visitors','#f3a44a');});
}

async function renderLocations() {
  const rows = await api('/api/locations');
  content.innerHTML = pageHead('Locations', 'Compare camera coverage across the organization.') + `<div class="location-cards">${rows.map(x=>`<article class="card location-card"><span class="pill">${x.business_type}</span><h3>${x.name}</h3><p>${x.city}</p><div class="location-stats"><div><strong>${x.cameras}</strong><small>Cameras</small></div><div><strong>${x.cameras_online}</strong><small>Online</small></div><div><strong>${x.capacity}</strong><small>Capacity</small></div></div></article>`).join('')}</div>`;
}

async function renderCameras() {
  const rows = await api(`/api/cameras?location_id=${state.locationId}`);
  content.innerHTML = pageHead('Cameras', 'Stream and Edge Node health for the selected location.') + table(['Camera','Role','Edge Node','Status','Last seen'], rows.map(x=>[x.name,x.role,x.edge_node||'—',status(x.status),new Date(x.last_seen).toLocaleString()]));
}

function table(headers, rows) { return `<div class="card table-card"><table class="data-table"><thead><tr>${headers.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(cell=>`<td>${cell}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`; }

async function renderReports() {
  const rows = await api(`/api/reports?location_id=${state.locationId}`);
  content.innerHTML = pageHead('Reports','Daily, weekly, monthly and custom business summaries.','<button class="btn btn-primary" id="generate-report">Generate report</button>') + table(['Type','Period start','Period end','Status'],rows.map(x=>[x.report_type,new Date(x.period_start).toLocaleDateString(),new Date(x.period_end).toLocaleDateString(),status(x.status)]));
  document.querySelector('#generate-report').onclick=async()=>{await api('/api/reports/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({location_id:state.locationId,report_type:'Weekly'})});toast('Weekly report generated');renderReports();};
}

async function renderAlerts() {
  const rows = await api('/api/alerts');
  content.innerHTML = pageHead('Alerts','Operational exceptions across all locations.') + table(['Location','Alert','Severity','Status','Action'],rows.map(x=>[x.location_name,x.message,status(x.severity),status(x.status),x.status==='open'?`<button class="btn btn-secondary resolve" data-id="${x.id}">Resolve</button>`:'—']));
  document.querySelectorAll('.resolve').forEach(btn=>btn.onclick=async()=>{await api(`/api/alerts/${btn.dataset.id}/resolve`,{method:'POST'});toast('Alert resolved');renderAlerts();});
}

function renderSettings() {
  content.innerHTML = pageHead('Settings','Organization, privacy and integration configuration.') + `<div class="dashboard-grid"><article class="card chart-card"><div class="card-title"><h3>Organization</h3></div><div class="field"><label>Organization name</label><input value="Adriatik Hospitality"></div><div class="field" style="margin-top:15px"><label>Reporting timezone</label><select><option>Europe/Tirane</option></select></div><button class="btn btn-primary" style="margin-top:20px" onclick="toast('Settings saved')">Save changes</button></article><article class="card chart-card"><div class="card-title"><h3>Privacy profile</h3></div><span class="pill"><i class="dot"></i> Anonymous analytics</span><p style="color:var(--muted);line-height:1.7;margin-top:20px">Facial recognition and biometric identification are disabled. Edge Nodes send event metadata, not continuous video.</p></article></div>`;
}

const renders={overview:renderOverview,analytics:renderAnalytics,locations:renderLocations,cameras:renderCameras,reports:renderReports,alerts:renderAlerts,settings:renderSettings};
async function navigate(page){state.page=page;document.querySelectorAll('.side-link').forEach(x=>x.classList.toggle('active',x.dataset.page===page));document.querySelector('#sidebar').classList.remove('open');content.innerHTML='<div class="empty-state">Loading analytics…</div>';try{await renders[page]();}catch(error){content.innerHTML=`<div class="empty-state"><h2>Could not load data</h2><p>${error.message}</p></div>`;}}
document.querySelectorAll('.side-link').forEach(btn=>btn.onclick=()=>navigate(btn.dataset.page));
selector.onchange=()=>{state.locationId=Number(selector.value);navigate(state.page);};
document.querySelector('#mobile-toggle').onclick=()=>document.querySelector('#sidebar').classList.toggle('open');
window.addEventListener('resize',()=>{if(state.page==='overview')renderOverview();});
loadLocations().then(()=>navigate('overview'));

