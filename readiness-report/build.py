#!/usr/bin/env python3
"""Build the Onboarding Readiness Tracker mockup.

    python3 build.py

Reads readiness_data.py and writes:
  dist/onboarding-readiness-tracker-<version>.xlsx  Power BI-ready tables with live formulas
  dist/onboarding-readiness-tracker-<version>.html  one-file clickable preview

openpyxl saves formulas without their results. Open the workbook in Excel
once and save it (or recalculate it with LibreOffice) so tools that read
stored values, such as Power BI, see the results.
"""
import json
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.worksheet.table import Table, TableStyleInfo

import readiness_data as R

HERE = Path(__file__).resolve().parent
NAME = f"onboarding-readiness-tracker-{R.VERSION}"
AS_OF = R.AS_OF


# ================================================================== model
def fmt_day(d):
    return f"{d:%a} {d.day} {d:%b}"


def first(name):
    return name.split()[0]


def join_and(parts):
    parts = list(parts)
    if len(parts) < 2:
        return "".join(parts)
    return ", ".join(parts[:-1]) + " and " + parts[-1]


TASK_WORDS = {"Buddy": "buddy", "Day 1 host": "Day 1 host", "Welcome note": "welcome note"}


def sentence(text):
    return text[:1].upper() + text[1:]


def offer_date(n, start):
    d = start - timedelta(days=35 + (n * 7) % 15)
    while not R.is_workday(d):
        d -= timedelta(days=1)
    return d


def applies(h, it):
    if it["code"] == "IMM":
        return bool(h["imm"])
    if it["code"] == "MED":
        return h["country"] in R.MEDICAL_COUNTRIES
    return True


def offset(h, it):
    if it["code"] == "IMM" and h["imm"] == "Moving countries":
        return -10
    if it["code"] == "HMT":
        for task, off in R.MANAGER_TASKS:
            if task in h["hm_open"]:
                return off
        return R.MANAGER_TASKS[-1][1]
    return it["offset"]


def due_date(start, off, counting):
    if counting == "Calendar days":
        return start + timedelta(days=off)
    return R.workday(start, off)


def default_progress(h, code, due):
    if due <= AS_OF:
        return "Done"
    gap = R.networkdays(AS_OF, due) - 1
    started = h["started"]
    return {
        "BGC1": "Done" if gap <= 8 else "In progress",
        "RTW1": "Done" if gap <= 6 else "Not started",
        "IMM": "In progress",
        "MED": "In progress" if gap <= 10 else "Not started",
        "CONF": "Not started",
        "LAPO": "Done" if gap <= 3 else "Not started",
        "LAPD": "In progress" if h["items"].get("LAPO", {}).get("p") == "Done" else "Not started",
        "NHT": "Done" if gap <= 2 else "In progress",
        "HMT": "In progress",
        "HIRED": "Not started",
        "RTW2": "Done" if started else "Not started",
        "PAY": "Done" if started and R.networkdays(h["start"], AS_OF) >= 3 else "Not started",
        "BGC2": "In progress",
    }[code]


def default_done(h, it, due):
    code, n = it["code"], h["n"]
    if code == "HIRED":
        return h["start"]
    if code == "RTW2":
        return h["start"] if n % 2 else R.workday(h["start"], 1)
    if code == "PAY":
        return R.workday(h["start"], 2)
    d = R.workday(due, -((n + it["order"]) % 3))
    if d > AS_OF:
        d = R.workday(AS_OF, -((n + it["order"]) % 4))
    return max(d, R.workday(h["offer"], 2))


def default_detail(h, code, p, due, done):
    us = h["cc"] == "US"
    if p == "Not needed":
        return ""
    if code == "LAPD" and p == "In progress":
        if R.networkdays(AS_OF, due) - 1 <= 6:
            return f"Shipped. Arrives {fmt_day(R.workday(due, -1))}."
        return "Ordered. Not shipped yet."
    texts = {
        "BGC1": {"Done": "Clear.", "In progress": "With First Advantage."},
        "RTW1": {"Done": "I-9 Section 1 done." if us else "Documents uploaded.",
                 "Not started": "Task opens in Workday."},
        "IMM": {"Done": "Ready.", "In progress": "In progress."},
        "MED": {"Done": "Result received.", "In progress": "Appointment booked.",
                "Not started": "Referral to send."},
        "CONF": {"Done": f"Confirmed by {first(h['pex'])}.", "Not started": "After the checks are clear."},
        "LAPO": {"Done": f"Ordered. RITM99{h['n']:05d}.", "Not started": "Not ordered yet."},
        "LAPD": {"Done": "Delivered.",
                 "Not started": "Waiting on the order."},
        "NHT": {"Done": "All 3 done.", "In progress": "1 of 3 done."},
        "HMT": {"Done": "All 3 done.",
                "In progress": sentence(f"{join_and(TASK_WORDS[t] for t in h['hm_open'])} to do.")},
        "HIRED": {"Done": "Confirmed by the manager.", "Not started": "On Day 1."},
        "RTW2": {"Done": "I-9 Section 2 done." if us else "Verified.", "Not started": "By Day 3."},
        "PAY": {"Done": "Ready.", "Not started": "By Day 5."},
        "BGC2": {"Done": "Clear.", "In progress": "Checking education and past employers."},
    }
    return texts[code].get(p, "")


def item_status(app, p, due):
    """Same logic as the Status formula in the Items sheet."""
    if not app or p == "Not needed":
        return "Not needed"
    if p == "Done":
        return "Done"
    if p == "Issue":
        return "Issue"
    if due < AS_OF:
        return "Overdue"
    if p == "Needs info" or R.networkdays(AS_OF, due) - 1 <= 2:
        return "Needs action"
    return "Open"


RANK = {"Issue": 1, "Overdue": 2, "Needs action": 3, "Open": 4}


def tier_status(h, tier):
    """Same logic as the Cleared to start, Day 1 ready and After Day 1 formulas."""
    _, ok, bad = R.HIRE_STATUS[tier - 1]
    if tier == 3 and not h["started"]:
        return "Before start"
    sts = [h["items"][it["code"]]["s"] for it in R.ITEMS if it["tier"] == tier]
    if any(s in ("Overdue", "Issue") for s in sts):
        return bad
    if "Needs action" in sts:
        return "Action required"
    if "Open" in sts:
        return "On track"
    return ok


