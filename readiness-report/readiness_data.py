"""Rules and made-up data for the Onboarding Readiness Tracker mockup.

Everything about the hires is invented: names, IDs, dates and details.
The rules (items, due dates, owners, statuses, exceptions) are the
proposal for the PEX workshop, not agreed policy.

build.py turns this into the Excel workbook and the HTML preview.
"""
from datetime import date, timedelta

VERSION = "v0.1"
AS_OF = date(2026, 12, 17)  # Thursday. The real report uses today's date.
# Mockup only. The real build uses each country's holiday calendar.
HOLIDAYS = [date(2026, 12, 25), date(2027, 1, 1)]


# ---------------------------------------------------------------- calendar
def is_workday(d):
    return d.weekday() < 5 and d not in HOLIDAYS


def workday(d, n):
    """Same as Excel WORKDAY(d, n, Holidays)."""
    step = 1 if n > 0 else -1
    k = abs(n)
    while k:
        d += timedelta(days=step)
        if is_workday(d):
            k -= 1
    return d


def networkdays(a, b):
    """Same as Excel NETWORKDAYS(a, b, Holidays): both ends count."""
    if b < a:
        return -networkdays(b, a)
    n, d = 0, a
    while d <= b:
        n += is_workday(d)
        d += timedelta(days=1)
    return n


# ------------------------------------------------------------------- rules
TIERS = ["Cleared to start", "Day 1 ready", "After Day 1"]
TIER_NOTE = {
    "Cleared to start": "Must be done before the hire can start. Blocks the start.",
    "Day 1 ready": "Should be done before Day 1. Doesn't block the start.",
    "After Day 1": "Checks in the first 30 days.",
}

# offset: working days from the start date (Day 1 = the start date).
# BGC2 counts calendar days.
ITEMS = [
    dict(code="BGC1", name="Background check, part 1", short="BGC part 1", tier=1, offset=-3,
         owner="PEX", source="First Advantage, via Workday", data="Partly",
         covers="Criminal record and ID check", due="T-3 (Wednesday)",
         applies="All hires"),
    dict(code="RTW1", name="Right to work, new hire part", short="Right to work (hire)", tier=1, offset=-5,
         owner="New hire", source="Workday", data="In a system",
         covers="US: I-9 Section 1. Elsewhere: documents uploaded", due="T-5",
         applies="All hires"),
    dict(code="IMM", name="Immigration ready", short="Immigration", tier=1, offset=-3,
         owner="Global mobility", source="Global mobility tracker", data="Manual today",
         covers="Visa or work permit in place", due="T-3 in country, T-10 if moving countries",
         applies="Only if a visa or permit is needed"),
    dict(code="MED", name="Medical check", short="Medical", tier=1, offset=-5,
         owner="PEX", source="Clinic, by email", data="Manual today",
         covers="Pre-employment medical", due="T-5",
         applies="France, Poland, Portugal, Spain"),
    dict(code="CONF", name="Start confirmed", short="Start confirmed", tier=1, offset=-2,
         owner="PEX", source="New field (Workday has no status for this)", data="Manual today",
         covers="PEX confirms the start once the checks above are clear", due="T-2",
         applies="All hires"),
    dict(code="LAPO", name="Laptop ordered", short="Laptop ordered", tier=2, offset=-10,
         owner="Hiring manager", source="ServiceNow", data="In a system",
         covers="EUT orders the standard build if it isn't ordered by T-10", due="T-10",
         applies="All hires"),
    dict(code="LAPD", name="Laptop delivered", short="Laptop delivered", tier=2, offset=-2,
         owner="EUT", source="ServiceNow and courier tracking", data="Partly",
         covers="If it will be late, the hire gets a loaner. The start doesn't move", due="T-2",
         applies="All hires"),
    dict(code="NHT", name="New hire tasks", short="New hire tasks", tier=2, offset=-10,
         owner="New hire", source="Workday and ServiceNow", data="In a system",
         covers="Confirm start date. Profile, tax and banking. Photo and intro", due="T-10",
         applies="All hires"),
    dict(code="HMT", name="Manager tasks", short="Manager tasks", tier=2, offset=-10,
         owner="Hiring manager", source="ServiceNow", data="In a system",
         covers="Pick a buddy (T-10). Day 1 host (T-5). Welcome note (T-3)",
         due="Next open task: T-10, T-5 or T-3", applies="All hires"),
    dict(code="HIRED", name="Moved to Hired", short="Moved to Hired", tier=3, offset=0,
         owner="Hiring manager", source="Workday", data="In a system",
         covers="Manager confirms the hire started. This sends the record to payroll", due="Day 1",
         applies="All hires"),
    dict(code="RTW2", name="Right to work verified", short="Right to work verified", tier=3, offset=2,
         owner="PEX", source="Workday (US), the tracker elsewhere", data="Partly",
         covers="US: I-9 Section 2", due="Day 3", applies="All hires"),
    dict(code="PAY", name="Payroll ready", short="Payroll ready", tier=3, offset=4,
         owner="PEX", source="Not defined yet", data="Manual today",
         covers="Bank, tax and pay details complete. Definition to agree", due="Day 5",
         applies="All hires"),
    dict(code="BGC2", name="Background check, part 2", short="BGC part 2", tier=3, offset=29,
         counting="Calendar days", owner="PEX", source="First Advantage, via Workday", data="Partly",
         covers="Education and past employers. Can be waived with manager approval",
         due="Day 30 (calendar days)", applies="All hires"),
]
for i, it in enumerate(ITEMS, 1):
    it["order"] = i
    it.setdefault("counting", "Working days")
    it["tier_name"] = TIERS[it["tier"] - 1]
