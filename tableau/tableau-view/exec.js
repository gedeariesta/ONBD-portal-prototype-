/* Executive View renderer. Data: data.js. Kit: ../design-package. */
(function () {
  'use strict';
  const D = window.ONBD, V = window.TabViz, G = window.ONBD_GEO;
  const $ = s => document.querySelector(s);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const tip = rows => `data-tip="${esc(JSON.stringify(rows))}"`;
  const fmtInt = n => n.toLocaleString('en-US');

  /* Data status, as agreed on Dec 10: shown as the tile's left bar and in a color legend */
  const ST = { g: { label: 'Available', color: '#4CAF50' }, a: { label: 'Partial', color: '#FFC107' }, r: { label: 'Missing', color: '#F44336' } };
  const ST_LONG = { g: 'Available: in Helix today', a: 'Partial: the data exists, but needs blending or a path into Helix', r: 'Missing: a piece of it isn\'t captured yet' };
  const KIND = { real: 'Actual', sample: 'Sample', none: 'Not measured' };
  const PH = { p1: 'Phase 1', tbc: 'TBC', ns: 'Later' };
  const ADOPTED = 'Recommended by PEX workforce insights (Nov 26). Adopted Dec 10, can be removed later. Sign-off to confirm (Janine, likely Pete).';
  $('#statusLegend').innerHTML = V.legend({ title: 'Data Status', items: ['g', 'a', 'r'].map(k => ST[k].label), colors: ['g', 'a', 'r'].map(k => ST[k].color), inline: true });
  $('#statusLegend .tab-legend').style.marginLeft = 'auto';
  $('#statusLegend').style.marginLeft = 'auto';

  /* ---------------- KPI strip ---------------- */
  function tileHtml(t) {
    const rows = [['Measure', t.name], ['Phase', PH[t.phase] || '-']]
      .concat(t.adopted ? [['Status', ADOPTED]] : [])
      .concat([['Value', t.value + (t.kind === 'sample' ? ' (sample)' : '')], ['Data Status', ST_LONG[t.status]], ['Source', t.src]])
      .concat(t.q ? [['Survey Questions', t.q]] : [])
      .concat([['Field Type', t.type], ['Note', t.note]]);
    const body = `<div class="t-row"><span class="t-val">${esc(t.value)}</span><span class="t-tgt">${esc(t.target)}</span>${t.gap ? `<span class="t-gap">${esc(t.gap)}</span>` : ''}</div>` +
      (t.delta ? `<div class="t-delta">${esc(t.delta)}</div>` : '');
    const src = t.kind === 'real' ? (t.foot ? `${esc(t.foot)}<br>${esc(t.period)}` : esc(t.period)) : 'Sample value';
    return `<div class="tile ${t.kind}${t.trend ? ' has-trend' : ''}" style="--st:${ST[t.status].color}" ${tip(rows)}>
      <div class="t-name">${esc(t.name)}${t.phase ? `<span class="t-ph ${t.phase}">${PH[t.phase]}</span>` : ''}${t.adopted ? '<span class="t-ph sug">Adopted</span>' : ''}</div>${body}
      ${t.trend ? `<div class="t-trend" data-trend="${t.id}"></div>` : ''}
      <div class="t-src">${src}</div></div>`;
  }

  /* Trend inside a tile: a line sheet with axes hidden, first and last month labelled, optional target line */
  function miniTrend(el, t) {
    const w = el.clientWidth || 170, h = el.clientHeight || 56, v = t.trend, m = D.months;
    const all = t.ref != null ? v.concat(t.ref) : v, lo = Math.min(...all), hi = Math.max(...all), pad = (hi - lo) * .2 || 1;
    const x = i => 6 + i * (w - 12) / (v.length - 1), y = d => 4 + (hi + pad - d) / (hi - lo + 2 * pad) * (h - 18);
    const f = d => (d % 1 ? d.toFixed(1) : d) + (t.unit || '');
    let s = `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(t.name)} by month">`;
    if (t.ref != null) s += `<line x1="0" x2="${w}" y1="${y(t.ref).toFixed(1)}" y2="${y(t.ref).toFixed(1)}" stroke="#898989" stroke-dasharray="3 3"/><text class="mt" x="2" y="${(y(t.ref) + 11).toFixed(1)}">${f(t.ref)}</text>`;
    s += `<path d="M${v.map((d, i) => x(i).toFixed(1) + ',' + y(d).toFixed(1)).join('L')}" fill="none" stroke="#4E79A7" stroke-width="1.6" stroke-linejoin="round"/>`;
    v.forEach((d, i) => {
      const last = i === v.length - 1;
      s += `<circle cx="${x(i).toFixed(1)}" cy="${y(d).toFixed(1)}" r="${last ? 2.8 : 6}" fill="${last ? '#4E79A7' : 'transparent'}" ${tip([['Month', m[i] + ' 2026'], [t.name, f(d) + ' (sample)']])}/>`;
    });
    s += `<text class="mt" x="2" y="${h - 2}">${m[0]}</text><text class="mt" x="${w - 2}" y="${h - 2}" text-anchor="end">${m[m.length - 1]}</text>`;
    el.innerHTML = s + '</svg>';
  }

  const row = (sec, cls) => `<div class="kgrp ${cls || ''}"><div class="c-head"><span>${esc(sec.label)}</span><small>${esc(sec.sub || '')}</small></div><div class="ktiles" style="grid-template-columns:repeat(${sec.cols},1fr)">${sec.tiles.map(tileHtml).join('')}</div></div>`;
  const [out, nh, hm, pex] = D.sections;
  $('#kpis').innerHTML = `<div class="krow">${row(out, 'out')}</div><div class="krow">${row(nh)}</div><div class="krow" style="grid-template-columns:1fr 1fr">${row(hm)}${row(pex)}</div>`;
  out.tiles.forEach(t => { if (t.trend) miniTrend(document.querySelector(`[data-trend="${t.id}"]`), t); });

  /* ---------------- Map: filled map, Web Mercator ---------------- */
  const LAT0 = 78, LAT1 = -58, merc = l => Math.log(Math.tan(Math.PI / 4 + (Math.max(LAT1, Math.min(LAT0, l)) * Math.PI / 180) / 2));
  const proj = (lon, lat) => [(lon + 180) / 360 * G.w, (merc(LAT0) - merc(lat)) / (merc(LAT0) - merc(LAT1)) * G.h];
  const regionBy = Object.fromEntries(D.regions.map(r => [r.key, r]));
  const wsum = {};
  Object.values(D.countries).forEach(([r, w]) => wsum[r] = (wsum[r] || 0) + w);
  D.points.forEach(p => wsum[p.region] = (wsum[p.region] || 0) + p.w);
  const hiresOf = (r, w) => Math.round(regionBy[r].hires * w / wsum[r]);
  const mapTip = (name, r, w) => tip([['Country', name], ['Region', regionBy[r].label], ['New Hires', fmtInt(hiresOf(r, w)) + ' (sample)']]);

  let m = `<svg viewBox="70 75 880 440" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Map of new hires by region">`;
  G.countries.forEach(c => {
    const hit = D.countries[c.id];
    m += hit ? `<path class="ctry mark" data-region="${hit[0]}" d="${c.d}" fill="${regionBy[hit[0]].color}" ${mapTip(c.name, hit[0], hit[1])}/>` : `<path class="land" d="${c.d}"/>`;
  });
  D.points.forEach(p => {
    const [x, y] = proj(p.lon, p.lat);
    m += `<circle class="mark" data-region="${p.region}" cx="${x}" cy="${y}" r="4" fill="${regionBy[p.region].color}" stroke="#fff" stroke-width="1" ${mapTip(p.name, p.region, p.w)}/>`;
  });
  D.regions.forEach(r => {
    const [x, y] = proj(r.lon, r.lat);
    m += `<g class="rlbl" data-region="${r.key}" pointer-events="none"><text x="${x}" y="${y - 6}" text-anchor="middle" class="n">${fmtInt(r.hires)}</text><text x="${x}" y="${y + 13}" text-anchor="middle">${esc(r.label)}</text></g>`;
  });
  $('#map').innerHTML = m + '</svg>';
  $('#regionLegend').innerHTML = V.legend({ title: 'Region', items: D.regions.map(r => r.label), colors: D.regions.map(r => r.color), inline: true });

  function highlightRegion(key) {
    document.querySelectorAll('#map [data-region]').forEach(el => el.classList.toggle('faded', !!key && el.dataset.region !== key));
    $('#fRegion').value = key || '(All)';
  }
  $('#map').addEventListener('click', e => {
    e.stopPropagation();
    const el = e.target.closest('[data-region]'), cur = $('#fRegion').value;
    highlightRegion(el && el.dataset.region !== cur ? el.dataset.region : null);
  });
  $('#fRegion').addEventListener('change', e => highlightRegion(e.target.value === '(All)' ? null : e.target.value));
  document.querySelectorAll('#regionLegend .lg-item').forEach((it, i) => it.addEventListener('click', () => highlightRegion($('#fRegion').value === D.regions[i].key ? null : D.regions[i].key)));

  V.hbar('#arr', { dim: 'Work Arrangement', measure: '% of new hires (sample)', format: 'pct', max: 1, rowHeight: 19, sort: false,
    data: D.arrangement.map(a => ({ label: a.label, value: a.value, color: a.color })) });

  V.line('#trend', { x: D.months, xField: 'Month', measure: 'New Hires', format: 'int', height: 84, markers: true, zero: false,
    series: [{ name: 'New Hires', values: D.hiresByMonth, color: '#4E79A7' }] });

  /* ---------------- First 90 Days (sample) ---------------- */
  $('#f90Legend').innerHTML = V.legend({ title: '', items: ['Early Readiness', 'Support & Connection', 'Role Clarity'], colors: D.first90.map(x => x.color), inline: true });
  const P = D.productivity;
  $('#prodLegend').innerHTML = V.legend({ title: '', items: ['New hire', 'Manager (HM90_03)'], colors: ['#4E79A7', '#F28E2B'], inline: true });
  /* Heights come from the layout, so draw again once the web font has loaded (it changes the header heights) */
  const drawF90 = () => {
    const H = Math.max(150, ($('#f90').clientHeight || 220) - 2);
    V.line('#f90', { x: D.waves, xField: 'Survey Wave', dim: 'Bucket', measure: '% Favorable (sample)', format: v => v + '%', height: H, markers: true, zero: false,
      series: D.first90 });
    V.line('#prod', { x: P.x, xField: 'Wave', dim: 'View', measure: '% Favorable (sample)', format: v => v + '%', height: H, markers: true, zero: false,
      refLine: P.target, refLabel: 'Target ' + P.target,
      series: [{ name: 'New hire', values: P.newHire, color: '#4E79A7' }, { name: 'Manager (HM90_03)', values: P.manager, color: '#F28E2B' }] });
  };
  drawF90();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(drawF90);

  $('#revert').addEventListener('click', () => { $('#fPersona').value = 'All'; highlightRegion(null); });

  /* ---------------- Fit / 100% ---------------- */
  let zoom = 'fit';
  function applyZoom() {
    const stage = document.querySelector('section:not([hidden]) .stage') || $('#exec .stage');
    const s = zoom === 'fit' ? Math.min(1, (stage.clientWidth - 24) / 1600) : 1;
    document.querySelectorAll('.stage-inner').forEach(inner => {
      inner.firstElementChild.style.transform = `scale(${s})`;
      inner.style.width = 1600 * s + 'px'; inner.style.height = 900 * s + 'px';
    });
  }
  document.querySelectorAll('#zoom button').forEach(b => b.addEventListener('click', () => {
    zoom = b.dataset.z; document.querySelectorAll('#zoom button').forEach(x => x.setAttribute('aria-pressed', x === b)); applyZoom();
  }));
  window.addEventListener('resize', applyZoom); applyZoom();

  /* ---------------- Tabs ---------------- */
  document.querySelectorAll('.tab-tabs button').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('.tab-tabs button').forEach(x => x.setAttribute('aria-selected', x === b));
    document.querySelectorAll('.tab-root > section').forEach(s => s.hidden = s.id !== b.dataset.tab);
    $('#sizebarWrap').hidden = b.dataset.tab === 'defs';
    applyZoom();
  }));
  document.querySelectorAll('[data-goto]').forEach(b => b.addEventListener('click', () => document.querySelector(`.tab-tabs [data-tab="${b.dataset.goto}"]`).click()));
  window.ONBD_UI = { tileHtml, ST, ST_LONG, PH, ADOPTED };
  /* PEX header on the Executive View opens the PEX Overview sheet, like a Tableau navigation action */
  document.querySelectorAll('.kgrp .c-head').forEach(h => { if (h.textContent.trim().startsWith('PEX')) { h.style.cursor = 'pointer'; h.title = 'Open PEX Overview'; h.querySelector('small').textContent += '  |  open detail >'; h.addEventListener('click', () => document.querySelector('.tab-tabs [data-tab="pex"]').click()); } });

  /* ---------------- Definitions tab ---------------- */
  const sw = k => `<span class="sw" style="background:${ST[k].color}"></span>${ST[k].label}`;
  const tag = (cls, txt) => `<span class="t-ph ${cls}" style="float:none;margin:0">${txt}</span>`;
  const dim = s => `<span class="pill">${esc(s)}</span>`, mea = s => `<span class="pill m">${esc(s)}</span>`;
  const qs = s => `<br><span style="color:#898989">${esc(s)}</span>`;
  const table = (cols, rows, widths) => `<table class="tab-xtab"><thead><tr>${cols.map((c, i) => `<th${widths && widths[i] ? ` style="width:${widths[i]}"` : ''}>${c}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  const sheet = (title, body) => `<div class="sheet"><div class="tab-sheet-title">${title}</div>${body}</div>`;

  const measures = [];
  D.sections.forEach(c => c.tiles.forEach(t => measures.push([esc(c.label), esc(t.name) + (t.phase ? ' (' + PH[t.phase] + ')' : '') + (t.adopted ? ', Adopted' : ''), sw(t.status), KIND[t.kind], esc(t.src) + (t.q ? qs(t.q) : ''), esc(t.note)])));
  measures.push(['Trend', 'First 90 Days: survey buckets', sw('a'), KIND.sample, 'Glint via Helix', '% favorable per bucket at Week 1, Day 30 and Day 90. Each wave asks its own questions.']);
  measures.push(['Trend', 'Productivity, Week 1 to Day 90', sw('a'), KIND.sample, 'Glint via Helix' + qs('NHW1_03, NH30_05, NH90_06, HM90_03'), 'A different question at each wave. Only Day 90 asks about productivity directly. Target 80 (example).']);
  measures.push(['Volume', 'New Hires by Region and Month', sw('g'), KIND.sample, 'Workday via Helix', 'Region, country and work location are PRD filters.']);
  measures.push(['Volume', 'Work Arrangement Mix', sw('g'), KIND.sample, 'Workday via Helix', 'Share of new hires on-site, hybrid and remote.']);
  measures.push(['Volume', 'NHO Attendance (future)', sw('r'), KIND.none, 'TBD', 'No way to record attendance yet.']);

  $('#defsBody').innerHTML = `
<div class="hdr"><div><h1>Definitions</h1><div class="sub">Onboarding Dashboard | v0.8, after the Dec 10 review</div></div></div>
${sheet('Status Key', table(['Mark', 'Meaning'], [
  [sw('g'), 'In Helix today. Ready to build.'],
  [sw('a'), 'The data exists, but needs blending (two or three measures combined) or a path into Helix.'],
  [sw('r'), 'A piece of it isn\'t captured yet.'],
  [tag('p1', 'Phase 1'), 'Possible by March.'],
  [tag('tbc', 'TBC'), 'The data exists; the path into Helix is unclear.'],
  [tag('ns', 'Later'), 'Needs data that isn\'t captured yet.'],
  [tag('sug', 'Adopted'), 'Recommended by PEX workforce insights. Adopted Dec 10 and can be removed later. Sign-off to confirm (Janine, likely Pete).'],
], ['16%', '']))}
${sheet('Measures', table(['Group', 'Measure', 'Data Status', 'Value Shown', 'Source and Questions', 'Notes'], measures, ['12%', '18%', '9%', '8%', '20%', '']))}
${sheet('Decisions from the Dec 10 Review', table(['Decision', 'Detail'], [
  ['Executive View is the MVP', 'Align Martina on it first. PEX Overview goes forward too, as the second priority.'],
  ['PEX Operations moves to ServiceNow', 'Day-to-day PEX work belongs in a ServiceNow report beside the PEX portal. The sheet stays here as requirements for that build.'],
  ['No hiring manager page', 'Hiring managers won\'t use the dashboard. They get what they need through Sidekick. Their survey results stay on the Executive View.'],
  ['PEX recommendations adopted', 'TET, on time by step, and AI deflection are in. They can be removed later.'],
  ['Filters', 'Start Cohort is gone. Period becomes Timeline (month, quarter or year to date). Remote / On-Site stays, so results can be compared, and a work arrangement mix is added.'],
  ['Trends on the outcomes', 'Overall Score, Productivity, Quality of Hire and 1st-Year Attrition each show whether they are improving.'],
  ['Productivity over 90 days', 'Show growth from Week 1 to Day 90, aiming for about 80 by Day 90.'],
  ['Where Delays Happen', 'Split into real process steps, starting from the data that exists today, with a background check drill-down.'],
  ['Workday and ServiceNow', 'Tasks with personal data stay in Workday for good; ServiceNow is the front door, with deep links (live now). If PEX work moves into ServiceNow, its SLA data moves too, so each data point gets checked then.'],
], ['24%', '']))}
${sheet('Open Questions', table(['Item', 'Owner', 'Detail'], [
  ['Overall Score and bucket definitions', 'Martina, with Janine', 'Which questions feed each, and how they are weighted. Proposed questions are on the Measures sheet.'],
  ['Productivity at Day 30', 'Kelly', 'The final survey asks about productivity only at Day 90 (NH90_06). Asking it at Day 30 too would show true growth.'],
  ['Background check design workshop', 'Janine', 'The future state gets its own workshop with the teams involved. The drill-down on PEX Overview stays greyed out until then. The HR Tech Ops weekly status is a manual Excel export, not in Helix.'],
  ['Sign-off for adopted PEX measures', 'Janine', 'Likely Pete.'],
  ['Who owns start dates', 'Kwabena', 'Probably not PEX. Likely Workday, so in Helix and joinable to the Employee 360 model.'],
  ['Right to work and payroll data', 'Kwabena', 'No source identified yet for the Day 3 and Day 5 checkpoints.'],
  ['Equipment data', 'Melat', 'Power BI source, update cadence, backup owner, and whether it can move into Helix. Also which denominator: 586 of 601 with a delivery date (97.5%) or 586 of 604 requests (97.0%).'],
  ['Quality of Hire', 'Martina', 'Confirm the existing Tableau measure is built on HM90_02.'],
  ['Region names', 'Martina', 'HAM uses NA, EU, AP, LATAM. PEX CSAT uses AMER, EMEA, APAC. Needs one hierarchy across sources.'],
  ['Targets', 'Janine', 'Set: Laptop by Day 1 (98%), PEX goals for TET (90%) and QA (98%). Examples so far: Productivity 80, Meeting Expectations 95% (process tree). Others open.'],
  ['AI deflection', 'Kwabena', 'How PEX will measure Sidekick deflection.'],
], ['22%', '13%', '']))}
${sheet('From the PEX Walkthrough (Nov 26)', table(['Item', 'Status', 'Detail'], [
  ['QA, cases per new hire, chat-to-case, CSAT, response rate', 'Confirmed', 'Already PEX metrics, in Helix.'],
  ['ServiceNow and Workday', 'Confirmed', 'Both already flow into Helix. ServiceNow holds cases and chats; Workday holds people data and dates.'],
  ['Start Date Held by region', 'Confirmed, if the data exists', 'Likely Workday. Joins to the Employee 360 model for region and other cuts. Owner still to confirm.'],
  ['TET (cases resolved within SLA)', 'Adopted Dec 10', 'A top PEX leadership metric. On the Executive View and PEX Overview.'],
  ['On time by step (Where Delays Happen)', 'Adopted Dec 10', 'Now built on the process tree\'s checkpoints, so it isn\'t limited to case data.'],
  ['Self-service = AI deflection (Sidekick)', 'Adopted Dec 10', 'PEX is still defining it.'],
], ['30%', '16%', '']))}
${sheet('Design Choices', table(['Choice', 'Why'], [
  ['Reads top-down: outcomes, new hire, then managers and PEX', 'The 35,000 ft view first, then detail.'],
  ['Equipment sits in New Hire Success', 'Getting a laptop on Day 1 is part of the new hire\'s experience.'],
  ['One Overall Onboarding Score', 'One headline number. Proposed: the anchor question asked the same way at Day 30 and Day 90, so it trends cleanly.'],
  ['PEX measures start at offer accepted', 'Earlier steps (job requisition, offer letter) are outside the program.'],
  ['PEX tiles match PEX leadership metrics', 'Volume, QA, CSAT and TET, so PEX and this dashboard agree.'],
  ['Data status shown as a colored bar', 'A bar plus a legend reads as data status, not performance.'],
  ['Tool-agnostic', 'Drawn in Tableau style, but the measures and layout work in Tableau, Looker or Power BI.'],
], ['32%', '']))}
${sheet('Build Notes', table(['Sheet', 'Build'], [
  ['KPI tiles', 'One Text sheet per tile in a horizontal container per group. Status bar: a narrow bar sheet colored by ' + dim('Data Status') + '.'],
  ['Outcome trends', 'A line sheet per tile with axes hidden: ' + dim('MONTH(Date)') + ' x the tile measure. Granularity follows the Timeline parameter. Productivity adds a reference line at the target.'],
  ['Map', 'Filled map: Detail ' + dim('Country') + ', Color ' + dim('Region') + '. Region labels from a second map layer (dual axis) at region centroids.'],
  ['New Hires by Month', 'Line: ' + dim('MONTH(Start Date)') + ' x ' + mea('CNTD(Hire ID)') + '.'],
  ['Work Arrangement', 'Bar: ' + dim('Remote Type') + ' x ' + mea('% of Total CNTD(Hire ID)') + '.'],
  ['First 90 Days', 'Line: Columns ' + dim('Survey Wave') + ', Rows ' + mea('% Favorable') + ', Color ' + dim('Bucket') + '.'],
  ['Productivity', 'Line: Columns ' + dim('Survey Wave') + ', Rows ' + mea('% Favorable') + ', for NHW1_03, NH30_05 and NH90_06, with HM90_03 as a second series. Reference line at 80.'],
  ['Filters', 'Region, country, function, work location, talent type (job level 2) and remote / on-site, plus a Timeline parameter (month, quarter, year to date). Apply to all sheets. Interns and apprentices are out of MVP.'],
], ['22%', '']))}
${sheet('Other Views', table(['View', 'Where', 'Audience', 'Status'], [
  ['PEX Overview', 'Tableau, this workbook', 'Onboarding leaders, PEX leads', 'Second priority, after the Executive View. Monthly.'],
  ['PEX Operations (Future State)', 'ServiceNow report (future state)', 'PEX coordinators', 'Requirements only. Fits the PEX coordinator portal\'s caseload and work queues.'],
  ['My New Hires', 'Removed', 'Hiring managers', 'Served through Sidekick instead.'],
], ['14%', '20%', '20%', '']))}
<div style="height:14px"></div>`;
})();
