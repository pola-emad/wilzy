#!/usr/bin/env python3
"""
Case 3 data: Learn and Ask Wilzy events (SYNTHETIC, not real Wilzy data).

Needs generate_wilzy_data.py in the same folder. Importing it re-creates the case 1 data
identically (same seed) and overwrites case 1's two output files with identical content.

Run:   python generate_learn_events.py
Makes: wilzy_gold_seed_learn.sql  -> run in SSMS AFTER wilzy_gold_seed.sql (adds gold.fact_learn_events)
       answer_key_learn.md        -> expected results (12 planted users + totals)
"""
import random
import statistics
from collections import defaultdict
from datetime import timedelta

# Import the case 1 module quietly, inside a temp folder, so your case 1 files are not overwritten.
import contextlib
import importlib.util
import io
import os
import sys
import tempfile

_cwd = os.getcwd()
os.chdir(tempfile.mkdtemp())
with contextlib.redirect_stdout(io.StringIO()):
    _module_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generate_wilzy_data.py")
    _spec = importlib.util.spec_from_file_location("generate_wilzy_data", _module_path)
    g = importlib.util.module_from_spec(_spec)
    sys.modules["generate_wilzy_data"] = g
    _spec.loader.exec_module(g)
os.chdir(_cwd)

SEED2 = 20261206
rng = random.Random(SEED2)
SNAP = g.SNAPSHOT
T = g.T
LEARN_TYPES = ("article_view", "video_view")

events = []  # (user_id, event_type, content_id, ts)


def content_id(etype):
    if etype == "article_view":
        return "ART-%02d" % rng.randint(1, 40)
    if etype == "video_view":
        return "VID-%02d" % rng.randint(1, 15)
    return "ASK-%05d" % rng.randint(1, 99999)


def add(uid, etype, ts):
    events.append((uid, etype, content_id(etype), ts))


# ----------------------------------------------------------------------------
# Planted events for the 12 hand-made users (same people as case 1). UTC.
# ----------------------------------------------------------------------------
PLANTED = {
    # Sara: 3 Learn events + 1 Ask before funding (Nov 4 10:00), 2 articles after
    1: [("article_view", "2026-11-03 09:00:00"), ("article_view", "2026-11-03 09:20:00"),
        ("video_view", "2026-11-04 08:00:00"), ("ask_wilzy_query", "2026-11-04 09:30:00"),
        ("article_view", "2026-11-06 10:00:00"), ("article_view", "2026-11-06 10:05:00")],
    # Omar: never funded, 2 events (tests the rule for unfunded users)
    2: [("article_view", "2026-11-06 10:00:00"), ("article_view", "2026-11-06 10:10:00")],
    # Mona: only deposit FAILED (Nov 7 10:00), so never funded; 1 event before it, 1 after
    3: [("article_view", "2026-11-06 12:30:00"), ("article_view", "2026-11-08 09:00:00")],
    # Hassan: only deposit REVERSED (Nov 8 10:00), so never funded
    4: [("video_view", "2026-11-07 12:00:00"), ("ask_wilzy_query", "2026-11-09 09:00:00")],
    # Nada: failed deposit Nov 9 10:00, first success Nov 10 10:00
    5: [("article_view", "2026-11-09 12:00:00"), ("article_view", "2026-11-10 12:00:00")],
    # Karim: funded Nov 30 23:30:00 UTC. One event 1 minute before, one at the exact same second
    6: [("article_view", "2026-11-30 23:29:00"), ("ask_wilzy_query", "2026-11-30 23:30:00")],
    # Laila: funded, no events at all
    # Youssef: funded Nov 12 10:00; one event before, one after
    8: [("video_view", "2026-11-11 15:00:00"), ("ask_wilzy_query", "2026-11-14 10:00:00")],
    # Dina: funded Nov 13 10:00; only Ask Wilzy queries before funding
    9: [("ask_wilzy_query", "2026-11-12 20:00:00"), ("ask_wilzy_query", "2026-11-12 20:10:00")],
    # Tarek: funded Nov 14 10:00; 5 article views before
    10: [("article_view", "2026-11-13 %02d:00:00" % h) for h in (11, 12, 13, 14, 15)],
    # Rana: approved, never deposited, 1 event
    11: [("video_view", "2026-11-16 09:00:00")],
}
# Ali: power user, 40 article views every 30 minutes before funding (Nov 16 10:00)
t0 = T("2026-11-15 12:00:00")
PLANTED[12] = [("article_view", (t0 + timedelta(minutes=30 * i)).strftime("%Y-%m-%d %H:%M:%S")) for i in range(40)]