def owner_name(h, role):
    return {"New hire": h["name"], "Hiring manager": h["hm"], "PEX": h["pex"],
            "PEX owner": h["pex"]}.get(role, role)


def build_model():
    hires = []
    for n, (name, country, city, title, hm, start, x) in enumerate(R.HIRES, 1):
        region, cc = R.COUNTRY[country]
        h = dict(n=n, jr=f"JR-{99000 + n}", wid=str(9900100 + n), hrc=f"HRC99{n:05d}",
                 name=name, country=country, cc=cc, city=city, region=region, title=title,
                 emp=x.get("emp", "Regular"), hm=hm, recruiter=R.RECRUITER_FOR[country],
                 pex=R.PEX_FOR[country], start=start, started=start <= AS_OF, imm=x.get("imm"),
                 moved_from=x.get("moved_from"), reason=x.get("reason"), moved_on=x.get("moved_on"),
                 comment=x.get("comment"), items={})
        h["offer"] = offer_date(n, start)
        h["hm_open"] = x.get("hm_open",
                             [t for t, off in R.MANAGER_TASKS if R.workday(start, off) > AS_OF])
        ov = x.get("ov", {})
        for it in R.ITEMS:
            code, o = it["code"], ov.get(it["code"], {})
            app = applies(h, it)
            off = offset(h, it)
            due = due_date(start, off, it["counting"]) if app else None
            p = "Not needed" if not app else o.get("p") or default_progress(h, code, due)
            done = None
            if p == "Done":
                done = o.get("done") or default_done(h, it, due)
            role = o.get("owner", it["owner"])
            h["items"][code] = dict(
                code=code, app=app, off=off, due=due, p=p, done=done, owner=role,
                owner_name=owner_name(h, role),
                detail=o.get("d") or default_detail(h, code, p, due, done),
                s=item_status(app, p, due))
        h["t1"], h["t2"], h["t3"] = (tier_status(h, t) for t in (1, 2, 3))
        best = None
        for it in R.ITEMS:
            i = h["items"][it["code"]]
            if i["s"] in RANK:
                score = (RANK[i["s"]] * 10_000_000
                         + (i["due"] - date(2025, 1, 1)).days * 100 + it["order"])
                if best is None or score < best[0]:
                    best = (score, it["code"])
        h["next"] = best[1] if best else None
        h["next_score"] = best[0] if best else 0
        hires.append(h)

    by_name = {h["name"]: h for h in hires}
    exceptions = []
    for (eid, who, typ, code, opened, owner, nxt, decision, status, closed) in R.EXCEPTIONS:
        h = by_name[who]
        exceptions.append(dict(
            id=eid, jr=h["jr"], name=who, start=h["start"], type=typ, item=code,
            item_name=R.ITEM[code]["name"], opened=opened, owner=owner, owner_name=owner_name(h, owner),
            next=nxt, decision=decision, status=status, closed=closed,
            days=((AS_OF if status == "Open" else closed) - opened).days,
            when="Before start" if opened < h["start"] else "After start"))
    for h in hires:
        h["open_exc"] = sum(1 for e in exceptions if e["jr"] == h["jr"] and e["status"] == "Open")
        h["tracker"] = tracker_row(h)
    # Report order: upcoming by start date, then started, most recent first.
    upcoming = sorted([h for h in hires if not h["started"]], key=lambda h: (h["start"], h["n"]))
    started = sorted([h for h in hires if h["started"]], key=lambda h: (-h["start"].toordinal(), h["n"]))
    return upcoming + started, exceptions


def tracker_row(h):
    """Today's General OB columns, filled the way PEX fills them (made-up values)."""
    n, start, started, cc, it = h["n"], h["start"], h["started"], h["cc"], h["items"]
    others = [p for p in R.PEX_TEAM if p != h["pex"]]
    hire_check = R.workday(start, -3)
    hire_check = hire_check if hire_check <= AS_OF else None
    med = {"Done": "Received", "In progress": "Issued", "Needs info": "Pending", "Not started": "Prepared"}
    all_done = all(i["s"] in ("Done", "Not needed") for i in it.values())
    if started:
        induction = "Attended" if R.networkdays(start, AS_OF) > 5 else "Invited"
    else:
        induction = "Invited" if R.networkdays(AS_OF, start) <= 11 else None
    row = {
        "JR": h["jr"],
        "Type of employee": "General OB",
        "Primary Work Location": h["city"],
        "Country": h["country"],
        "Region": h["region"],
        "Employee Type": h["emp"],
        "Legal Entity": f"{cc} Entity 01",
        "Job Title": h["title"],
        "Candidate Name": h["name"],
        "Proposed Hire Date": start,
        "Actual Hire Date": start if started and it["HIRED"]["p"] == "Done" else None,
        "Reason for start date change (*Check RSU Grant Date as well)": h["reason"],
        "Date of Audit - Workday & Letter for start date change": h["moved_on"],
        "Offer Initiation Date": h["offer"],
        "HRS Associate": h["pex"],
        "Req Error": {5: "Wrong Location", 23: "Compensation Error"}.get(n),
        "Background Check Initiated w/in 48 hrs of Offer": R.workday(h["offer"], 1),
        "Offer Peer Check (Name of Checker)": others[n % 3],
        "Offer Peer Check Status": "Checked",
        "Correction needed": "Compensation" if n in (9, 30) else "No",
        "Date Offer Documents Issued": R.workday(h["offer"], 2),
        "Referral Bonus": ("Yes, processed during hire" if n % 9 == 0
                           else "Yet to be processed" if n % 13 == 0 else "N/A"),
        "Workday ID": h["wid"],
        "Quality Audit owner": others[(n + 1) % 3],
        "Date of Hire Check WD Profile vs. JR": hire_check,
        "Correction needed?": "No" if hire_check else None,
        "SNOW QA Form #": f"QA99{n:05d}" if hire_check else None,
        "Audit Month (auto)": f"{hire_check:%b %Y}" if hire_check else "",
        "Audit Status (auto)": "Completed" if hire_check else "Pending",
        "Contract Agreement sent DATE (LATAM, Italy, Portugal)":
            R.workday(h["offer"], 3) if h["country"] in R.CONTRACT_COUNTRIES else "N/A",
        "Workday / Sharepoint Onboarding Status": it["NHT"]["done"] or "In progress",
        "Space Column2": None,
        "Medical Check Issued/Received": med.get(it["MED"]["p"], "N/A") if it["MED"]["app"] else "N/A",
        "Day 1 Right to Work / I-9 (HR Associate)": h["pex"],
        "Day 1 Right to Work / I-9 Completed": ("✅" if it["RTW2"]["p"] == "Done"
                                                 else "In progress" if started else "To be completed"),
        "New Hire Induction": induction,
        "Benefits": ("✅" if started else "In progress") if cc in ("NL", "CH", "IT") else "N/A",
        "Guarenteed Commission": "Yes" if h["title"] in R.SALES_TITLES else "N/A",
        "Monday Day 1 - Wage Notice (US)": ("✅" if started else "Prepared") if cc == "US" else "N/A",
        "France register: Resting days, healthcare Mercer & DPAE":
            ("✅" if started else "In progress") if cc == "FR" else "N/A",
        "Completed": "✅" if started and all_done else None,
        "Comments": h["comment"],
    }
    assert list(row) == R.TRACKER_COLUMNS
    return [row[c] for c in R.TRACKER_COLUMNS]


