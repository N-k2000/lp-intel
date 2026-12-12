"""Generate a realistic but entirely SYNTHETIC dataset.

Every LP, person, manager and fund here is fictional. A handful of data-quality
problems (missing emails, stale contacts, impossible allocation figures,
duplicates) are planted on purpose so the Data Quality page has something to find.

Run:  python -m lpintel.seed
"""

import random
from datetime import date, timedelta

from . import db
from .ddq_library import FIRM, SC_FUND, library_rows

OUR_FIRM = "Northbridge Partners"   # the fictional firm whose IR team uses this tool
TODAY = date(2026, 12, 10)

FUNDS = [
    # name, strategy, vintage, target $M, status
    ("Northbridge Buyout Fund VIII", "Buyout", 2026, 4500, "Fundraising"),
    ("Northbridge Credit Opportunities III", "Private Credit", 2026, 2500, "Fundraising"),
    ("Northbridge Tech Growth II", "Growth Equity", 2027, 2500, "Pre-marketing"),
    ("Northbridge Life Sciences IV", "Life Sciences", 2025, 1200, "Closed"),
    # Fictional fund the DDQ library was first written for (fund_id 5). Only used by the DDQ Assistant;
    # appended last so the random data generated for funds 1-3 is unchanged.
    (SC_FUND["name"], SC_FUND["strategy"], SC_FUND["vintage"], SC_FUND["target_musd"], SC_FUND["status"]),
]

LP_TYPES = {
    "Public Pension":   dict(aum=(8_000, 300_000), pe=(8, 16),  w=10),
    "Endowment":        dict(aum=(1_000, 50_000),  pe=(15, 30), w=6),
    "Foundation":       dict(aum=(500, 15_000),    pe=(12, 25), w=4),
    "Sovereign Wealth": dict(aum=(50_000, 900_000), pe=(6, 15), w=3),
    "Insurance":        dict(aum=(20_000, 400_000), pe=(3, 8),  w=4),
    "Family Office":    dict(aum=(300, 8_000),     pe=(15, 35), w=5),
    "Fund of Funds":    dict(aum=(2_000, 60_000),  pe=(60, 95), w=3),
}

REGIONS = {
    "North America": ["Boston", "New York", "Sacramento", "Austin", "Chicago", "Toronto", "Denver"],
    "Europe": ["London", "Zurich", "Amsterdam", "Stockholm", "Paris"],
    "Asia-Pacific": ["Singapore", "Tokyo", "Sydney", "Seoul", "Hong Kong"],
    "Middle East": ["Abu Dhabi", "Doha", "Riyadh"],
}

NAME_A = ["Harborview", "Granite State", "Lakeshore", "Silver Creek", "Meridian", "Bluewater",
          "Cedar Ridge", "Pinecrest", "Redwood Valley", "Ironwood", "Westbrook", "Summit County",
          "Oakhaven", "Riverside", "Northgate", "Clearwater", "Highland", "Stonebridge",
          "Maple Hill", "Coastal Plains", "Evergreen", "Falcon Point", "Golden Prairie", "Kestrel"]
NAME_B = {
    "Public Pension": ["Teachers' Retirement System", "Employees' Retirement System", "Municipal Pension Plan"],
    "Endowment": ["University Endowment", "College Investment Office"],
    "Foundation": ["Foundation", "Health Foundation"],
    "Sovereign Wealth": ["Investment Authority", "Sovereign Fund"],
    "Insurance": ["Mutual Insurance", "Life & Annuity"],
    "Family Office": ["Family Office", "Family Capital"],
    "Fund of Funds": ["Private Markets Partners", "Multi-Manager Fund"],
}
OTHER_MANAGERS = ["Alderwood Capital", "Brightline Equity", "Copperfield Partners", "Driftwood Credit",
                  "Elmstone Growth", "Foxglove Ventures", "Glenmoor Capital", "Hollis Street Partners"]
STRATEGIES = ["Buyout", "Private Credit", "Growth Equity", "Life Sciences", "Venture", "Real Estate"]
CONSULTANTS = ["Atlas Advisory", "Beacon Consulting Group", "Crestline Investment Consulting", None, None]
FIRST = ["Maria", "James", "Priya", "Daniel", "Sofia", "Kenji", "Aisha", "Thomas", "Elena", "Omar",
         "Grace", "Lucas", "Hannah", "Rahul", "Chloe", "Mateo", "Nadia", "Ethan", "Leah", "Samuel"]