for uid, evs in PLANTED.items():
    for etype, ts in evs:
        add(uid, etype, T(ts))

# ----------------------------------------------------------------------------
# Random users
#  - funded users are more likely to have any activity (engaged people do everything more)
#  - for funded users 60% of events happen before first funding, 40% after
#  - 1.5% are power users with 30 to 60 events
# ----------------------------------------------------------------------------
for uid, signup, _channel in g.users:
    if uid < 101:
        continue
    ff = g.P[uid]["first_ok"]
    if rng.random() >= (0.60 if ff else 0.30):
        continue
    n = 1 + int(rng.expovariate(1 / 2.5))
    if rng.random() < 0.015:
        n = rng.randint(30, 60)
    n = min(n, 60)
    for _ in range(n):
        if ff:
            before_ok = (ff - signup) > timedelta(minutes=3)
            if before_ok and rng.random() < 0.60:
                start, end = signup, ff - timedelta(minutes=1)
            else:
                start, end = ff + timedelta(minutes=1), SNAP - timedelta(minutes=1)
        else:
            start, end = signup, SNAP - timedelta(minutes=1)
        span = max(1, int((end - start).total_seconds()))
        ts = start + timedelta(seconds=rng.randint(0, span))
        etype = rng.choices(["article_view", "video_view", "ask_wilzy_query"], [0.55, 0.30, 0.15])[0]
        add(uid, etype, ts)

events.sort(key=lambda e: (e[3], e[0]))
rows = [(i + 1, uid, et, cid, ts) for i, (uid, et, cid, ts) in enumerate(events)]

# ----------------------------------------------------------------------------
# SQL file
# ----------------------------------------------------------------------------
DDL = """
-- SYNTHETIC DATA. Not real Wilzy data. Run wilzy_gold_seed.sql first.
-- All timestamps are UTC.
USE wilzy_case;
GO
DROP TABLE IF EXISTS gold.fact_learn_events;
GO
CREATE TABLE gold.fact_learn_events (    -- grain: one row per Learn or Ask Wilzy event
  event_id     INT          NOT NULL PRIMARY KEY,
  user_id      INT          NOT NULL,
  event_type   VARCHAR(20)  NOT NULL,    -- article_view | video_view | ask_wilzy_query
  content_id   VARCHAR(20)  NOT NULL,
  event_ts_utc DATETIME2(0) NOT NULL
);
GO
"""
body = g.insert_batches("gold.fact_learn_events", ["event_id", "user_id", "event_type", "content_id", "event_ts_utc"], rows)
with open("wilzy_gold_seed_learn.sql", "w", encoding="utf-8") as f:
    f.write(DDL + body + "\nGO\nSELECT COUNT(*) AS fact_learn_events FROM gold.fact_learn_events;\n")

# ----------------------------------------------------------------------------
# Answer key
# ----------------------------------------------------------------------------
by_user = defaultdict(list)
for _id, uid, et, _cid, ts in rows:
    by_user[uid].append((ts, et))

names = {u: g.GOLDEN[u][0] for u in g.GOLDEN}
res = {}
for uid, _s, _c in g.users:
    ev = sorted(by_user[uid])
    ff = g.P[uid]["first_ok"]
    before = [e for e in ev if ff is None or e[0] < ff]
    first_act = before[0][0] if before else None
    res[uid] = {
        "n_all": len(ev),
        "learn": sum(1 for _t, ty in before if ty in LEARN_TYPES),
        "ask": sum(1 for _t, ty in before if ty == "ask_wilzy_query"),
        "used": 1 if before else 0,
        "used_alt": 1 if (before and ff) else 0,   # alternative rule: unfunded users get 0
        "first": first_act,
        "funded": 1 if ff else 0,
        "hours": round((ff - first_act).total_seconds() / 3600, 1) if (ff and first_act) else None,
    }

n_users = len(g.users)
n_funded = sum(r["funded"] for r in res.values())


def rate_table(used_key, population):
    out = []
    for flag, label in ((1, "with activity before funding"), (0, "without")):
        grp = [u for u in population if res[u][used_key] == flag]
        f = sum(res[u]["funded"] for u in grp)
        out.append([label, len(grp), f, f"{100 * f / len(grp):.1f}%" if grp else "-"])
    return out