# ================================================================== excel
FONT = "Arial"
CHARCOAL, CARBON, CLOUD, SILVER, WHITE = "2F3541", "5A657B", "E1E3E7", "F2F3F4", "FFFFFF"
INPUT = "FFF1CC"
LEVEL = {"Done": "ok", "Clear to start": "ok", "Ready": "ok", "Open": "track", "On track": "track",
         "Before start": "na", "Needs action": "act", "Action required": "act", "Overdue": "risk",
         "Issue": "risk", "At risk": "risk", "Not needed": "na", "Nothing open": "na",
         "In a system": "ok", "Partly": "act", "Manual today": "risk", "Calculated": "track"}
LOOK = {"ok": ("DFFBE5", "1E6B30"), "track": ("F2F3F4", "4A5568"), "act": ("FFF1CC", "7A5200"),
        "risk": ("FFEBEE", "AD050C"), "na": ("FFFFFF", "8A9099")}
DATE_FMT = "ddd d mmm yyyy"
HAIR = Side(style="thin", color=CLOUD)
GRID = Border(bottom=HAIR)

# Sheet ranges (rows 4 to 1000 leave room for more hires).
def rng(sheet, c, last=1000):
    return f"{sheet}!${c}$4:${c}${last}"


IT = {k: rng("Items", c) for k, c in dict(key="A", jr="B", item="E", tier="F", due="M", status="P",
                                         owner_name="R", open="V", score="W", skey="X").items()}
TR = {k: rng("Tracker", c, 200) for k, c in dict(jr="A", loc="C", country="D", region="E", title="H",
                                                name="I", proposed="J", actual="K", pex="O",
                                                wid="W").items()}
RD = {k: rng("Readiness", c, 200) for k, c in dict(jr="A", start="C", timing="D", rec="G", hm="H",
                                                  pex="I", hrc="J", t1="K", t2="L", t3="M", wait="N",
                                                  nowner="O", ndue="P", exc="Q").items()}
EXR = {k: rng("Exceptions", c, 200) for k, c in dict(jr="B", status="L").items()}


def fill(color):
    return PatternFill("solid", start_color=color, end_color=color)


def put(ws, r, c, v, bold=False, color="1F2328", size=10, fmt=None, wrap=False, bg=None, italic=False):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = Font(name=FONT, bold=bold, size=size, color=color, italic=italic)
    cell.alignment = Alignment(vertical="top", wrap_text=wrap)
    if fmt:
        cell.number_format = fmt
    if bg:
        cell.fill = fill(bg)
    return cell


def title(ws, text, note=None):
    put(ws, 1, 1, text, bold=True, size=14, color=CHARCOAL)
    if note:
        put(ws, 2, 1, note, color=CARBON)


def header(ws, row, names, inputs=(), height=30):
    for i, name in enumerate(names, 1):
        is_input = name in inputs
        c = put(ws, row, i, name, bold=True, color=CHARCOAL if is_input else WHITE,
                bg=INPUT if is_input else CHARCOAL, wrap=True)
        c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = height


def table(ws, name, ref):
    t = Table(displayName=name, ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False,
                                      showColumnStripes=False)
    ws.add_table(t)


def align(ws, ref, **kw):
    for row in ws[ref]:
        for c in row:
            c.alignment = Alignment(vertical="top", **kw)


def widths(ws, spec):
    for c, w in spec.items():
        ws.column_dimensions[c].width = w


def status_colors(ws, ref, labels):
    for lab in labels:
        bg, fg = LOOK[LEVEL[lab]]
        ws.conditional_formatting.add(ref, CellIsRule(
            operator="equal", formula=[f'"{lab}"'], fill=fill(bg),
            font=Font(color=fg, bold=LEVEL[lab] in ("act", "risk"), italic=LEVEL[lab] == "na")))


ITEM_LABELS = ["Done", "Open", "Needs action", "Overdue", "Issue", "Not needed"]
HIRE_LABELS = ["Clear to start", "Ready", "Done", "On track", "Action required", "At risk", "Overdue",
               "Before start", "Nothing open"]
DATA_LABELS = ["In a system", "Partly", "Manual today", "Calculated"]