ITEM = {it["code"]: it for it in ITEMS}

PROGRESS = ["Not started", "In progress", "Needs info", "Issue", "Done", "Not needed"]
ITEM_STATUS = [
    ("Done", "The source says it's done."),
    ("Open", "Not done yet. Due in 3 or more working days."),
    ("Needs action", "Due within 2 working days, or waiting on someone to send something."),
    ("Overdue", "Past the due date and not done."),
    ("Issue", "A problem that won't fix itself, such as a flagged check or a late laptop."),
    ("Not needed", "Doesn't apply to this hire."),
]
# (column, label when all done, label when something is overdue or has an issue)
HIRE_STATUS = [
    ("Cleared to start", "Clear to start", "At risk"),
    ("Day 1 ready", "Ready", "At risk"),
    ("After Day 1", "Done", "Overdue"),
]
MANAGER_TASKS = [("Buddy", -10), ("Day 1 host", -5), ("Welcome note", -3)]

EXCEPTION_TYPES = [
    ("Start at risk", "A Cleared to start item is overdue or has an issue before the start.",
     "PEX owner", "Chase, or move the start date"),
    ("Background check flagged", "First Advantage flags the check.",
     "HR and Security", "Hold, move the start date, or withdraw the offer"),
    ("Started before cleared", "The hire started with a Cleared to start item not done.",
     "HR and Security", "Keep working, or pause access"),
    ("Laptop won't arrive by Day 1", "Laptop delivered has an issue.",
     "EUT", "Loaner on Day 1"),
    ("Not confirmed as started", "Not moved to Hired by the end of Day 1.",
     "Hiring manager", "Confirm in Workday"),
    ("Right to work not verified by Day 3", "Right to work verified is overdue.",
     "PEX owner", "Verify now"),
    ("Payroll not ready by Day 5", "Payroll ready is overdue.",
     "PEX owner", "Fix the missing details before the payroll cut-off"),
    ("Background check part 2 not clear by Day 30", "Background check, part 2 is overdue.",
     "PEX owner", "Chase, or waive with manager approval"),
]

DATA_STATUS = [
    ("In a system", "The data is already in Workday or ServiceNow. The report can pull it."),
    ("Partly", "The data exists but needs work: a new field, a mapping or a second source."),
    ("Manual today", "Only in the tracker or in emails today. Needs a field or a form."),
    ("Calculated", "Worked out by the report from other columns."),
]

LATER = [
    "Executive, NTC and internal moves (other tabs of the tracker).",
    "Identity check through Ping, once it's live.",
    "Global mobility beyond the Immigration ready item.",
    "Badge and building access as a Day 1 ready item.",
]

# ------------------------------------------------------------------ people
RECRUITER_FOR = {}
PEX_FOR = {}
COUNTRY = {}
for region, code, country, recruiter, pex in [
    ("Americas", "US", "United States", "Sam Patel", "Maya Chen"),
    ("Americas", "CA", "Canada", "Sam Patel", "Maya Chen"),
    ("Americas", "MX", "Mexico", "Leo Santos", "Maya Chen"),
    ("Americas", "BR", "Brazil", "Leo Santos", "Maya Chen"),
    ("Americas", "CO", "Colombia", "Leo Santos", "Maya Chen"),
    ("EMEA", "UK", "United Kingdom", "Erin Walsh", "Rhys Morgan"),
    ("EMEA", "IE", "Ireland", "Erin Walsh", "Rhys Morgan"),
    ("EMEA", "DE", "Germany", "Erin Walsh", "Rhys Morgan"),
    ("EMEA", "NL", "Netherlands", "Erin Walsh", "Rhys Morgan"),
    ("EMEA", "CH", "Switzerland", "Erin Walsh", "Rhys Morgan"),
    ("EMEA", "DK", "Denmark", "Erin Walsh", "Rhys Morgan"),
    ("EMEA", "SE", "Sweden", "Erin Walsh", "Rhys Morgan"),
    ("EMEA", "FR", "France", "Nadia Haddad", "Clara Neves"),
    ("EMEA", "ES", "Spain", "Nadia Haddad", "Clara Neves"),
    ("EMEA", "PT", "Portugal", "Nadia Haddad", "Clara Neves"),
    ("EMEA", "IT", "Italy", "Nadia Haddad", "Clara Neves"),
    ("EMEA", "PL", "Poland", "Nadia Haddad", "Clara Neves"),
    ("EMEA", "AE", "United Arab Emirates", "Nadia Haddad", "Clara Neves"),
    ("EMEA", "NG", "Nigeria", "Nadia Haddad", "Clara Neves"),
    ("Asia Pacific", "IN", "India", "Kenji Mori", "Dev Kapoor"),
    ("Asia Pacific", "SG", "Singapore", "Kenji Mori", "Dev Kapoor"),
    ("Asia Pacific", "AU", "Australia", "Kenji Mori", "Dev Kapoor"),
    ("Asia Pacific", "JP", "Japan", "Kenji Mori", "Dev Kapoor"),
    ("Asia Pacific", "HK", "Hong Kong", "Kenji Mori", "Dev Kapoor"),
    ("Asia Pacific", "KR", "South Korea", "Kenji Mori", "Dev Kapoor"),
    ("Asia Pacific", "PH", "Philippines", "Kenji Mori", "Dev Kapoor"),
]:
    COUNTRY[country] = (region, code)
    RECRUITER_FOR[country] = recruiter
    PEX_FOR[country] = pex