LAST = ["Alvarez", "Brennan", "Chen", "Dubois", "Eriksen", "Fischer", "Gupta", "Haddad", "Ito",
        "Johansson", "Kowalski", "Lambert", "Moreau", "Nakamura", "Okafor", "Patel", "Quinn", "Rossi"]
TITLES = ["Chief Investment Officer", "Head of Private Markets", "Senior Portfolio Manager",
          "Investment Director, Private Equity", "Investment Analyst", "Managing Director"]
COVERAGE = ["A. Whitfield", "B. Morgan", "C. Delgado", "D. Shah"]
STAGES_ORDER = ["Prospect", "Intro Meeting", "Due Diligence", "Soft Circle", "Committed", "Declined"]
NOTES = [
    "Discussed fund strategy and team. LP is re-underwriting its buyout manager roster this year.",
    "LP flagged the denominator effect; pacing is tight until public markets recover.",
    "Strong interest in private credit; asked for loss-ratio history and the DDQ.",
    "Investment committee meets quarterly. Consultant must sign off before any new commitment.",
    "Asked about co-investment rights and fee breaks for early closers.",
    "Relationship cooling; LP consolidating to fewer GPs with larger tickets.",
    "Requested track-record attribution by sector and a reference call with a portfolio CEO.",
]


def _d(days_ago: int) -> str:
    return (TODAY - timedelta(days=days_ago)).isoformat()


def generate(rng: random.Random):
    lps, contacts, commitments, pipeline, meetings = [], [], [], [], []
    used = set()
    types = [t for t, cfg in LP_TYPES.items() for _ in range(cfg["w"])]

    lp_id = 0
    while len(lps) < 40:
        lp_type = rng.choice(types)
        name = f"{rng.choice(NAME_A)} {rng.choice(NAME_B[lp_type])}"
        if name in used:
            continue
        used.add(name)
        lp_id += 1
        cfg = LP_TYPES[lp_type]
        region = rng.choices(list(REGIONS), weights=[6, 2, 2, 1])[0]
        aum = round(rng.uniform(*cfg["aum"]), -1)
        target = round(rng.uniform(*cfg["pe"]), 1)
        actual = round(max(0.5, target + rng.uniform(-5, 4)), 1)
        lps.append(dict(lp_id=lp_id, name=name, lp_type=lp_type, region=region,
                        hq_city=rng.choice(REGIONS[region]), aum_musd=aum,
                        pe_target_pct=target, pe_actual_pct=actual,
                        consultant=rng.choice(CONSULTANTS),
                        last_updated=_d(rng.randint(5, 500))))

        # contacts
        for _ in range(rng.randint(1, 4)):
            first, last = rng.choice(FIRST), rng.choice(LAST)
            domain = name.lower().replace("'", "").replace("&", "and").split()[0] + ".example.org"
            contacts.append(dict(lp_id=lp_id, name=f"{first} {last}", title=rng.choice(TITLES),
                                 email=f"{first[0].lower()}{last.lower()}@{domain}",
                                 phone=f"+1-555-{rng.randint(100, 999)}-{rng.randint(1000, 9999)}",
                                 last_verified=_d(rng.randint(10, 700))))

        # commitment history: typical ticket scales with AUM * PE target
        ticket = max(10, aum * target / 100 * rng.uniform(0.01, 0.04))
        for _ in range(rng.randint(2, 7)):
            strat = rng.choice(STRATEGIES)
            mgr = OUR_FIRM if rng.random() < 0.25 else rng.choice(OTHER_MANAGERS)
            vint = rng.randint(2016, 2025)
            roman = rng.choice(["IV", "V", "VI", "VII", "II", "III"])
            commitments.append(dict(lp_id=lp_id, manager=mgr, fund_name=f"{mgr.split()[0]} {strat} Fund {roman}",
                                    strategy=strat, vintage=vint,
                                    amount_musd=round(ticket * rng.uniform(0.6, 1.4), 1)))

        # pipeline for funds currently being raised
        for fund_id in (1, 2, 3):
            if rng.random() < 0.45:
                stage = rng.choices(STAGES_ORDER, weights=[5, 4, 3, 2, 2, 1])[0]
                prob = {"Prospect": 0.1, "Intro Meeting": 0.2, "Due Diligence": 0.4,
                        "Soft Circle": 0.75, "Committed": 1.0, "Declined": 0.0}[stage]
                pipeline.append(dict(lp_id=lp_id, fund_id=fund_id, stage=stage,
                                     expected_musd=round(ticket * rng.uniform(0.7, 1.5), -0),
                                     probability=prob, owner=rng.choice(COVERAGE),
                                     next_step=rng.choice(["Send DDQ", "Schedule IC presentation",
                                                           "Follow up on fee terms", "Intro call",
                                                           "Site visit", "Await consultant memo", ""]),
                                     updated=_d(rng.randint(1, 200))))

        for _ in range(rng.randint(0, 3)):
            meetings.append(dict(lp_id=lp_id, date=_d(rng.randint(3, 400)),
                                 attendees=f"{rng.choice(COVERAGE)}; {contacts[-1]['name']}",
                                 notes=rng.choice(NOTES)))

    # ---- plant data-quality issues on purpose ----
    contacts[2]["email"] = None                                   # missing email
    contacts[7]["email"] = "not-an-email"                         # malformed email
    contacts[11]["title"] = None                                  # missing title
    contacts.append(dict(contacts[4]))                            # exact duplicate contact
    lps[5]["pe_actual_pct"] = None                                # missing allocation
    lps[9]["pe_target_pct"] = 140.0                               # impossible percentage
    lps[13]["aum_musd"] = None                                    # missing AUM
    if pipeline:
        pipeline[0]["expected_musd"] = None                       # pipeline row missing size
        pipeline[-1]["owner"] = None                              # unowned pipeline row

    return lps, contacts, commitments, pipeline, meetings


