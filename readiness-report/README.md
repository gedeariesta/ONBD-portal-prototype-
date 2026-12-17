# Onboarding readiness tracker (mockup)

A future-state mockup of one readiness report for PEX and recruiters. For every hire it shows three things: cleared to start, ready for Day 1, and on track after Day 1. It also shows what each hire is waiting on, who owns the next step, and any open exceptions.

The real build would be a Power BI report, fed by Workday, ServiceNow and First Advantage (through Workday), with Power Automate for the exceptions.

- Scope: general hires only. The executive, NTC and internal tabs come later.
- All names, IDs and dates are made up.

## Files

| File | What it is |
|---|---|
| `dist/onboarding-readiness-tracker-v0.1.xlsx` | The workbook, laid out for Power BI. Start with the Read me tab. |
| `dist/onboarding-readiness-tracker-v0.1.html` | A clickable preview of the same report. One file, works offline. |
| `readiness_data.py` | Items, rules, column notes, questions and the made-up hires. |
| `build.py` | Writes both files from `readiness_data.py`. |
| `src/report.html` | The page template for the preview. |

The workbook formulas are live. Change a Progress value on the Items tab, or a Proposed Hire Date on the Tracker tab, and the Readiness and Candidate tabs update.

## Rebuild

Needs Python 3 with openpyxl.

```
python3 build.py
```

Then open the workbook in Excel and save it once, so every formula has a saved value. Power BI reads the saved values.