RECRUITERS = ["Sam Patel", "Leo Santos", "Erin Walsh", "Nadia Haddad", "Kenji Mori"]
PEX_TEAM = ["Maya Chen", "Rhys Morgan", "Clara Neves", "Dev Kapoor"]
MEDICAL_COUNTRIES = {"France", "Poland", "Portugal", "Spain"}
CONTRACT_COUNTRIES = {"Brazil", "Mexico", "Colombia", "Italy", "Portugal"}
SALES_TITLES = {"Account Executive", "Sales Engineer", "Account Director"}

D = date
# name, country, city, job title, hiring manager, start, extras
HIRES = [
    # ---- Monday 21 Dec: the start is 2 working days away
    ("Jordan Reyes", "United States", "Denver, CO", "Senior Financial Analyst", "Priya Anand", D(2026, 12, 21), {}),
    ("Olivia Hart", "United Kingdom", "London", "Account Executive", "Paul Brennan", D(2026, 12, 21), dict(
        ov={"BGC1": dict(p="In progress", d="Waiting on the ID check result from First Advantage."),
            "CONF": dict(p="Not started", d="Waiting on the background check.")},
        comment="BGC part 1 not clear. Escalated Dec 17.")),
    ("Arjun Mehta", "India", "Mumbai", "Network Engineer", "Raj Pillai", D(2026, 12, 21), dict(
        ov={"LAPD": dict(p="In progress", d="Shipped Dec 14. The courier says it arrives today.")})),
    ("Lukas Becker", "Germany", "Frankfurt", "Critical Facilities Engineer", "Stefan Weber", D(2026, 12, 21), dict(
        ov={"LAPD": dict(p="Issue", d="Supplier delay. New date Wed 6 Jan. Loaner booked.")},
        comment="Laptop late. Loaner for Day 1.")),
    # ---- Monday 4 Jan: T-10 is today
    ("Taylor Brooks", "United States", "Ashburn, VA", "Data Center Technician", "Karen Lowe", D(2027, 1, 4), {}),
    ("Camille Durand", "France", "Paris", "Solutions Architect", "Ines Moreau", D(2027, 1, 4), dict(
        ov={"BGC1": dict(p="Needs info", owner="New hire",
                         d="First Advantage needs a past address. Candidate emailed Dec 15."),
            "MED": dict(p="In progress", d="Appointment on Tue 22 Dec.")})),
    ("Noah Tremblay", "Canada", "Toronto", "Project Manager", "Amy Fraser", D(2027, 1, 4), dict(
        imm="In country",
        ov={"IMM": dict(p="In progress", d="Work permit extension filed. Decision expected Dec 23.")})),
    ("Wei Ling Tan", "Singapore", "Singapore", "Financial Analyst", "Ming Zhao", D(2027, 1, 4), dict(
        hm_open=["Buddy", "Day 1 host", "Welcome note"],
        ov={"HMT": dict(p="In progress", d="Buddy not picked yet. Due today.")})),
    ("Marta Kowalczyk", "Poland", "Warsaw", "Procurement Specialist", "Tomasz Zielinski", D(2027, 1, 4), dict(
        ov={"MED": dict(p="Needs info", owner="New hire",
                        d="Candidate to book the medical. Referral sent Dec 14.")})),
    ("Amara Okafor", "United Kingdom", "Manchester", "HR Business Partner", "Sarah Mitchell", D(2027, 1, 4), dict(
        ov={"BGC1": dict(p="In progress", d="With First Advantage."),
            "NHT": dict(p="In progress", d="Profile, tax and banking not done. Due today.")})),
    ("Rafael Costa", "Brazil", "São Paulo", "Sales Engineer", "Carlos Mendes", D(2027, 1, 4), dict(
        ov={"LAPO": dict(p="Not started", owner="New hire",
                         d="New hire hasn't picked a laptop. EUT orders the standard build if not picked today.")})),
    ("Sneha Iyer", "India", "Mumbai", "Data Analyst", "Rohan Shah", D(2027, 1, 4), dict(
        ov={"BGC1": dict(p="Issue", owner="HR and Security",
                         d="Flagged by First Advantage. Do not start until HR and Security decide."),
            "CONF": dict(p="Not started", d="On hold.")},
        comment="BGC flagged. Start on hold.")),
    # ---- Monday 11 Jan
    ("Hannah Vogel", "Germany", "Munich", "Product Manager", "Jonas Berg", D(2027, 1, 11), dict(
        moved_from=D(2027, 1, 4), reason="Notice period with former employer", moved_on=D(2026, 12, 10),
        comment="Start moved from Jan 4.")),
    ("Daan Visser", "Netherlands", "Amsterdam", "Customer Success Manager", "Lisa Andersson", D(2027, 1, 11), {}),
    ("Ethan Cole", "United States", "Dallas, TX", "Construction Manager", "David Cohen", D(2027, 1, 11), dict(
        ov={"LAPO": dict(p="Done", d="Ordered early.")})),
    ("Chloe Nguyen", "Australia", "Sydney", "Marketing Manager", "Peter Hall", D(2027, 1, 11), dict(
        imm="Moving countries",
        ov={"IMM": dict(p="In progress", d="Moving from Singapore. Visa lodged Dec 9. Decision expected Dec 22.")})),
    ("Lucia Romero", "Spain", "Madrid", "Legal Counsel", "Andrea Russo", D(2027, 1, 11), dict(
        ov={"MED": dict(p="In progress", d="Appointment on Mon 28 Dec.")})),
    ("Darren Lim", "Singapore", "Singapore", "IT Support Specialist", "Ming Zhao", D(2027, 1, 11), {}),
    # ---- Monday 18 Jan
    ("Giulia Moretti", "Italy", "Milan", "Account Executive", "Andrea Russo", D(2027, 1, 18), {}),
    ("Marcus Bell", "United States", "Chicago, IL", "Account Director", "Chris Doyle", D(2027, 1, 18), {}),
    ("Haruto Sato", "Japan", "Tokyo", "Network Engineer", "Yuki Ito", D(2027, 1, 18), {}),
    ("Ciara Byrne", "Ireland", "Dublin", "Payroll Specialist", "Paul Brennan", D(2027, 1, 18), dict(emp="Fixed Term")),
    # ---- Monday 25 Jan
    ("João Ferreira", "Portugal", "Lisbon", "Data Center Technician", "Rui Tavares", D(2027, 1, 25), {}),
    ("Valeria Ortiz", "Mexico", "Mexico City", "Financial Analyst", "Carlos Mendes", D(2027, 1, 25), {}),
    ("Kavya Raman", "United States", "San Jose, CA", "Senior Software Engineer", "Helen Park", D(2027, 1, 25), {}),
    # ---- Monday 1 Feb
    ("Hugo Lefèvre", "France", "Marseille", "Critical Facilities Engineer", "Claire Dubois", D(2027, 2, 1), {}),
    ("Isabel Cruz", "Philippines", "Manila", "HR Operations Specialist", "Michelle Tan", D(2027, 2, 1), dict(emp="Intern")),
    # ---- Started Monday 14 Dec (Day 4 today)
    ("Ben Carter", "United States", "Ashburn, VA", "Data Center Technician", "Karen Lowe", D(2026, 12, 14), dict(
        ov={"RTW2": dict(p="In progress", d="I-9 Section 2 not done. Documents not seen yet.")},
        comment="I-9 Section 2 overdue.")),
    ("Sofia Marín", "Spain", "Madrid", "Project Manager", "Andrea Russo", D(2026, 12, 14), dict(
        ov={"HIRED": dict(p="Not started", d="Manager hasn't confirmed Day 1 in Workday."),
            "PAY": dict(p="Not started", d="Waiting on the move to Hired.")})),
    ("Mei Tanaka", "Japan", "Tokyo", "Data Analyst", "Yuki Ito", D(2026, 12, 14), dict(
        ov={"PAY": dict(p="In progress", d="Tax form received. Payroll setting up.")})),
    ("Lars Jensen", "Denmark", "Copenhagen", "Solutions Architect", "Jonas Berg", D(2026, 12, 14), dict(
        ov={"BGC1": dict(p="In progress", owner="HR and Security",
                         d="Started before the check was clear. ID check still open.")},
        comment="Started before BGC part 1 was clear.")),
    # ---- Started Monday 7 Dec
    ("Grace Kim", "South Korea", "Seoul", "Customer Success Manager", "Ming Zhao", D(2026, 12, 7), dict(
        ov={"PAY": dict(p="Needs info", owner="New hire", d="Bank details missing in Workday.")})),
    ("Omar Farouk", "United Arab Emirates", "Dubai", "Sales Engineer", "David Cohen", D(2026, 12, 7), {}),
    ("Emily Shaw", "United Kingdom", "London", "Network Engineer", "Sarah Mitchell", D(2026, 12, 7), dict(
        ov={"LAPD": dict(p="Done", d="Delivered Dec 9, after the start. Loaner until then.",
                         done=D(2026, 12, 9))})),
    ("Mateo Silva", "Colombia", "Bogotá", "IT Support Specialist", "Carlos Mendes", D(2026, 12, 7), dict(
        moved_from=D(2026, 11, 30), reason="Background screening", moved_on=D(2026, 11, 27))),
    # ---- Started Monday 30 Nov
    ("Chidi Eze", "Nigeria", "Lagos", "Critical Facilities Engineer", "Femi Adebayo", D(2026, 11, 30), {}),
    ("Ryan Murphy", "United States", "Denver, CO", "Account Executive", "Priya Anand", D(2026, 11, 30), dict(
        ov={"BGC2": dict(p="Done", d="Waived. Past employer closed. Manager approved Dec 10.", done=D(2026, 12, 10))})),
    ("Nina Keller", "Switzerland", "Zurich", "Financial Analyst", "Stefan Weber", D(2026, 11, 30), {}),
    # ---- Started Monday 23 Nov
    ("Kevin Ng", "Hong Kong", "Hong Kong", "Data Center Technician", "Michelle Tan", D(2026, 11, 23), {}),
    ("Laura Schmidt", "Germany", "Frankfurt", "Procurement Specialist", "Stefan Weber", D(2026, 11, 23), dict(
        ov={"BGC2": dict(p="Done", d="Clear.", done=D(2026, 12, 9))})),
    ("Erik Lindqvist", "Sweden", "Stockholm", "Network Engineer", "Lisa Andersson", D(2026, 11, 23), {}),
    # ---- Started Monday 16 Nov
    ("Leila Benali", "France", "Paris", "Accountant", "Ines Moreau", D(2026, 11, 16), dict(
        ov={"BGC2": dict(p="In progress", d="Past employer not responding.")},
        comment="BGC part 2 overdue. Waiver requested.")),
]