def sheet_readme(wb):
    ws = wb.active
    ws.title = "Read me"
    ws.sheet_view.showGridLines = False
    put(ws, 1, 2, "Onboarding Readiness Tracker", bold=True, size=16, color=CHARCOAL)
    put(ws, 2, 2, "Future-state mockup for a Power BI report. General hires only. "
                  "All names and IDs are made up.", color=CARBON)
    put(ws, 3, 2, f"{R.VERSION} · {fmt_day(AS_OF)} {AS_OF.year}", color=CARBON)
    put(ws, 5, 2, "Settings", bold=True, size=11, color=CHARCOAL)
    put(ws, 6, 2, "As of date")
    put(ws, 6, 3, "=DATE(2026,12,17)", fmt=DATE_FMT, bg=INPUT)
    put(ws, 6, 4, "The real report uses today's date.", color=CARBON)
    put(ws, 7, 2, "Holidays")
    put(ws, 7, 3, R.HOLIDAYS[0], fmt=DATE_FMT, bg=INPUT)
    put(ws, 8, 3, R.HOLIDAYS[1], fmt=DATE_FMT, bg=INPUT)
    put(ws, 7, 4, "Mockup only. The real build uses each country's holiday calendar.", color=CARBON)
    put(ws, 10, 2, "What's in this file", bold=True, size=11, color=CHARCOAL)
    sheets = [
        ("Readiness", "One row per hire. The main report table: the three readiness columns, "
                      "what each hire is waiting on, and every item's status."),
        ("Candidate", "Pick a hire to see all of their items. Works like the report's drill-through."),
        ("Exceptions", "What went wrong, who owns it and what was decided."),
        ("Rules", "Thursday step 1. The items, due dates, owners, and how statuses work."),
        ("Columns", "Thursday step 2. Today's tracker columns: what each is for, where it could come "
                    "from, and a proposal."),
        ("Questions", "Thursday step 3. Open questions for the workshop, by owner."),
        ("Items", "One row per hire per item. The data the report reads."),
        ("Tracker", "Today's General OB columns, unchanged, with made-up data."),
    ]
    for i, (s, what) in enumerate(sheets):
        c = put(ws, 11 + i, 2, s, bold=True, color="00408C")
        c.hyperlink = Hyperlink(ref=c.coordinate, location=f"'{s}'!A1", display=s)
        put(ws, 11 + i, 3, what, wrap=False)
    r = 11 + len(sheets) + 1
    put(ws, r, 2, "Try it", bold=True, size=11, color=CHARCOAL)
    put(ws, r + 1, 2, "Yellow cells and yellow headers are inputs. Change a Progress value in Items, or "
                      "a Proposed Hire Date in Tracker, and Readiness and Candidate update.")
    put(ws, r + 2, 2, "Everything else is worked out by formulas, the way the report would work it out.")
    r += 4
    put(ws, r, 2, "Status colors", bold=True, size=11, color=CHARCOAL)
    for i, (lab, note) in enumerate([("Clear to start", "All done. Also Ready and Done."),
                                     ("On track", "Open, nothing due in the next 2 working days."),
                                     ("Action required", "Something is due within 2 working days, "
                                                         "or waiting on someone."),
                                     ("At risk", "Something is overdue or has an issue. Also Overdue.")]):
        bg, fg = LOOK[LEVEL[lab]]
        put(ws, r + 1 + i, 2, lab, bold=True, color=fg, bg=bg)
        put(ws, r + 1 + i, 3, note)
    align(ws, "C6:C8", horizontal="left", indent=1)
    align(ws, "D6:D8", indent=1)
    widths(ws, {"A": 2, "B": 18, "C": 22, "D": 60})
    return ws


def sheet_readiness(wb, hires):
    ws = wb.create_sheet("Readiness")
    title(ws, "Readiness: one row per hire")
    cols = (["JR", "Candidate", "Start date", "Timing", "Country", "Region", "Recruiter",
             "Hiring manager", "PEX owner", "HR case", "Cleared to start", "Day 1 ready", "After Day 1",
             "Waiting on", "Next step owner", "Next step due", "Open exceptions"]
            + [it["short"] for it in R.ITEMS] + ["Next step key"])
    bands = [("A", "J", "About the hire", CLOUD), ("K", "Q", "Readiness (new, worked out)", "CCE3FF"),
             ("R", "V", "Cleared to start items", SILVER), ("W", "Z", "Day 1 ready items", SILVER),
             ("AA", "AD", "After Day 1 items", SILVER), ("AE", "AE", "Helper", "FFFFFF")]
    for a, b, text, bg in bands:
        if a != b:
            ws.merge_cells(f"{a}2:{b}2")
        c = ws[f"{a}2"]
        c.value = text
        c.font = Font(name=FONT, bold=True, size=10, color=CHARCOAL)
        c.fill = fill(bg)
        c.alignment = Alignment(horizontal="left", vertical="center")
    header(ws, 3, cols, inputs={"JR", "Recruiter", "Hiring manager", "HR case"})
    m = "MATCH($A{r},%s,0)" % TR["jr"]
    for i, h in enumerate(hires):
        r = 4 + i
        mt = m.format(r=r)
        cnt = lambda tier, st: (f'COUNTIFS({IT["jr"]},$A{r},{IT["tier"]},"{tier}",{IT["status"]},"{st}")')
        def tier_formula(tier, ok, bad, before=False):
            f = (f'IF({cnt(tier, "Overdue")}+{cnt(tier, "Issue")}>0,"{bad}",'
                 f'IF({cnt(tier, "Needs action")}>0,"Action required",'
                 f'IF({cnt(tier, "Open")}>0,"On track","{ok}")))')
            return f'=IF($C{r}>AsOf,"Before start",{f})' if before else "=" + f
        nk = f'MATCH($A{r}&"|"&$AE{r},{IT["skey"]},0)'
        row = [
            h["jr"],
            f"=INDEX({TR['name']},{mt})",
            f'=IF(INDEX({TR["actual"]},{mt})<>"",INDEX({TR["actual"]},{mt}),INDEX({TR["proposed"]},{mt}))',
            f'=IF($C{r}>AsOf,"T-"&(NETWORKDAYS(AsOf,$C{r},Holidays)-1),"Started")',
            f"=INDEX({TR['country']},{mt})",
            f"=INDEX({TR['region']},{mt})",
            h["recruiter"], h["hm"],
            f"=INDEX({TR['pex']},{mt})",
            h["hrc"],
            tier_formula("Cleared to start", "Clear to start", "At risk"),
            tier_formula("Day 1 ready", "Ready", "At risk"),
            tier_formula("After Day 1", "Done", "Overdue", before=True),
            f'=IF($AE{r}=0,"Nothing open",INDEX({IT["item"]},{nk}))',
            f'=IF($AE{r}=0,"",INDEX({IT["owner_name"]},{nk}))',
            f'=IF($AE{r}=0,"",INDEX({IT["due"]},{nk}))',
            f'=COUNTIFS({EXR["jr"]},$A{r},{EXR["status"]},"Open")',
        ]
        for it in R.ITEMS:
            row.append(f'=IFERROR(INDEX({IT["status"]},MATCH($A{r}&"|{it["code"]}",{IT["key"]},0)),"")')
        row.append(f'=_xlfn.MINIFS({IT["score"]},{IT["jr"]},$A{r},{IT["open"]},1)')
        for j, v in enumerate(row, 1):
            fmt = DATE_FMT if cols[j - 1] in ("Start date", "Next step due") else None
            c = put(ws, r, j, v, fmt=fmt)
            c.border = GRID
    last = 3 + len(hires)
    table(ws, "tblReadiness", f"A3:{L(len(cols))}{last}")
    status_colors(ws, f"K4:M{last}", HIRE_LABELS)
    status_colors(ws, f"R4:AD{last}", ITEM_LABELS)
    align(ws, f"D4:D{last}", horizontal="center")
    align(ws, f"Q4:Q{last}", horizontal="center")
    align(ws, f"K4:M{last}", indent=1)
    align(ws, f"R4:AD{last}", indent=1)
    widths(ws, {"A": 10, "B": 18, "C": 15, "D": 9, "E": 20, "F": 12, "G": 13, "H": 15, "I": 12,
                "J": 12, "K": 15, "L": 15, "M": 15, "N": 24, "O": 16, "P": 15, "Q": 10, "AE": 12})
    for j in range(18, 31):
        ws.column_dimensions[L(j)].width = 14
    ws.column_dimensions["AE"].hidden = True
    ws.freeze_panes = "C4"
    return ws


