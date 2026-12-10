/* Executive View data and field spec (v0.8, after the Dec 10 review).
   Sources: Onboarding Surveys Final Set (question IDs), the Onboarding Reimagined process tree
   (draft v0.9.4), the PEX walkthrough (Nov 26) and the HAM Pro Report (equipment actuals).
   PEX goals are PEX's own standard goals. Everything except the equipment figures is a sample.

   kind:    'real' = figure from a named report, 'sample' = placeholder, 'none' = no data source yet
   status:  data status, not performance. 'g' in Helix today, 'a' the data exists but needs blending
            or a path into Helix, 'r' a piece of it isn't captured yet
   q:       survey question IDs from the final question set
   adopted: recommended by PEX workforce insights, adopted Dec 10, sign-off to confirm */
window.ONBD = {
  months: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep'],

  /* Sections, top-down: the 35,000 ft view first, then the new hire, then the people around them. */
  sections: [
    { key: 'out', label: 'Program Outcomes', sub: 'Is onboarding working? Trend by month, 2026', cols: 4, tiles: [
      { id: 'overall', name: 'Overall Onboarding Score', phase: 'p1', value: '78%', target: 'Target TBC', delta: '▲ 4 pts since Jan', kind: 'sample', status: 'a',
        trend: [74, 74, 75, 76, 75, 77, 77, 78, 78], unit: '%',
        src: 'Glint via Helix', type: 'Measure %, KPI + trend', q: 'NH30_02, NH90_02',
        note: 'Proposed: % favorable on "Overall, I\'ve had a good onboarding experience", asked the same way at Day 30 and Day 90. Martina to confirm.' },
      { id: 'prod', name: 'Productivity at Day 90', phase: 'p1', value: '76%', target: 'Target 80%', delta: '4 pts below target', kind: 'sample', status: 'a',
        trend: [71, 72, 72, 73, 74, 74, 75, 76, 76], ref: 80, unit: '%',
        src: 'Glint via Helix', type: 'Measure %, KPI + trend', q: 'NH90_06',
        note: '"I feel productive and am contributing effectively in my role", % favorable at Day 90. Target 80 was Janine\'s example (Dec 10), to confirm. Growth from Week 1 is in the chart below.' },
      { id: 'qoh', name: 'Quality of Hire', phase: 'p1', value: '72', target: 'Index', delta: '▲ 3 since Jan', kind: 'sample', status: 'g',
        trend: [69, 69, 70, 70, 71, 71, 72, 72, 72], unit: '',
        src: 'Tableau (existing)', type: 'Measure, KPI + trend', q: 'HM90_02',
        note: 'Already in Tableau. HM90_02 ("satisfied with the quality of candidate hired") is kept word for word to protect its trend. Martina to confirm it is the same measure.' },
      { id: 'attr', name: '1st-Year Attrition', phase: 'p1', value: '11.0%', target: 'Lower is better', delta: '▼ 1.5 pts since Jan', kind: 'sample', status: 'g',
        trend: [12.5, 12.4, 12.1, 12.0, 11.8, 11.6, 11.4, 11.2, 11.0], unit: '%',
        src: 'Workday via Helix', type: 'Measure %, KPI + trend',
        note: 'New hires who leave within their first year, rolling 12 months.' },
    ] },
    { key: 'nh', label: 'New Hire Success', sub: 'Survey buckets from the final question set, and equipment', cols: 6, tiles: [
      { name: 'Early Readiness & Navigation', phase: 'p1', value: '78%', target: 'Target TBC', kind: 'sample', status: 'a',
        src: 'Glint via Helix', type: 'Survey bucket, % favorable', q: 'NHW1_02, NHW1_03, NHW1_06, NH30_07',
        note: 'Pre-Day 1 instructions, equipment and systems ready, knowing where to get help and find information.' },
      { name: 'Support & Connection', phase: 'p1', value: '81%', target: 'Target TBC', kind: 'sample', status: 'a',
        src: 'Glint via Helix', type: 'Survey bucket, % favorable', q: 'NHW1_01, NH30_03, NH30_06, NH90_03, NH90_07, NH90_08, NH90_BUDDY_HELP',
        note: 'Feeling welcomed, manager support, team and cross-team connections, buddy help.' },
      { name: 'Role Clarity & Ramp-Up', phase: 'p1', value: '73%', target: 'Target TBC', kind: 'sample', status: 'a',
        src: 'Glint via Helix', type: 'Survey bucket, % favorable', q: 'NHW1_05, NH30_04, NH30_05, NH30_08, NH30_09, NH90_04, NH90_05',
        note: '30 and 90-day plans, what success looks like, how the role fits, feedback and priorities.' },
      { name: 'Laptop Delivered by Day 1', phase: 'tbc', value: '97.5%', target: 'Target 98%', gap: '▼ 0.5 pts', kind: 'real', status: 'a',
        period: 'HAM Pro Report, Jan-May 2026', foot: 'May: 90.9% (NA, LATAM misses)',
        src: 'Power BI (HAM Pro Report), owner Melat; source and cadence to confirm', type: 'Measure %, KPI + status', note: '586 of 601 delivered on or before Day 1. Delivery SLA not yet signed off (PRD P-07).' },
      { name: 'Loaner Reliance Rate', phase: 'tbc', value: '23.8%', target: 'Target TBC', kind: 'real', status: 'a',
        period: 'HAM Pro Report, Jan-May 2026', foot: '144 of 604 started on a loaner',
        src: 'Power BI (HAM Pro Report), owner Melat; source and cadence to confirm', type: 'Measure %, KPI + trend', note: 'ROI proxy for temporary device cost. About half of NA starts each month.' },
      { name: 'Late-Notice Rate (<14 days)', phase: 'tbc', value: '41.9%', target: 'Target TBC', kind: 'real', status: 'a',
        period: 'HAM Pro Report, Jan-May 2026', foot: '253 of 604 requests',
        src: 'Power BI (HAM Pro Report), owner Melat; source and cadence to confirm', type: 'Measure %, KPI + trend', note: 'ROI proxy for process delay. Top reason for late laptops. The process tree orders laptops at least 14 days before start.' },
    ] },
    { key: 'hm', label: 'Hiring Managers', sub: 'Day 90 manager survey, plus the Day 1 meeting', cols: 3, tiles: [
      { name: 'Onboarding Made It Easy', phase: 'p1', value: '74%', target: 'Target TBC', kind: 'sample', status: 'a',
        src: 'Glint via Helix', type: 'Survey item, % favorable', q: 'HM90_01',
        note: '"Equinix\'s onboarding process made it easy for me to onboard my new hire." Anchor question.' },
      { name: 'New Hire Meeting Expectations', phase: 'p1', value: '79%', target: 'Target 95%', kind: 'sample', status: 'a',
        src: 'Glint via Helix', type: 'Survey item, % favorable', q: 'HM90_03',
        note: '"My new hire is meeting the performance expectations for their role at this stage." Anchor question. The process tree aims for 95% meeting first performance expectations.' },
      { name: 'Day 1 Manager Meeting', phase: 'p1', value: '88%', target: 'Target TBC', kind: 'sample', status: 'a',
        src: 'Glint via Helix', type: 'Survey item, % yes', q: 'NHW1_04',
        note: 'Asked of the new hire in Week 1: "My manager met with me on my first day." Yes or no.' },
    ] },
    { key: 'pex', label: 'PEX', sub: 'From offer accepted', cols: 3, tiles: [
      { name: 'Cases Resolved in SLA', phase: 'p1', value: '88%', target: 'Goal 90%', gap: 'TET', kind: 'sample', status: 'g', adopted: true,
        src: 'ServiceNow via Helix', type: 'Measure %, KPI vs goal', note: 'Total elapsed time (TET): share of onboarding cases resolved within the time PEX promises. A top metric for PEX leadership.' },
      { name: 'Onboarding QA', phase: 'p1', value: '94%', target: 'Goal 98%', kind: 'sample', status: 'g',
        src: 'PEX QA via Helix', type: 'Measure %, KPI vs goal', note: 'Audited onboarding transactions with no critical error. Already a PEX metric (critical and overall).' },
      { name: 'Onboarding Cases per New Hire', phase: 'p1', value: '1.3', target: 'Lower is better', kind: 'sample', status: 'g',
        src: 'ServiceNow + Workday via Helix', type: 'Ratio, KPI + trend', note: 'Onboarding cases from new hires and their managers, divided by new hires that month. Fewer cases means the portal is answering more questions.' },
    ] },
  ],

  /* First 90 Days: % favorable per bucket at each survey wave (sample). */
  waves: ['Week 1', 'Day 30', 'Day 90'],
  first90: [
    { name: 'Early Readiness & Navigation', values: [76, 79, 80], color: '#4E79A7' },
    { name: 'Support & Connection', values: [83, 81, 79], color: '#59A14F' },
    { name: 'Role Clarity & Ramp-Up', values: [69, 73, 77], color: '#F28E2B' },
  ],

  /* Productivity, Week 1 to Day 90 (sample). The final set asks about productivity only at Day 90,
     so the thread uses the closest question at each earlier wave. */
  productivity: {
    x: ['Week 1', 'Day 30', 'Day 90'],
    labels: ['Set up to work', 'Knows what success looks like', 'Feels productive'],
    qs: ['NHW1_03', 'NH30_05', 'NH90_06'],
    newHire: [70, 73, 76],
    manager: [null, null, 79],
    target: 80,
  },

  /* New hires per month: sample data. */
  hiresByMonth: [150, 140, 170, 190, 210, 240, 200, 180, 205],

  /* Work arrangement mix (sample). Remote / On-Site also stays as a filter. */
  arrangement: [
    { label: 'On-site', value: .58, color: '#4E79A7' },
    { label: 'Hybrid', value: .29, color: '#A0CBE8' },
    { label: 'Remote', value: .13, color: '#F28E2B' },
  ],

  /* Regional split: sample data, adds up to the sample monthly total (1,685). */
  regions: [
    { key: 'NA', label: 'North America', hires: 620, color: '#4E79A7', lon: -100, lat: 46 },
    { key: 'LATAM', label: 'Latin America', hires: 115, color: '#F28E2B', lon: -58, lat: -14 },
    { key: 'EMEA', label: 'EMEA', hires: 550, color: '#76B7B2', lon: 14, lat: 51 },
    { key: 'APAC', label: 'Asia Pacific', hires: 400, color: '#B07AA1', lon: 120, lat: 4 },
  ],
  /* ISO 3166 numeric -> [region, weight]. Sample: countries with hires only. */
  countries: {
    '840': ['NA', 88], '124': ['NA', 12],
    '484': ['LATAM', 25], '076': ['LATAM', 45], '170': ['LATAM', 10], '152': ['LATAM', 10], '604': ['LATAM', 5], '032': ['LATAM', 5],
    '826': ['EMEA', 24], '372': ['EMEA', 8], '276': ['EMEA', 16], '250': ['EMEA', 10], '528': ['EMEA', 12], '724': ['EMEA', 5], '380': ['EMEA', 4],
    '616': ['EMEA', 6], '752': ['EMEA', 3], '246': ['EMEA', 2], '756': ['EMEA', 3], '620': ['EMEA', 4], '100': ['EMEA', 6], '792': ['EMEA', 2],
    '784': ['EMEA', 3], '566': ['EMEA', 1], '710': ['EMEA', 1],
    '392': ['APAC', 22], '036': ['APAC', 18], '356': ['APAC', 20], '410': ['APAC', 7], '360': ['APAC', 7], '458': ['APAC', 8], '608': ['APAC', 6], '554': ['APAC', 2],
  },
  /* Too small for the 110m map, so drawn as points (a dual-axis layer in Tableau). */
  points: [
    { name: 'Singapore', region: 'APAC', lon: 103.8, lat: 1.35, w: 18 },
    { name: 'Hong Kong', region: 'APAC', lon: 114.2, lat: 22.3, w: 10 },
  ],

  /* PEX Overview, Where Delays Happen: checkpoints from the onboarding process tree, offer accepted
     to Day 30, in time order. on = % on time (sample, except the laptop actual). st = data status today. */
  steps: [
    { step: 'Employee profile created in Workday', owner: 'PEX', when: 'Within SLA, after offer', on: .95, st: 'a', src: 'Workday', note: 'Workday has the dates. Path into Helix to confirm.' },
    { step: 'Background check Part 1 clear', owner: 'PEX + First Advantage', when: 'Wednesday before start', on: .91, st: 'a', src: 'Workday background check integration', note: 'Criminal and ID checks. If not clear, the start date moves.' },
    { step: 'Preboarding tasks done', owner: 'New hire', when: '3 days before start', on: .84, st: 'a', src: 'Workday tasks', note: 'Profile, right to work section 1, tax and banking, photo.' },
    { step: 'Laptop working on Day 1', owner: 'IT', when: 'Day 1', on: .975, st: 'a', kind: 'real', src: 'HAM Pro Report (Power BI), owner Melat', note: 'Actual, Jan-May 2026. Target 98%.' },
    { step: 'Started on the confirmed date', owner: 'TBC', when: 'Day 1', on: .86, st: 'a', src: 'Workday (owner TBC)', note: 'Same measure as Start Date Held.' },
    { step: 'Right to work verified', owner: 'PEX', when: 'By Day 3', on: .90, st: 'r', src: 'Not identified yet', note: 'I-9 section 2 in the US. Source to confirm with Kwabena.' },
    { step: 'Payroll-ready', owner: 'PEX', when: 'By Day 5', on: .92, st: 'r', src: 'Not identified yet', note: 'Source to confirm with Kwabena.' },
    { step: 'Background check Part 2 clear', owner: 'PEX + First Advantage', when: 'By Day 30', on: .88, st: 'a', src: 'Workday background check integration', note: 'Education and employment checks.' },
  ],

  /* Background check drill-down: stages from the process tree. Pending Janine's reports. */
  bgcStages: [
    { label: 'Invite to submitted', value: 2.5, note: 'Invite goes out at verbal offer, from Workday to First Advantage. Candidate fills in the form.' },
    { label: 'Submitted to Part 1 clear', value: 6.0, note: 'Criminal and national ID checks. Needed by the Wednesday before start.' },
    { label: 'Part 1 to Part 2 clear', value: 15.0, note: 'Education and employment checks. Due by Day 30.' },
  ],
};