# id, hire, type, item, opened, owner, next step, decision, status, closed
EXCEPTIONS = [
    ("EX-1201", "Olivia Hart", "Start at risk", "BGC1", D(2026, 12, 17), "PEX owner",
     "Chase First Advantage today. If not clear by Fri 12:00, move the start to Mon 4 Jan.",
     "Pending", "Open", None),
    ("EX-1199", "Sneha Iyer", "Background check flagged", "BGC1", D(2026, 12, 15), "HR and Security",
     "Decision meeting Fri 18 Dec. The recruiter has told the candidate the start is on hold.",
     "On hold", "Open", None),
    ("EX-1196", "Lukas Becker", "Laptop won't arrive by Day 1", "LAPD", D(2026, 12, 14), "EUT",
     "Loaner ready at the Frankfurt office for Day 1. New laptop due Wed 6 Jan.",
     "Loaner", "Open", None),
    ("EX-1197", "Lars Jensen", "Started before cleared", "BGC1", D(2026, 12, 14), "HR and Security",
     "Decide: keep working, or pause access until the ID check is clear.",
     "Pending", "Open", None),
    ("EX-1202", "Ben Carter", "Right to work not verified by Day 3", "RTW2", D(2026, 12, 17), "PEX owner",
     "Complete I-9 Section 2 in person today at the Ashburn site.",
     "Pending", "Open", None),
    ("EX-1198", "Sofia Marín", "Not confirmed as started", "HIRED", D(2026, 12, 15), "Hiring manager",
     "Manager to confirm Day 1 in Workday so payroll gets the record.",
     "Pending", "Open", None),
    ("EX-1195", "Grace Kim", "Payroll not ready by Day 5", "PAY", D(2026, 12, 14), "PEX owner",
     "New hire to add bank details in Workday. Payroll cut-off is Fri 18 Dec.",
     "Pending", "Open", None),
    ("EX-1200", "Leila Benali", "Background check part 2 not clear by Day 30", "BGC2", D(2026, 12, 16), "PEX owner",
     "Past employer not responding. Manager asked to approve a waiver.",
     "Waiver requested", "Open", None),
    ("EX-1187", "Emily Shaw", "Laptop won't arrive by Day 1", "LAPD", D(2026, 12, 3), "EUT",
     "Laptop delivered Wed 9 Dec.", "Loaner", "Closed", D(2026, 12, 9)),
    ("EX-1183", "Mateo Silva", "Start at risk", "BGC1", D(2026, 11, 26), "PEX owner",
     "Check not clear in time. Start moved by one week.", "Start moved to Mon 7 Dec", "Closed", D(2026, 11, 27)),
]