def sheet_items(wb, hires):
    ws = wb.create_sheet("Items")
    title(ws, "Items: one row per hire per item",
          "This is the table the report reads. Yellow columns are inputs. In the real build they "
          "come from Workday, ServiceNow, First Advantage and PEX.")
    cols = ["Key", "JR", "Candidate", "Item code", "Item", "Tier", "Tier no", "Order", "Applies",
            "Offset", "Counting", "Start date", "Due date", "Progress", "Done on", "Status", "Owner",
            "Owner name", "Detail", "Source", "Data status", "Open", "Score", "Score key"]
    header(ws, 3, cols, inputs={"Applies", "Progress", "Done on", "Owner", "Detail"})
    r = 4
    for h in hires:
        for it in R.ITEMS:
            i = h["items"][it["code"]]
            vals = [
                f'=$B{r}&"|"&$D{r}', h["jr"],
                f"=INDEX({TR['name']},MATCH($B{r},{TR['jr']},0))",
                it["code"], it["name"], it["tier_name"], it["tier"], it["order"],
                "Yes" if i["app"] else "No", i["off"], it["counting"],
                f"=INDEX({RD['start']},MATCH($B{r},{RD['jr']},0))",
                f'=IF($I{r}="No","",IF($K{r}="Calendar days",$L{r}+$J{r},WORKDAY($L{r},$J{r},Holidays)))',
                i["p"], i["done"],
                (f'=IF(OR($I{r}="No",$N{r}="Not needed"),"Not needed",IF($N{r}="Done","Done",'
                 f'IF($N{r}="Issue","Issue",IF($M{r}<AsOf,"Overdue",IF(OR($N{r}="Needs info",'
                 f'NETWORKDAYS(AsOf,$M{r},Holidays)-1<=2),"Needs action","Open")))))'),
                i["owner"],
                (f'=IF($Q{r}="New hire",$C{r},IF($Q{r}="Hiring manager",'
                 f'INDEX({RD["hm"]},MATCH($B{r},{RD["jr"]},0)),IF($Q{r}="PEX",'
                 f'INDEX({RD["pex"]},MATCH($B{r},{RD["jr"]},0)),$Q{r})))'),
                i["detail"], it["source"], it["data"],
                f'=IF(OR($P{r}="Issue",$P{r}="Overdue",$P{r}="Needs action",$P{r}="Open"),1,0)',
                (f'=IF($V{r}=1,IF($P{r}="Issue",1,IF($P{r}="Overdue",2,IF($P{r}="Needs action",3,4)))'
                 f'*10000000+($M{r}-DATE(2025,1,1))*100+$H{r},"")'),
                f'=IF($V{r}=1,$B{r}&"|"&$W{r},"")',
            ]
            for j, v in enumerate(vals, 1):
                fmt = DATE_FMT if cols[j - 1] in ("Start date", "Due date", "Done on") else None
                put(ws, r, j, v, fmt=fmt).border = GRID
            r += 1
    last = r - 1
    table(ws, "tblItems", f"A3:X{last}")
    status_colors(ws, f"P4:P{last}", ITEM_LABELS)
    status_colors(ws, f"U4:U{last}", DATA_LABELS)
    align(ws, f"P4:P{last}", indent=1)
    align(ws, f"U4:U{last}", indent=1)
    align(ws, f"N4:N{last}", indent=1)
    for col in "GHJV":
        align(ws, f"{col}4:{col}{last}", horizontal="center")
    dv = DataValidation(type="list", formula1='"' + ",".join(R.PROGRESS) + '"', allow_blank=True)
    dv.add(f"N4:N{last}")
    dv2 = DataValidation(type="list", formula1='"Yes,No"', allow_blank=False)
    dv2.add(f"I4:I{last}")
    owners = "PEX,New hire,Hiring manager,EUT,Global mobility,HR and Security,Payroll"
    dv3 = DataValidation(type="list", formula1=f'"{owners}"', allow_blank=False)
    dv3.add(f"Q4:Q{last}")
    for d in (dv, dv2, dv3):
        ws.add_data_validation(d)
    widths(ws, {"A": 14, "B": 10, "C": 18, "D": 8, "E": 26, "F": 15, "G": 7, "H": 7, "I": 8, "J": 7,
                "K": 13, "L": 15, "M": 15, "N": 12, "O": 15, "P": 13, "Q": 15, "R": 16, "S": 48,
                "T": 28, "U": 13, "V": 6, "W": 11, "X": 20})
    ws.freeze_panes = "F4"
    return ws