def seed(conn=None, rng_seed: int = 7) -> None:
    conn = conn or db.connect()
    for t in reversed(db.TABLES):
        conn.execute(f"DELETE FROM {t}")
    rng = random.Random(rng_seed)
    lps, contacts, commitments, pipeline, meetings = generate(rng)

    conn.executemany(
        "INSERT INTO funds (fund_id, name, strategy, vintage, target_musd, status) VALUES (?,?,?,?,?,?)",
        [(i + 1, *f) for i, f in enumerate(FUNDS)])

    def insert(table, rows):
        if not rows:
            return
        cols = list(rows[0].keys())
        conn.executemany(
            f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
            [tuple(r[c] for c in cols) for r in rows])

    insert("lps", lps)
    insert("contacts", contacts)
    insert("commitments", commitments)
    insert("pipeline", pipeline)
    insert("meetings", meetings)
    conn.commit()
    seed_ddq(conn)


def _ddq_records(conn) -> list[tuple]:
    """Library rows with fund names resolved to this database's fund_ids (as text)."""
    db.ensure_fund(conn, SC_FUND)
    fund_ids = dict(conn.execute("SELECT name, fund_id FROM funds").fetchall())
    missing = {r["scope_fund"] for r in library_rows() if r["scope_fund"]} - set(fund_ids)
    if missing:
        raise ValueError(f"DDQ library refers to funds not in the funds table: {sorted(missing)}")
    return [(r["answer_id"], FIRM if r["scope_fund"] is None else str(fund_ids[r["scope_fund"]]),
             r["category"], r["question"], r["answer"], r["owner"], _d(r["reviewed_days_ago"]))
            for r in library_rows()]


_DDQ_INSERT = ("INSERT {verb} INTO ddq_answers (answer_id, scope, category, question, answer, owner,"
               " last_reviewed) VALUES (?,?,?,?,?,?,?)")


def seed_ddq(conn=None) -> None:
    """(Re)load the full fictional DDQ answer library, replacing whatever is there."""
    conn = conn or db.connect()
    conn.execute("DELETE FROM ddq_answers")
    conn.executemany(_DDQ_INSERT.format(verb=""), _ddq_records(conn))
    conn.commit()


def ensure_ddq(conn) -> int:
    """Add library answers that are missing (by answer_id) without touching existing ones.

    Used to upgrade databases created by older versions of the app. Returns rows added.
    """
    before = conn.execute("SELECT COUNT(*) FROM ddq_answers").fetchone()[0]
    conn.executemany(_DDQ_INSERT.format(verb="OR IGNORE"), _ddq_records(conn))
    conn.commit()
    return conn.execute("SELECT COUNT(*) FROM ddq_answers").fetchone()[0] - before

if __name__ == "__main__":
    seed()
    print(f"Seeded synthetic data into {db.db_path()}")