# Columns of the "General OB" tab, in today's order (row 3 of the tracker).
TRACKER_COLUMNS = [
    "JR", "Type of employee", "Primary Work Location", "Country", "Region", "Employee Type",
    "Legal Entity", "Job Title", "Candidate Name", "Proposed Hire Date", "Actual Hire Date",
    "Reason for start date change (*Check RSU Grant Date as well)",
    "Date of Audit - Workday & Letter for start date change",
    "Offer Initiation Date", "HRS Associate", "Req Error",
    "Background Check Initiated w/in 48 hrs of Offer",
    "Offer Peer Check (Name of Checker)", "Offer Peer Check Status", "Correction needed",
    "Date Offer Documents Issued", "Referral Bonus", "Workday ID", "Quality Audit owner",
    "Date of Hire Check WD Profile vs. JR", "Correction needed?", "SNOW QA Form #",
    "Audit Month (auto)", "Audit Status (auto)",
    "Contract Agreement sent DATE (LATAM, Italy, Portugal)",
    "Workday / Sharepoint Onboarding Status", "Space Column2",
    "Medical Check Issued/Received", "Day 1 Right to Work / I-9 (HR Associate)",
    "Day 1 Right to Work / I-9 Completed", "New Hire Induction", "Benefits",
    "Guarenteed Commission", "Monday Day 1 - Wage Notice (US)",
    "France register: Resting days, healthcare Mercer & DPAE", "Completed", "Comments",
]
# Notes row (row 2 of the tracker), by column name.
TRACKER_NOTES = {
    "Medical Check Issued/Received": "Spain, Poland, Portugal, France",
    "Day 1 Right to Work / I-9 (HR Associate)": "HR Associate who will complete RTW",
    "Benefits": "NL Pension, Switzerland AK71, Italy health and life insurance",
    "Monday Day 1 - Wage Notice (US)": "US",
    "France register: Resting days, healthcare Mercer & DPAE": "France",
}