def sheet_exceptions(wb, exceptions):
    ws = wb.create_sheet("Exceptions")
    title(ws, "Exceptions: what went wrong, who owns it, what was decided",
          "In the real build Power Automate opens these. PEX records the decision.")
    cols = ["Exception ID", "JR", "Candidate", "Start date", "Exception", "Item", "Opened", "Owner",
            "Owner name", "Next step", "Decision", "Status", "Closed", "Days open", "When"]
    header(ws, 3, cols, inputs={"Exception ID", "JR", "Exception", "Item", "Opened", "Owner",
                                "Next step", "Decision", "Status", "Closed"})
    for k, e in enumerate(exceptions):
        r = 4 + k
        vals = [e["id"], e["jr"], f"=INDEX({TR['name']},MATCH($B{r},{TR['jr']},0))",
                f"=INDEX({RD['start']},MATCH($B{r},{RD['jr']},0))", e["type"], e["item_name"],
                e["opened"], e["owner"],
                (f'=IF($H{r}="PEX owner",INDEX({RD["pex"]},MATCH($B{r},{RD["jr"]},0)),'
                 f'IF($H{r}="Hiring manager",INDEX({RD["hm"]},MATCH($B{r},{RD["jr"]},0)),$H{r}))'),
                e["next"], e["decision"], e["status"], e["closed"],
                f'=IF($L{r}="Open",AsOf-$G{r},$M{r}-$G{r})',
                f'=IF($G{r}<$D{r},"Before start","After start")']
        for j, v in enumerate(vals, 1):
            fmt = DATE_FMT if cols[j - 1] in ("Start date", "Opened", "Closed") else None
            put(ws, r, j, v, fmt=fmt, wrap=cols[j - 1] == "Next step").border = GRID
    last = 3 + len(exceptions)
    table(ws, "tblExceptions", f"A3:O{last}")
    dv = DataValidation(type="list", formula1='"Open,Closed"', allow_blank=False)
    dv.add(f"L4:L{last}")
    ws.add_data_validation(dv)
    ws.conditional_formatting.add(f"L4:L{last}", CellIsRule(
        operator="equal", formula=['"Open"'], fill=fill(LOOK["risk"][0]), font=Font(color=LOOK["risk"][1], bold=True)))
    align(ws, f"E4:E{last}", indent=1)
    align(ws, f"H4:H{last}", indent=1)
    align(ws, f"L4:L{last}", indent=1)
    align(ws, f"N4:N{last}", horizontal="center")
    widths(ws, {"A": 12, "B": 10, "C": 16, "D": 15, "E": 42, "F": 24, "G": 15, "H": 17, "I": 16,
                "J": 52, "K": 22, "L": 10, "M": 15, "N": 9, "O": 13})
    ws.freeze_panes = "D4"
    return ws


def sheet_candidate(wb, hires):
    ws = wb.create_sheet("Candidate")
    ws.sheet_view.showGridLines = False
    title(ws, "Candidate: everything for one hire", "Pick a hire in the yellow cell.")
    put(ws, 4, 2, "Pick a hire", bold=True)
    put(ws, 4, 3, "Olivia Hart", bold=True, bg=INPUT)
    dv = DataValidation(type="list", formula1=f"Tracker!$I$4:$I${3 + len(hires)}", allow_blank=False)
    dv.add("C4")
    ws.add_data_validation(dv)
    jr = "$C$6"
    rd = lambda key: f"INDEX({RD[key]},MATCH({jr},{RD['jr']},0))"
    tr = lambda key: f"INDEX({TR[key]},MATCH({jr},{TR['jr']},0))"
    left = [("JR", f"=INDEX({TR['jr']},MATCH($C$4,{TR['name']},0))", None),
            ("Job title", f"={tr('title')}", None),
            ("Location", f'={tr("loc")}&", "&{tr("country")}', None),
            ("Start date", f"={rd('start')}", DATE_FMT),
            ("Timing", f"={rd('timing')}", None)]
    right = [("Recruiter", f"={rd('rec')}"), ("Hiring manager", f"={rd('hm')}"),
             ("PEX owner", f"={rd('pex')}"), ("HR case", f"={rd('hrc')}"),
             ("Workday ID", f"={tr('wid')}")]
    for i, (lab, f, fmt) in enumerate(left):
        put(ws, 6 + i, 2, lab, color=CARBON)
        put(ws, 6 + i, 3, f, bold=lab == "JR", fmt=fmt)
    for i, (lab, f) in enumerate(right):
        put(ws, 6 + i, 5, lab, color=CARBON)
        put(ws, 6 + i, 6, f)
    status = [("Cleared to start", f"={rd('t1')}"), ("Day 1 ready", f"={rd('t2')}"),
              ("After Day 1", f"={rd('t3')}")]
    nxt = [("Waiting on", f"={rd('wait')}", None), ("Next step owner", f"={rd('nowner')}", None),
           ("Next step due", f"={rd('ndue')}", DATE_FMT), ("Open exceptions", f"={rd('exc')}", None)]
    for i, (lab, f) in enumerate(status):
        put(ws, 12 + i, 2, lab, bold=True)
        put(ws, 12 + i, 3, f, bold=True)
    for i, (lab, f, fmt) in enumerate(nxt):
        put(ws, 12 + i, 5, lab, color=CARBON)
        put(ws, 12 + i, 6, f, fmt=fmt)
    status_colors(ws, "C12:C14", HIRE_LABELS)
    cols = ["Item", "Tier", "Due", "Status", "Owner", "Detail", "Source"]
    for j, name in enumerate(cols, 2):
        c = put(ws, 17, j, name, bold=True, color=WHITE, bg=CHARCOAL)
    def look(c, text=False):
        tail = '&""' if text else ""
        return f'=IFERROR(INDEX({rng("Items", c)},MATCH({jr}&"|"&"%s",{IT["key"]},0)){tail},"")'
    for i, it in enumerate(R.ITEMS):
        r = 18 + i
        put(ws, r, 2, it["name"])
        put(ws, r, 3, it["tier_name"], color=CARBON)
        put(ws, r, 4, look("M") % it["code"], fmt=DATE_FMT)
        put(ws, r, 5, look("P", True) % it["code"])
        put(ws, r, 6, look("R", True) % it["code"])
        put(ws, r, 7, look("S", True) % it["code"])
        put(ws, r, 8, it["source"], color=CARBON)
        for j in range(2, 9):
            ws.cell(row=r, column=j).border = GRID
    end = 17 + len(R.ITEMS)
    status_colors(ws, f"E18:E{end}", ITEM_LABELS)
    align(ws, "C6:C10", horizontal="left")
    align(ws, "F6:F15", horizontal="left")
    align(ws, "C12:C14", indent=1)
    align(ws, f"D18:D{end}", horizontal="left")
    align(ws, f"E18:E{end}", indent=1)
    widths(ws, {"A": 2, "B": 26, "C": 18, "D": 16, "E": 16, "F": 18, "G": 54, "H": 40})
    return ws