all_users = [u for u, _s, _c in g.users]
approved = [u for u in all_users if g.P[u]["kyc_ok"]]
hrs = [r["hours"] for r in res.values() if r["hours"] is not None]

naive_join_rows = sum(res[u]["n_all"] * g.P[u]["dep_ok_n"] for u in all_users)
naive_any_event_funded = sum(1 for u in all_users if res[u]["funded"] and res[u]["n_all"] > 0)

L = []
A = L.append
A("# Answer key: Learn and Ask Wilzy (synthetic data)\n")
A("Snapshot 2026-12-05 00:00 UTC. 'Activity' = any event type (article_view, video_view, ask_wilzy_query).")
A("`learn` = article_view + video_view only. `ask` = ask_wilzy_query only. Only events strictly before the first successful deposit count.")
A("Rule for users who never funded (your call, both versions shown): **recommended** = all their events count; **alternative** = flag is 0.\n")
A(f"Rows in fact_learn_events: **{len(rows)}**. Users with at least one event: **{sum(1 for u in all_users if res[u]['n_all'] > 0)}**.\n")

A("## 1. The 12 planted users\n")
gr = []
for u in sorted(g.GOLDEN):
    r = res[u]
    gr.append([u, names[u], r["n_all"], r["learn"], r["ask"], r["funded"], r["used"], r["used_alt"],
               g.fmt(r["first"]), r["hours"] if r["hours"] is not None else "NULL"])
A(g.md_table(["id", "name", "events_total", "learn_before", "ask_before", "is_funded", "used (recommended)",
              "used (alternative)", "first_activity_utc", "hours_to_fund"], gr))
A("""
What each planted user tests:
- Sara: events before and after funding, three event types
- Omar: never funded (rule for unfunded users)
- Mona: failed deposit is not funding, so events before AND after it count
- Hassan: reversed deposit is not funding
- Nada: failed first, success second, so only the event between them counts
- Karim: event at the exact same second as funding does not count (strictly before)
- Laila: no events, row must still exist
- Youssef: one event before, one after
- Dina: only Ask Wilzy before funding, so learn_before = 0 but used = 1
- Tarek: 5 events, must still be one row
- Rana: approved, never deposited
- Ali: 40 events, must still be one row, and his counts should not distort medians
""")

A("## 2. Totals\n")
A(g.md_table(["metric", "value"], [
    ["rows in user_learn_exposure (must equal dim_users)", n_users],
    ["funded users", n_funded],
    ["users with activity before funding (recommended rule)", sum(r["used"] for r in res.values())],
    ["users with activity before funding (alternative rule)", sum(r["used_alt"] for r in res.values())],
    ["median hours, first activity to first deposit", round(statistics.median(hrs), 1)],
    ["mean hours, first activity to first deposit", round(statistics.mean(hrs), 1)],
]))

A("\n\n## 3. Funding rate with vs without activity (all users, recommended rule)\n")
A(g.md_table(["group", "users", "funded", "funding rate"], rate_table("used", all_users)))
A("\n\nSame, alternative rule:\n")
A(g.md_table(["group", "users", "funded", "funding rate"], rate_table("used_alt", all_users)))
A("\n\n## 4. Fairer comparison: only users who passed KYC (recommended rule)\n")
A(g.md_table(["group", "users", "funded", "funding rate"], rate_table("used", approved)))

A("\n\n## 5. What naive approaches return\n")
A(g.md_table(["method", "result", "what it gets wrong"], [
    ["COUNT(*) of users JOIN events JOIN successful deposits", naive_join_rows, "fan-out: events x deposits per user"],
    ["Funded users with any event ever (no timing)", naive_any_event_funded, "counts events after funding"],
    ["**Correct (recommended rule): funded users with activity before funding**",
     f"**{sum(1 for r in res.values() if r['funded'] and r['used'])}**", "-"],
]))
A("\n\n## 6. Assumptions in the data\n")
A("- Funded users are more likely to have any activity (60% vs 30%), and 60% of a funded user's events happen before first funding.")
A("- 1.5% of other users are power users with 30 to 60 events.")
A("- Event times are UTC. Planted users reuse the case 1 people and their deposit times.")
with open("answer_key_learn.md", "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

print("learn events", len(rows), "| users with events", sum(1 for u in all_users if res[u]["n_all"] > 0),
      "| used", sum(r["used"] for r in res.values()), "| funded&used",
      sum(1 for r in res.values() if r["funded"] and r["used"]))