# Column inventory: today's columns, what they're for, and the proposal.
# group, purpose, who fills it today, future source, data status, readiness link, who needs it, proposal
COLUMN_INVENTORY = {
    "JR": ("About the hire", "Job requisition. Links every source.", "PEX, from the Workday report",
           "Workday", "In a system", "Join key", "Both", "Keep. Fill from Workday."),
    "Type of employee": ("About the hire", "Which onboarding track (General OB, NTC, Exec).", "PEX",
                         "Workday hire reason, plus a rule", "Partly", "Decides which items apply", "PEX",
                         "Keep. Fill from Workday with a rule."),
    "Primary Work Location": ("About the hire", "Site or office.", "PEX, from the Workday report",
                              "Workday", "In a system", "Laptop delivery site", "Both", "Keep. Fill from Workday."),
    "Country": ("About the hire", "Drives country rules.", "PEX, from the Workday report",
                "Workday", "In a system", "Decides medical, right to work and contract rules", "Both",
                "Keep. Fill from Workday."),
    "Region": ("About the hire", "Region filter. Spelling varies today.", "PEX",
               "Worked out from country", "Calculated", "Filter", "Both", "Keep. One spelling, from country."),
    "Employee Type": ("About the hire", "Regular, fixed term, intern.", "PEX, from the Workday report",
                      "Workday", "In a system", "", "PEX", "Keep. Fill from Workday."),
    "Legal Entity": ("About the hire", "Hiring entity.", "PEX, from the Workday report",
                     "Workday", "In a system", "", "PEX", "Keep. Fill from Workday."),
    "Job Title": ("About the hire", "Role.", "PEX, from the Workday report",
                  "Workday", "In a system", "", "Both", "Keep. Fill from Workday."),
    "Candidate Name": ("About the hire", "Hire's name.", "PEX, from the Workday report",
                       "Workday", "In a system", "", "Both", "Keep. Fill from Workday."),
    "Proposed Hire Date": ("About the hire", "Planned start date.", "PEX, from the Workday report",
                           "Workday", "In a system", "Every due date counts from this", "Both",
                           "Keep. Fill from Workday."),
    "Actual Hire Date": ("About the hire", "Date the hire started.", "PEX",
                         "Workday", "In a system", "Moved to Hired", "Both", "Keep. Fill from Workday."),
    "Reason for start date change (*Check RSU Grant Date as well)": (
        "Start date changes", "Why the start moved.", "PEX, from emails",
        "Workday change reason, or a new field", "Partly", "", "Both",
        "Keep. Check the Workday reasons match PEX's list."),
    "Date of Audit - Workday & Letter for start date change": (
        "Start date changes", "Audit that Workday and the letter match the new date.", "PEX",
        "PEX enters", "Manual today", "", "PEX", "Keep. PEX enters."),
    "Offer Initiation Date": ("Offer and audit", "When the offer started.", "PEX, from the Workday report",
                              "Workday", "In a system", "", "PEX", "Keep. Fill from Workday."),
    "HRS Associate": ("Offer and audit", "PEX person handling the hire.", "PEX",
                      "New owner field", "Manual today", "Shown as PEX owner", "Both",
                      "Keep. Ask: is this the PEX owner?"),
    "Req Error": ("Offer and audit", "Audit finding on the requisition.", "PEX",
                  "PEX enters", "Manual today", "", "PEX", "Keep. PEX enters."),
    "Background Check Initiated w/in 48 hrs of Offer": (
        "Offer and audit", "Compliance: check started in time.", "PEX",
        "First Advantage dates, via Workday", "Partly", "Linked to BGC part 1", "PEX",
        "Keep. Fill from First Advantage dates."),
    "Offer Peer Check (Name of Checker)": ("Offer and audit", "Who checked the offer.", "PEX",
                                           "PEX enters", "Manual today", "", "PEX", "Keep. PEX enters."),
    "Offer Peer Check Status": ("Offer and audit", "Offer check result.", "PEX",
                                "PEX enters", "Manual today", "", "PEX", "Keep. PEX enters."),
    "Correction needed": ("Offer and audit", "What the offer check found.", "PEX",
                          "PEX enters", "Manual today", "", "PEX", "Keep. PEX enters."),
    "Date Offer Documents Issued": ("Offer and audit", "When the offer went out.", "PEX",
                                    "Workday", "In a system", "", "PEX", "Keep. Fill from Workday."),
    "Referral Bonus": ("Offer and audit", "Referral bonus handling.", "PEX",
                       "Workday", "Partly", "", "PEX", "Keep."),
    "Workday ID": ("About the hire", "Worker ID.", "PEX, from the Workday report",
                   "Workday", "In a system", "Second join key", "PEX", "Keep. Fill from Workday."),
    "Quality Audit owner": ("Offer and audit", "Who audits the hire record.", "PEX",
                            "PEX enters", "Manual today", "", "PEX", "Keep. PEX enters."),
    "Date of Hire Check WD Profile vs. JR": ("Offer and audit", "Audit that the profile matches the JR.", "PEX",
                                             "PEX enters", "Manual today", "", "PEX", "Keep. PEX enters."),
    "Correction needed?": ("Offer and audit", "What the hire check found.", "PEX",
                           "PEX enters", "Manual today", "", "PEX", "Keep. PEX enters."),
    "SNOW QA Form #": ("Offer and audit", "QA form in ServiceNow.", "PEX",
                       "ServiceNow", "In a system", "", "PEX", "Keep. Fill from ServiceNow."),
    "Audit Month (auto)": ("Offer and audit", "Month of the audit.", "Formula",
                           "Worked out", "Calculated", "", "PEX", "Keep as a calculated column."),
    "Audit Status (auto)": ("Offer and audit", "Audit done or pending.", "Formula",
                            "Worked out", "Calculated", "", "PEX", "Keep as a calculated column."),
    "Contract Agreement sent DATE (LATAM, Italy, Portugal)": (
        "Country steps", "Contract sent in countries that need one.", "PEX",
        "PEX enters, or the e-signature tool", "Manual today", "Maybe a Cleared to start item", "PEX",
        "Ask PEX: does a signed contract block the start?"),
    "Workday / Sharepoint Onboarding Status": (
        "Onboarding steps", "Whether the new hire finished onboarding tasks.", "PEX",
        "Workday and ServiceNow tasks", "Partly", "Becomes New hire tasks", "Both",
        "Replace with the New hire tasks item."),
    "Space Column2": ("Other", "Empty spacer.", "Nobody", "", "", "", "", "Drop."),
    "Medical Check Issued/Received": (
        "Country steps", "Pre-employment medical.", "PEX, from clinic emails",
        "New field or form", "Manual today", "Becomes Medical check", "Both",
        "Replace with the Medical check item."),
    "Day 1 Right to Work / I-9 (HR Associate)": (
        "Onboarding steps", "Who verifies right to work on Day 1.", "PEX",
        "New owner field", "Manual today", "Owner of Right to work verified", "PEX",
        "Keep as the owner of the item."),
    "Day 1 Right to Work / I-9 Completed": (
        "Onboarding steps", "Right to work verified.", "PEX",
        "Workday I-9 (US), new field elsewhere", "Partly", "Becomes Right to work verified", "Both",
        "Replace with the Right to work verified item."),
    "New Hire Induction": ("Onboarding steps", "Invited to, or attended, induction.", "PEX",
                           "Calendar or learning system", "Manual today", "", "PEX",
                           "Keep. Ask: an After Day 1 item?"),
    "Benefits": ("Country steps", "Country benefits enrolment.", "PEX",
                 "PEX enters", "Manual today", "", "PEX", "Keep. Ask: an After Day 1 item?"),
    "Guarenteed Commission": ("Offer and audit", "Guaranteed commission or RSU.", "PEX",
                              "Workday compensation", "Partly", "", "PEX", "Keep."),
    "Monday Day 1 - Wage Notice (US)": ("Country steps", "US wage notice on Day 1.", "PEX",
                                        "PEX enters", "Manual today", "Maybe a Day 1 ready item (US)", "PEX",
                                        "Ask PEX: a Day 1 item for the US?"),
    "France register: Resting days, healthcare Mercer & DPAE": (
        "Country steps", "French registrations, including the DPAE.", "PEX",
        "PEX enters", "Manual today", "Maybe a Cleared to start item (France)", "PEX",
        "Ask PEX: the DPAE is due before the start. A gate for France?"),
    "Completed": ("Status", "Onboarding finished, or withdrawn.", "PEX",
                  "Worked out from the items", "Calculated", "Replaced by the readiness columns", "Both",
                  "Replace with the readiness columns. Keep Withdrawn as a value."),
    "Comments": ("Status", "Free text.", "PEX", "PEX enters", "Manual today", "", "PEX", "Keep."),
}

