/* Extra sheets: PEX Overview (Tableau, second priority) and PEX Operations (future ServiceNow report).
   All values are samples except the laptop actual. PEX Overview measures mostly exist in Helix (Phase 1).
   Where Delays Happen follows the onboarding process tree's checkpoints. Kit: ../design-package. */
(function () {
  'use strict';
  const D = window.ONBD, V = window.TabViz, UI = window.ONBD_UI;
  const $ = s => document.querySelector(s);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const tip = rows => `data-tip="${esc(JSON.stringify(rows))}"`;
  const T = (name, value, target, status, note, extra = {}) => Object.assign({ name, value, target, status, note, kind: 'sample', phase: 'ns', src: extra.src || 'ServiceNow / Workday', type: extra.type || 'Measure' }, extra);
  const tiles = (sel, list) => { $(sel).innerHTML = list.map(UI.tileHtml).join(''); };
  const pct = v => (v * 100).toFixed(v * 100 % 1 ? 1 : 0) + '%';

  /* ======================= PEX Overview ======================= */
  tiles('#pexTiles', [
    T('Cases in SLA (TET)', '88%', 'Goal 90%', 'g', 'Onboarding cases resolved within the total elapsed time PEX promises.', { phase: 'p1', src: 'ServiceNow via Helix', type: 'Measure %, KPI vs goal', adopted: true }),
    T('Onboarding QA (Critical)', '94%', 'Goal 98%', 'g', 'Audited onboarding transactions with no critical error. Already a PEX metric.', { phase: 'p1', src: 'PEX QA via Helix', type: 'Measure %, KPI vs goal' }),
    T('Onboarding QA (Overall)', '89%', 'Goal 98%', 'g', 'Covers the rest of the QA form. Stricter than critical.', { phase: 'p1', src: 'PEX QA via Helix', type: 'Measure %, KPI vs goal' }),
    T('Cases per New Hire', '1.3', 'Lower is better', 'g', 'Onboarding cases from new hires and their managers, divided by new hires that month.', { phase: 'p1', src: 'ServiceNow + Workday via Helix', type: 'Ratio, KPI + trend' }),
    T('Start Date Held', '86%', 'Goal 90%', 'a', 'Started on the confirmed date. Probably not owned by PEX; owner to confirm. Likely Workday, so in Helix.', { phase: 'tbc', src: 'Workday via Helix (owner TBC)', type: 'Measure %, KPI vs goal' }),
    T('Days Shifted', '4.2', 'avg days, when changed', 'a', 'Average days a start date moved, for hires whose date changed. Same owner question as Start Date Held.', { phase: 'tbc', src: 'Workday via Helix (owner TBC)', type: 'Measure, days' }),
  ]);

  /* Where Delays Happen: a text table with a bar in each row (Tableau "bar in a table"), colored left bar = data status */
  $('#pexSteps').innerHTML = `<table class="steps-t"><thead><tr><th></th><th class="l">Step</th><th class="l">Owner</th><th class="l">Due</th><th class="l">% On Time</th></tr></thead><tbody>` +
    D.steps.map(s => `<tr class="mark" ${tip([['Step', s.step], ['Owner', s.owner], ['Due', s.when], ['On time', pct(s.on) + (s.kind === 'real' ? ' (actual)' : ' (sample)')], ['Data Status', UI.ST_LONG[s.st]], ['Source', s.src], ['Note', s.note]])}>` +
      `<td class="sb" style="background:${UI.ST[s.st].color}"></td><td class="l">${esc(s.step)}</td><td class="l o">${esc(s.owner)}</td><td class="l o">${esc(s.when)}</td>` +
      `<td class="bc"><div class="bt"><i style="width:${s.on * 100}%;${s.kind === 'real' ? 'background:#4E79A7' : ''}"></i><b></b></div><span${s.kind === 'real' ? ' class="act"' : ''}>${pct(s.on)}</span></td></tr>`).join('') +
    `</tbody></table>`;
  $('#pexStepsLegend').innerHTML = V.legend({ title: 'Data Status', items: ['g', 'a', 'r'].map(k => UI.ST[k].label), colors: ['g', 'a', 'r'].map(k => UI.ST[k].color), inline: true });

  /* Background check drill-down: stages from the process tree, pending Janine's reports */
  const oRow = (st, name, val, rows) => `<div class="o-row" style="--st:${UI.ST[st].color}" ${tip(rows)}><span class="o-name">${name}</span><span class="o-val">${val}</span></div>`;
  $('#bgcHead').innerHTML = oRow('g', 'Background check cases closed in SLA (TET)', '<b>93%</b> goal 90%', [['Measure', 'Background check cases closed in SLA'], ['Value', '93% (sample)'], ['Data Status', UI.ST_LONG.g], ['Source', 'ServiceNow via Helix'], ['Note', 'PEX\'s part of the background check. The drill-down shows where the rest wait.']]);
  V.hbar('#bgcStages', { dim: 'Stage', measure: 'Median days (sample)', format: 'days', rowHeight: 32, max: 18, sort: false, color: '#A0CBE8',
    data: D.bgcStages.map(s => ({ label: s.label, value: s.value, extra: [['Note', s.note]] })) });
  $('#bgcFlags').innerHTML =
    oRow('a', 'Part 1 not clear by the Wednesday before start, so the start date moved', '<b>5%</b> of starts', [['Measure', 'Starts moved for a late background check'], ['Value', '5% (sample)'], ['Data Status', UI.ST_LONG.a], ['Source', 'Workday background check integration + start date change'], ['Note', 'From the process tree: not clear by Wednesday means the target date moves.']]) +
    oRow('a', 'Part 2 still open at Day 30', '<b>4%</b> of new hires', [['Measure', 'Part 2 open at Day 30'], ['Value', '4% (sample)'], ['Data Status', UI.ST_LONG.a], ['Source', 'Workday background check integration'], ['Note', 'Education and employment checks are due by Day 30.']]);

  tiles('#pexSelf', [
    T('HR-Raised %', '1.4%', 'Goal 2% or less', 'a', 'Onboarding cases HR opened on someone\'s behalf. High means people aren\'t self-serving.', { type: 'Measure %' }),
    T('Chat-to-Case Conversion', '24%', 'Lower is better', 'a', 'Onboarding chats that had to become a case.', { phase: 'p1', type: 'Measure %' }),
  ]);
  tiles('#pexSat', [
    T('Onboarding Case CSAT', '93%', 'Goal 85%', 'a', 'Share of responses rated satisfied or very satisfied.', { phase: 'p1', type: 'Measure %' }),
    T('Survey Response Rate', '7%', 'Goal 5%', 'a', 'Few people answer case surveys, so new-hire sentiment comes from Glint on the Executive View.', { phase: 'p1', type: 'Measure %' }),
  ]);
  $('#pexLoadLegend').innerHTML = V.legend({ title: 'Cases', items: ['Received', 'Closed'], colors: ['#4E79A7', '#BAB0AC'], inline: true });
  V.line('#pexLoad', { x: D.months, xField: 'Month', dim: 'Cases', measure: 'Onboarding cases (sample)', format: 'int', height: 168, markers: true, zero: false,
    series: [{ name: 'Received', values: [210, 190, 240, 255, 280, 310, 260, 235, 270], color: '#4E79A7' }, { name: 'Closed', values: [195, 200, 225, 250, 265, 300, 270, 230, 255], color: '#BAB0AC', dashed: true }] });
  $('#pexFuture').innerHTML = [
    ['Tier 0: AI Deflection <span class="t-ph sug" style="float:none;margin-left:4px">Adopted</span>', 'Questions Sidekick or myHR answers so no case is opened. PEX is still defining this'],
    ['Tier 1: Resolved by PEX', 'Cases the PEX team resolves in the system, and how fast'],
    ['Escalated to Tier 2', 'Share of cases that need the next level of support'],
    ['Clean Start Rate', 'Started on the confirmed date, no critical QA error and laptop by Day 1, all for the same new hire'],
    ['Pre-Day 1 Tasks On Time', 'Portal tasks done by their due date, for new hires, managers and PEX'],
  ].map(([t, d]) => `<div class="fut"><b>${t}</b>${d}</div>`).join('');

  /* ======================= PEX Operations (future ServiceNow report) ======================= */
  const OPS = 'ServiceNow PEX portal (future)';
  tiles('#opsTiles', [
    T('Starting in Next 14 Days', '46', 'new hires', 'a', 'New hires with a start date in the next 14 days.', { src: OPS }),
    T('On Track', '34', '74%', 'a', 'All tasks due so far are done.', { src: OPS }),
    T('At Risk', '8', 'need action', 'a', 'Starting within a week with a high-severity item open (the PEX portal\'s definition).', { src: OPS }),
    T('Stuck Items', '5', 'no progress 3+ days', 'a', 'Items that haven\'t moved for 3 or more days.', { src: OPS }),
    T('Open Escalations', '3', 'Day 1 to 90', 'a', 'New joiners flagged for follow-up in their first 90 days.', { src: OPS }),
  ]);
  const hires = [
    ['NH-10482', 'Nov 10', 5, 'AMER', 'Professional', '11 / 12', 'ok', 'Sent', ''],
    ['NH-10477', 'Nov 10', 5, 'EMEA', 'Emerging talent', '9 / 12', 'risk', 'Day -3', 'No Day 1 host'],
    ['NH-10491', 'Nov 12', 7, 'APAC', 'Professional', '7 / 12', 'stuck', 'Day -3', 'Right to work pending'],
    ['NH-10503', 'Nov 13', 8, 'AMER', 'Executive', '10 / 12', 'ok', 'Sent', 'Start date moved (+7 days)'],
    ['NH-10488', 'Nov 14', 9, 'EMEA', 'Professional', '8 / 12', 'risk', 'Day -7', 'No buddy named'],
    ['NH-10512', 'Nov 17', 12, 'AMER', 'Professional', '6 / 12', 'ok', 'Day -7', ''],
    ['NH-10509', 'Nov 17', 12, 'APAC', 'Emerging talent', '5 / 12', 'ok', 'Day -7', ''],
    ['NH-10515', 'Nov 17', 12, 'EMEA', 'Professional', '3 / 12', 'stuck', 'Day -7', 'Laptop not ordered'],
    ['NH-10521', 'Nov 18', 13, 'AMER', 'Professional', '5 / 12', 'ok', 'Day -7', 'Blocked on another team'],
    ['NH-10524', 'Nov 19', 14, 'APAC', 'Professional', '4 / 12', 'ok', 'Day -7', ''],
    ['NH-10527', 'Nov 19', 14, 'EMEA', 'Executive', '6 / 12', 'ok', 'Day -7', ''],
    ['NH-10530', 'Nov 19', 14, 'AMER', 'Professional', '2 / 12', 'risk', 'Day -7', 'Start date moved (+14 days)'],
  ];
  const stLabel = { ok: 'On track', risk: 'At risk', stuck: 'Stuck' };
  $('#opsList').innerHTML = `<table class="tab-xtab ops-t"><thead><tr><th class="l">New Hire</th><th class="l">Start</th><th>Days to Start</th><th class="l">Region</th><th class="l">Talent Type</th><th>Tasks Done</th><th class="l">Status</th><th class="l">Next Nudge</th><th class="l">Flags</th></tr></thead><tbody>` +
    hires.map(h => `<tr class="mark" ${tip([['New Hire', h[0]], ['Start', h[1]], ['Status', stLabel[h[6]]], ['Tasks done', h[5]], ['Flags', h[8] || 'None']])}><td class="l">${h[0]}</td><td class="l">${h[1]}</td><td>${h[2]}</td><td class="l">${h[3]}</td><td class="l">${h[4]}</td><td>${h[5]}</td><td class="l"><span class="st ${h[6]}">${stLabel[h[6]]}</span></td><td class="l">${h[7]}</td><td class="l" style="color:#9B2C2C">${esc(h[8])}</td></tr>`).join('') +
    `</tbody></table>`;
  const fSeries = ['Complete', 'In progress', 'Not started', 'Overdue'], fColors = ['#59A14F', '#A0CBE8', '#D4D4D4', '#E15759'];
  V.palettes.categorical._ops = fColors.concat(V.palettes.categorical['Tableau 10'].slice(4));
  $('#opsFunnelLegend').innerHTML = V.legend({ title: 'Status', items: fSeries, colors: fColors, inline: true });
  V.stackedBar('#opsFunnel', { percent: true, labels: true, palette: '_ops', series: fSeries, dimA: 'Task', dimB: 'Status', measure: 'New hires', format: 'int', rowHeight: 34,
    rows: [
      { label: 'Personal details', values: [40, 3, 2, 1] }, { label: 'Right to work', values: [31, 8, 4, 3] }, { label: 'Bank details', values: [35, 5, 5, 1] },
      { label: 'Background check', values: [33, 10, 2, 1] }, { label: 'Equipment confirmed', values: [36, 4, 4, 2] }, { label: 'Policy acknowledgements', values: [28, 6, 11, 1] },
    ] });
  V.heatmap('#opsStuck', { ramp: 'Red', labels: true, format: 'int', rowField: 'Owner', colField: 'Days without progress', measure: 'Open items', cellHeight: 26,
    cols: ['3-5', '6-10', '10+'], rows: [{ label: 'New hire', values: [3, 1, 0] }, { label: 'Hiring manager', values: [2, 2, 1] }, { label: 'IT / equipment', values: [1, 1, 0] }, { label: 'PEX', values: [1, 0, 0] }, { label: 'Security / badge', values: [0, 1, 1] }] });
  const nSeries = ['Acted on', 'Opened, no action', 'Not opened'], nColors = ['#4E79A7', '#A0CBE8', '#D4D4D4'];
  V.palettes.categorical._nudge = nColors.concat(V.palettes.categorical['Tableau 10'].slice(3));
  $('#opsNudgeLegend').innerHTML = V.legend({ title: '', items: nSeries, colors: nColors, inline: true });
  V.stackedBar('#opsNudges', { percent: true, labels: true, palette: '_nudge', series: nSeries, dimA: 'Nudge', dimB: 'Result', measure: 'Nudges', format: 'int', rowHeight: 34,
    rows: [{ label: 'Day -7', values: [52, 18, 10] }, { label: 'Day -3 (72 hr)', values: [31, 9, 6] }] });
  $('#opsEsc').innerHTML = `<table class="tab-xtab ops-t"><thead><tr><th class="l">New Hire</th><th class="l">Day</th><th class="l">Reason</th><th class="l">Owner</th></tr></thead><tbody>` +
    [['NH-10233', 'Day 12', 'No system access yet', 'IT'], ['NH-10198', 'Day 31', 'No manager 1:1 yet', 'Hiring manager'], ['NH-10251', 'Day 6', 'Payroll setup missing', 'PEX']]
      .map(r => `<tr class="mark" ${tip([['New Hire', r[0]], ['Day', r[1]], ['Reason', r[2]], ['Owner', r[3]]])}><td class="l">${r[0]}</td><td class="l">${r[1]}</td><td class="l">${r[2]}</td><td class="l">${r[3]}</td></tr>`).join('') + `</tbody></table>`;
})();