def sheet_rules(wb):
    ws = wb.create_sheet("Rules")
    ws.sheet_view.showGridLines = False
    title(ws, "Rules: items, due dates and statuses",
          "T-3 means 3 working days before the start date. Day 3 means the 3rd working day, "
          "counting the start date as Day 1.")
    cols = ["Tier", "Item", "What it covers", "Applies to", "Due", "Owner", "Source", "Data status",
            "Blocks the start?"]
    header(ws, 4, cols)
    for i, it in enumerate(R.ITEMS):
        r = 5 + i
        vals = [it["tier_name"], it["name"], it["covers"], it["applies"], it["due"], it["owner"],
                it["source"], it["data"], "Yes" if it["tier"] == 1 else "No"]
        for j, v in enumerate(vals, 1):
            put(ws, r, j, v, wrap=True, bold=j == 2).border = GRID
    last = 4 + len(R.ITEMS)
    table(ws, "tblRules", f"A4:I{last}")
    status_colors(ws, f"H5:H{last}", DATA_LABELS)
    r = last + 2
    put(ws, r, 1, "Item statuses", bold=True, size=11, color=CHARCOAL)
    for i, (s, when) in enumerate(R.ITEM_STATUS):
        bg, fg = LOOK[LEVEL[s]]
        put(ws, r + 1 + i, 1, s, bold=True, color=fg, bg=bg)
        put(ws, r + 1 + i, 2, when)
    r += len(R.ITEM_STATUS) + 2
    put(ws, r, 1, "Hire statuses", bold=True, size=11, color=CHARCOAL)
    heads = ["Column", "All done", "Open, nothing due soon", "Something needs action",
             "Something overdue or an issue"]
    for j, v in enumerate(heads, 1):
        put(ws, r + 1, j, v, bold=True, color=WHITE, bg=CHARCOAL)
    for i, (column, ok, bad) in enumerate(R.HIRE_STATUS):
        for j, v in enumerate([column, ok, "On track", "Action required", bad], 1):
            c = put(ws, r + 2 + i, j, v, bold=j == 1)
            if j > 1:
                bg, fg = LOOK[LEVEL[v]]
                c.fill, c.font = fill(bg), Font(name=FONT, size=10, color=fg, bold=LEVEL[v] in ("act", "risk"))
    r += 6
    put(ws, r, 1, "After Day 1 shows Before start until the start date.", color=CARBON)
    put(ws, r + 1, 1, "Waiting on is the most urgent open item: an issue first, then overdue, then "
                      "needs action, then open. Ties go to the earliest due date.", color=CARBON)
    r += 3
    put(ws, r, 1, "Exceptions", bold=True, size=11, color=CHARCOAL)
    for j, v in enumerate(["Exception", "Opens when", "Owner", "Possible decisions"], 1):
        put(ws, r + 1, j, v, bold=True, color=WHITE, bg=CHARCOAL)
    for i, row in enumerate(R.EXCEPTION_TYPES):
        for j, v in enumerate(row, 1):
            put(ws, r + 2 + i, j, v, wrap=True, bold=j == 1).border = GRID
    r += len(R.EXCEPTION_TYPES) + 3
    put(ws, r, 1, "Data status", bold=True, size=11, color=CHARCOAL)
    for i, (s, note) in enumerate(R.DATA_STATUS):
        bg, fg = LOOK[LEVEL[s]]
        put(ws, r + 1 + i, 1, s, bold=True, color=fg, bg=bg)
        put(ws, r + 1 + i, 2, note)
    r += len(R.DATA_STATUS) + 2
    put(ws, r, 1, "Not in this version", bold=True, size=11, color=CHARCOAL)
    for i, s in enumerate(R.LATER):
        put(ws, r + 1 + i, 1, s)
    widths(ws, {"A": 22, "B": 28, "C": 44, "D": 29, "E": 28, "F": 16, "G": 30, "H": 13, "I": 10})
    return ws


def sheet_columns(wb):
    ws = wb.create_sheet("Columns")
    title(ws, "Columns: today's General OB tracker, column by column",
          "A proposal to check with PEX. Last column is for PEX's answer.")
    cols = ["#", "Column", "Header", "Group", "What it's for", "Who fills it today", "Future source",
            "Data status", "Link to readiness", "Who needs it", "Proposal", "PEX answer"]
    header(ws, 3, cols, inputs={"PEX answer"})
    for i, name in enumerate(R.TRACKER_COLUMNS):
        r = 4 + i
        g, what, who, src, ds, link, need, prop = R.COLUMN_INVENTORY[name]
        vals = [i + 1, L(i + 1), name, g, what, who, src, ds, link, need, prop, None]
        for j, v in enumerate(vals, 1):
            put(ws, r, j, v, wrap=j in (3, 5, 6, 7, 9, 11), bold=j == 3).border = GRID
    last = 3 + len(R.TRACKER_COLUMNS)
    table(ws, "tblColumns", f"A3:L{last}")
    status_colors(ws, f"H4:H{last}", DATA_LABELS)
    ws.conditional_formatting.add(f"K4:K{last}", FormulaRule(
        formula=['LEFT($K4,3)="Ask"'], font=Font(color="00408C", bold=True)))
    align(ws, f"A4:B{last}", horizontal="center")
    r = last + 2
    put(ws, r, 3, "New columns the report adds", bold=True, size=11, color=CHARCOAL)
    for i, vals in enumerate([("Column", "What it's for", "Source", "Data status")] + R.NEW_COLUMNS):
        rr = r + 1 + i
        ws.merge_cells(f"D{rr}:F{rr}")
        for col, v in zip("CDGH", vals):
            c = put(ws, rr, " ABCDEFGH".index(col), v, bold=i == 0 or col == "C", wrap=col == "G")
            if i == 0:
                c.font = Font(name=FONT, bold=True, size=10, color=WHITE)
        for col in "CDEFGH":
            ws[f"{col}{rr}"].fill = fill(CHARCOAL) if i == 0 else PatternFill()
            ws[f"{col}{rr}"].border = GRID
    end = r + 1 + len(R.NEW_COLUMNS)
    status_colors(ws, f"H{r + 2}:H{end}", DATA_LABELS)
    widths(ws, {"A": 5, "B": 8, "C": 30, "D": 16, "E": 34, "F": 24, "G": 26, "H": 13, "I": 26,
                "J": 11, "K": 34, "L": 24})
    ws.freeze_panes = "D4"
    return ws


def sheet_questions(wb):
    ws = wb.create_sheet("Questions")
    title(ws, "Questions for the workshop, by owner",
          "The mockup uses the assumption until we hear otherwise.")
    cols = ["#", "For", "Question", "Why it matters", "What the mockup assumes", "Answer"]
    header(ws, 3, cols, inputs={"Answer"})
    for i, q in enumerate(R.QUESTIONS):
        r = 4 + i
        for j, v in enumerate([i + 1, *q, None], 1):
            put(ws, r, j, v, wrap=j > 2, bold=j == 2).border = GRID
    table(ws, "tblQuestions", f"A3:F{3 + len(R.QUESTIONS)}")
    align(ws, f"A4:A{3 + len(R.QUESTIONS)}", horizontal="center")
    widths(ws, {"A": 5, "B": 26, "C": 58, "D": 40, "E": 44, "F": 30})
    ws.freeze_panes = "C4"
    return ws