NEW_COLUMNS = [
    ("Recruiter", "Who to update. Missing from the General OB tab today.", "Workday", "In a system"),
    ("Hiring manager", "Owner of laptop and manager tasks.", "Workday", "In a system"),
    ("HR case", "ServiceNow onboarding case for the hire.", "ServiceNow", "In a system"),
    ("Cleared to start", "Clear to start, On track, Action required or At risk.", "Report", "Calculated"),
    ("Day 1 ready", "Ready, On track, Action required or At risk.", "Report", "Calculated"),
    ("After Day 1", "Done, On track, Action required or Overdue.", "Report", "Calculated"),
    ("Waiting on", "The most urgent open item.", "Report", "Calculated"),
    ("Next step owner", "Who has to act on it.", "Report", "Calculated"),
    ("Next step due", "When it's due.", "Report", "Calculated"),
    ("Open exceptions", "Number of open exceptions.", "Report", "Calculated"),
    ("One column per item", "The status of each of the 13 items.", "Workday, ServiceNow, First Advantage, PEX",
     "Partly"),
]

# for, question, why it matters, what the mockup assumes
QUESTIONS = [
    ("PEX team", "Which checks must be clear before someone can start? Does it change by country?",
     "This is the Cleared to start list.", "BGC part 1, right to work (hire's part), immigration, medical where needed, PEX confirms."),
    ("PEX team", "Is the medical check before the start, or in Week 1? Which countries?",
     "Decides whether it blocks the start.", "Before the start, in France, Poland, Portugal and Spain."),
    ("PEX team", "In which countries must right to work be checked before Day 1 (for example the UK)?",
     "Those countries need it in Cleared to start.", "Hire's part before the start. Verification by Day 3."),
    ("PEX team", "What does payroll ready mean, and who confirms it?",
     "No definition yet, so it can't be measured.", "Bank, tax and pay details complete by Day 5. PEX confirms."),
    ("PEX team", "Who confirms Cleared to start, and when?",
     "Today nothing in Workday says a hire is cleared.", "The PEX owner, at T-2."),
    ("PEX team", "Is the HRS Associate the PEX owner for the hire?",
     "The report names one owner per hire.", "Yes."),
    ("PEX team", "Contract (LATAM, Italy, Portugal), DPAE (France), wage notice (US): gates or Day 1 items?",
     "These are country steps in today's tracker.", "Not included yet."),
    ("PEX team", "Do the four status labels work? Clear to start, On track, Action required, At risk.",
     "Everyone reads the same words.", "Yes."),
    ("PEX team", "Remind 2 working days before the due date, escalate 1 working day after. Right?",
     "Sets when Needs action and exceptions start.", "Yes."),
    ("ServiceNow and equipment", "Which fields show laptop ordered, shipped and delivered for a new hire?",
     "Laptop ordered and Laptop delivered come from these.", "Request item stages and catalog tasks."),
    ("ServiceNow and equipment", "Can we get an expected delivery date from courier tracking?",
     "Spots a late laptop before Day 1.", "Yes, as a date field."),
    ("ServiceNow and equipment", "Is the new hire's laptop choice task live for all general hires?",
     "Decides who owns Laptop ordered before T-10.", "Yes."),
    ("ServiceNow and equipment", "How are auto-orders by EUT marked?",
     "Shows when the standard build was ordered for the hire.", "A flag on the request."),
    ("Project lead", "Which First Advantage fields reach Workday: part 1, part 2, flagged?",
     "BGC part 1 and part 2 come from these.", "Status and date for each part."),
    ("Project lead", "What should recruiters see when a check is flagged?",
     "Sensitive. Recruiters still need to know the start is on hold.", "\"On hold. PEX will contact you.\" No details."),
    ("Project lead", "Who can approve, delay or block a start?",
     "The exceptions need named decision makers.", "PEX owner for delays. HR and Security for flagged checks."),
    ("Project lead", "Where will the report live, and who gets access?",
     "Decides the build and the security set-up.", "Power BI, PEX and recruiters first."),
    ("Project lead", "Should Day 1 ready include badge and building access?",
     "Not in the tracker today.", "Not yet."),
    ("Global mobility", "Do these stages work: Not needed, In progress, Ready, Not ready?",
     "Immigration ready needs one status per hire.", "Yes."),
    ("Global mobility", "Where is immigration status tracked today? Can it feed the report?",
     "Today it's manual.", "A shared list the report can read."),
    ("Global mobility", "Ready by T-3 in country and T-10 when moving countries. Right?",
     "Sets the due dates.", "Yes."),
    ("Power BI developers", "Which ID joins Workday, ServiceNow and First Advantage: JR, Workday ID or HR case?",
     "Every item hangs off one key.", "JR, with Workday ID as a backup."),
    ("Power BI developers", "How often can each source refresh?",
     "Sets how fresh the report is.", "Every morning, before 9am in each hub."),
    ("Power BI developers", "Where do PEX's manual updates live? (SharePoint list, Dataverse)",
     "Medical, Start confirmed and Payroll ready are manual today.", "A SharePoint list."),
    ("Power BI developers", "Can recruiters see only their own hires (row-level security)?",
     "Recruiters must not see other hires.", "Yes."),
    ("Power BI developers", "Can we use each country's holiday calendar for working days?",
     "Due dates count working days.", "Yes. The mockup uses Dec 25 and Jan 1 only."),
]