def sheet_tracker(wb, hires):
    ws = wb.create_sheet("Tracker")
    title(ws, "Tracker: today's General OB columns, unchanged (made-up data). "
              "PEX fills them all today, except the two marked (auto).")
    for i, name in enumerate(R.TRACKER_COLUMNS, 1):
        if name in R.TRACKER_NOTES:
            put(ws, 2, i, R.TRACKER_NOTES[name], color=CARBON, size=9, wrap=True)
    header(ws, 3, R.TRACKER_COLUMNS, height=45)
    rows = sorted(hires, key=lambda h: (h["start"], h["n"]))
    di = {c: i + 1 for i, c in enumerate(R.TRACKER_COLUMNS)}
    for k, h in enumerate(rows):
        r = 4 + k
        for j, v in enumerate(h["tracker"], 1):
            name = R.TRACKER_COLUMNS[j - 1]
            if name == "Audit Month (auto)":
                y = L(di["Date of Hire Check WD Profile vs. JR"])
                v = f'=IF({y}{r}="","",TEXT({y}{r},"mmm yyyy"))'
            elif name == "Audit Status (auto)":
                a = L(di["SNOW QA Form #"])
                v = f'=IF({a}{r}="","Pending","Completed")'
            fmt = DATE_FMT if isinstance(v, date) else None
            put(ws, r, j, v, fmt=fmt).border = GRID
    last = 3 + len(rows)
    table(ws, "tblTracker", f"A3:{L(len(R.TRACKER_COLUMNS))}{last}")
    for i, name in enumerate(R.TRACKER_COLUMNS, 1):
        ws.column_dimensions[L(i)].width = 16
    widths(ws, {"A": 10, "I": 18, "L": 26, "AP": 36})
    ws.freeze_panes = "A4"
    return ws


def write_excel(hires, exceptions, path):
    wb = Workbook()
    sheet_readme(wb)
    sheet_readiness(wb, hires)
    sheet_candidate(wb, hires)
    sheet_exceptions(wb, exceptions)
    sheet_rules(wb)
    sheet_columns(wb)
    sheet_questions(wb)
    sheet_items(wb, hires)
    sheet_tracker(wb, hires)
    wb.defined_names.add(DefinedName("AsOf", attr_text="'Read me'!$C$6"))
    wb.defined_names.add(DefinedName("Holidays", attr_text="'Read me'!$C$7:$C$8"))
    colors = {"Readiness": "118DFF", "Candidate": "118DFF", "Exceptions": "118DFF",
              "Rules": "8A9099", "Columns": "8A9099", "Questions": "8A9099",
              "Items": CHARCOAL, "Tracker": CHARCOAL}
    for ws in wb.worksheets:
        if ws.title in colors:
            ws.sheet_properties.tabColor = colors[ws.title]
    wb.active = 1  # open on Readiness
    for i, ws in enumerate(wb.worksheets):
        ws.sheet_view.tabSelected = i == 1
    wb.save(path)


# =================================================================== html
def iso(d):
    return d.isoformat() if d else None


def disp(v):
    if v is None:
        return ""
    if isinstance(v, date):
        return f"{v.day} {v:%b} {v.year}"
    return str(v)


def write_html(hires, exceptions, path):
    data = dict(
        version=R.VERSION, asOf=iso(AS_OF),
        items=[dict(code=it["code"], name=it["name"], short=it["short"], tier=it["tier"],
                    tierName=it["tier_name"], due=it["due"], owner=it["owner"], source=it["source"],
                    data=it["data"], covers=it["covers"], applies=it["applies"]) for it in R.ITEMS],
        tiers=R.TIERS, tierNote=R.TIER_NOTE, itemStatus=R.ITEM_STATUS,
        hireStatus=R.HIRE_STATUS, exceptionTypes=R.EXCEPTION_TYPES, dataStatus=R.DATA_STATUS,
        later=R.LATER, recruiters=R.RECRUITERS, trackerCols=R.TRACKER_COLUMNS,
        hires=[dict(
            jr=h["jr"], name=h["name"], title=h["title"], city=h["city"], country=h["country"],
            region=h["region"], recruiter=h["recruiter"], hm=h["hm"], pex=h["pex"], hrc=h["hrc"],
            wid=h["wid"], emp=h["emp"], start=iso(h["start"]), started=h["started"],
            wd=(R.networkdays(AS_OF, h["start"]) - 1) if not h["started"]
            else R.networkdays(h["start"], AS_OF),
            movedFrom=iso(h["moved_from"]), reason=h["reason"], t1=h["t1"], t2=h["t2"], t3=h["t3"],
            next=h["next"], openExc=h["open_exc"],
            items={c: dict(s=i["s"], p=i["p"], due=iso(i["due"]), done=iso(i["done"]), owner=i["owner"],
                           ownerName=i["owner_name"], detail=i["detail"]) for c, i in h["items"].items()},
            tracker=[disp(v) for v in h["tracker"]]) for h in hires],
        exceptions=[dict(id=e["id"], jr=e["jr"], name=e["name"], start=iso(e["start"]), type=e["type"],
                         item=e["item"], itemName=e["item_name"], opened=iso(e["opened"]),
                         owner=e["owner"], ownerName=e["owner_name"], next=e["next"],
                         decision=e["decision"], status=e["status"], closed=iso(e["closed"]),
                         days=e["days"], when=e["when"]) for e in exceptions],
    )
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tpl = (HERE / "src" / "report.html").read_text(encoding="utf-8")
    assert tpl.count("/*DATA*/") == 1
    path.write_text(tpl.replace("/*DATA*/", blob), encoding="utf-8")


def main():
    hires, exceptions = build_model()
    out = HERE / "dist"
    out.mkdir(exist_ok=True)
    write_excel(hires, exceptions, out / f"{NAME}.xlsx")
    write_html(hires, exceptions, out / f"{NAME}.html")
    print(f"Wrote {out / NAME}.xlsx and .html ({len(hires)} hires, {len(exceptions)} exceptions)")


if __name__ == "__main__":
    main()
