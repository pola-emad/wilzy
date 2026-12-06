#!/usr/bin/env python3
"""
Wilzy synthetic Gold layer generator (SQL Server / T-SQL output).

SYNTHETIC DATA. Not real Wilzy data. Table design, fee rates and funnel rates are assumptions.

Run:   python generate_wilzy_data.py
Makes: wilzy_gold_seed.sql  -> open in SSMS and run (creates DB wilzy_case, schema gold, 5 tables, inserts)
       answer_key.md        -> expected results (12 hand-made users + totals for all users)
"""
import math
import random
import statistics
from collections import defaultdict
from datetime import datetime, timedelta

# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------
SEED = 20261205
N_RANDOM = 2000
FIRST_RANDOM_ID = 101                              # ids 1..12 are the hand-made users
SNAPSHOT = datetime(2026, 12, 5, 0, 0, 0)          # data is "as of" this UTC moment
CAIRO_OFFSET = timedelta(hours=2)                  # Egypt is UTC+2 in Nov/Dec (no DST)
SIGNUP_START = datetime(2026, 11, 1)
FUND_FEE_CUTOFF = datetime(2026, 11, 25)           # fund subs before this get a fee in the Nov billing run
FUND_FEE_RUN = datetime(2026, 11, 30, 20, 0, 0)    # monthly management-fee billing run (UTC)

rng = random.Random(SEED)

# ----------------------------------------------------------------------------
# In-memory tables (tuples) + id counters
# ----------------------------------------------------------------------------
users, kyc, deposits, orders, fees = [], [], [], [], []
_ids = defaultdict(int)


def nid(kind):
    _ids[kind] += 1
    return _ids[kind]


def T(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")


def brokerage_fee(value):
    return round(max(5.0, value * 0.002), 2)       # illustrative: 0.2%, minimum 5 EGP


def add_kyc(uid, attempt_no, status, t):
    kyc.append((nid("kyc"), uid, attempt_no, status, t))


def add_dep(uid, amount, status, t):
    deposits.append((nid("dep"), uid, float(amount), status, t))


def add_order(uid, order_type, status, t, value):
    oid = nid("ord")
    orders.append((oid, uid, order_type, status, t, float(value)))
    return oid


def add_fee(uid, order_id, fee_type, amount, t):
    fees.append((nid("fee"), uid, order_id, fee_type, float(amount), t))


# ----------------------------------------------------------------------------
# 12 hand-made users (the answer key). Every timestamp is UTC.
# ----------------------------------------------------------------------------
GOLDEN = {}


def gold_user(uid, name, story, signup, channel):
    GOLDEN[uid] = (name, story)
    users.append((uid, T(signup), channel))


# 1 Sara: fan-out
gold_user(1, "Sara", "KYC rejected twice, approved on 3rd try; 2 successful deposits; 1 executed stock buy + fee",
          "2026-11-03 08:00:00", "paid_social")
add_kyc(1, 1, "rejected", T("2026-11-03 08:20:00"))
add_kyc(1, 2, "rejected", T("2026-11-03 12:00:00"))
add_kyc(1, 3, "approved", T("2026-11-04 09:00:00"))
add_dep(1, 3000, "success", T("2026-11-04 10:00:00"))
add_dep(1, 2000, "success", T("2026-11-09 11:00:00"))
o = add_order(1, "equity_buy", "executed", T("2026-11-05 09:30:00"), 2500)
add_fee(1, o, "brokerage", brokerage_fee(2500), T("2026-11-05 09:31:00"))

# 2 Omar: drop before KYC
gold_user(2, "Omar", "Signed up, never started KYC", "2026-11-05 10:00:00", "organic")

# 3 Mona: failed deposit
gold_user(3, "Mona", "KYC approved; only deposit FAILED", "2026-11-06 09:00:00", "organic")
add_kyc(3, 1, "approved", T("2026-11-06 12:00:00"))
add_dep(3, 1000, "failed", T("2026-11-07 10:00:00"))

# 4 Hassan: reversed deposit
gold_user(4, "Hassan", "KYC approved; only deposit was REVERSED (bank took it back)", "2026-11-07 09:00:00", "referral")
add_kyc(4, 1, "approved", T("2026-11-07 11:00:00"))
add_dep(4, 5000, "reversed", T("2026-11-08 10:00:00"))

# 5 Nada: first valid deposit is the 2nd one
gold_user(5, "Nada", "First deposit failed, retried next day and succeeded", "2026-11-08 09:00:00", "influencer")
add_kyc(5, 1, "approved", T("2026-11-08 10:00:00"))
add_dep(5, 2000, "failed", T("2026-11-09 10:00:00"))
add_dep(5, 2000, "success", T("2026-11-10 10:00:00"))

# 6 Karim: timezone / month boundary
gold_user(6, "Karim", "Deposit at 23:30 UTC on Nov 30 (= Dec 1, 01:30 in Cairo)", "2026-11-29 20:00:00", "paid_social")
add_kyc(6, 1, "approved", T("2026-11-30 10:00:00"))
add_dep(6, 4000, "success", T("2026-11-30 23:30:00"))

# 7 Laila: Growth yes, Product no
gold_user(7, "Laila", "Funded, never placed an order", "2026-11-10 09:00:00", "organic")
add_kyc(7, 1, "approved", T("2026-11-10 10:00:00"))
add_dep(7, 4000, "success", T("2026-11-11 10:00:00"))

# 8 Youssef: rejected order is not a trade
gold_user(8, "Youssef", "Funded; only order was REJECTED", "2026-11-11 09:00:00", "referral")
add_kyc(8, 1, "approved", T("2026-11-11 10:00:00"))
add_dep(8, 6000, "success", T("2026-11-12 10:00:00"))
add_order(8, "equity_buy", "rejected", T("2026-11-13 10:00:00"), 3000)

# 9 Dina: Product yes, Finance no
gold_user(9, "Dina", "Funded; bought a fund on Nov 27, management fee not charged yet", "2026-11-12 09:00:00", "influencer")
add_kyc(9, 1, "approved", T("2026-11-12 10:00:00"))
add_dep(9, 5000, "success", T("2026-11-13 10:00:00"))
add_order(9, "fund_subscription", "executed", T("2026-11-27 12:00:00"), 4000)

# 10 Tarek: clean all-yes case
gold_user(10, "Tarek", "Clean case: funded, bought a stock, fee charged", "2026-11-13 09:00:00", "organic")
add_kyc(10, 1, "approved", T("2026-11-13 10:00:00"))
add_dep(10, 10000, "success", T("2026-11-14 10:00:00"))
o = add_order(10, "equity_buy", "executed", T("2026-11-15 10:00:00"), 8000)
add_fee(10, o, "brokerage", brokerage_fee(8000), T("2026-11-15 10:01:00"))

# 11 Rana: approved, never deposits
gold_user(11, "Rana", "KYC approved, never deposited (time-to-fund is NULL)", "2026-11-14 09:00:00", "paid_social")
add_kyc(11, 1, "approved", T("2026-11-15 10:00:00"))

# 12 Ali: whale
gold_user(12, "Ali", "Whale: one deposit of 5,000,000 EGP, one big buy", "2026-11-15 09:00:00", "referral")
add_kyc(12, 1, "approved", T("2026-11-15 11:00:00"))
add_dep(12, 5000000, "success", T("2026-11-16 10:00:00"))
o = add_order(12, "equity_buy", "executed", T("2026-11-17 10:00:00"), 4500000)
add_fee(12, o, "brokerage", brokerage_fee(4500000), T("2026-11-17 10:01:00"))


# ----------------------------------------------------------------------------
# Random users
# ----------------------------------------------------------------------------
def lag_hours(median_h, sigma):
    return rng.lognormvariate(math.log(median_h), sigma)


def deposit_amount():
    if rng.random() < 0.005:                       # whales: 0.5% of deposits
        return int(round(rng.uniform(300_000, 3_000_000), -3))
    return max(500, int(round(rng.lognormvariate(math.log(4000), 0.9), -2)))


def gen_random_user(uid):
    # signup: a bit more weight on later days (launch month growth)
    day = int(30 * (rng.random() ** 0.8))
    signup = SIGNUP_START + timedelta(days=day, seconds=rng.randint(0, 86399))
    channel = rng.choices(["organic", "paid_social", "referral", "influencer"], [0.35, 0.30, 0.15, 0.20])[0]
    users.append((uid, signup, channel))

    # --- KYC ---
    kyc_ok = None
    if rng.random() < 0.72:
        n_rejected = rng.choices([0, 1, 2, 3], [0.65, 0.20, 0.10, 0.05])[0]
        will_pass = rng.random() < 0.85
        attempts = n_rejected + 1
        t = signup + timedelta(hours=lag_hours(0.5, 1.0))
        for a in range(1, attempts + 1):
            if t >= SNAPSHOT:
                break
            status = "approved" if (a == attempts and will_pass) else "rejected"
            add_kyc(uid, a, status, t)
            if status == "approved":
                kyc_ok = t
            t += timedelta(hours=lag_hours(6, 1.0))
    if kyc_ok is None:
        return

    # --- Deposits ---
    ok_deposits = []
    if rng.random() < 0.62:
        n_dep = 1 + int(rng.random() < 0.35) + int(rng.random() < 0.12)
        t = kyc_ok + timedelta(hours=lag_hours(20, 1.2))
        for _ in range(n_dep):
            if t >= SNAPSHOT:
                break
            status = rng.choices(["success", "failed", "reversed"], [0.82, 0.13, 0.05])[0]
            amt = deposit_amount()
            add_dep(uid, amt, status, t)
            if status == "success":
                ok_deposits.append((t, amt))
            t += timedelta(hours=lag_hours(30, 1.0))
    if not ok_deposits:
        return

    # --- Orders + fees ---
    if rng.random() < 0.55:
        first_ok = min(t for t, _ in ok_deposits)
        total_ok = sum(a for _, a in ok_deposits)
        n_orders = rng.choices([1, 2, 3, 4, 5], [0.45, 0.25, 0.15, 0.10, 0.05])[0]
        t = first_ok + timedelta(hours=lag_hours(40, 1.0))
        had_buy = False
        for _ in range(n_orders):
            if t >= SNAPSHOT:
                break
            kinds, weights = ["equity_buy", "fund_subscription"], [0.5, 0.35]
            if had_buy:
                kinds.append("equity_sell")
                weights.append(0.15)
            otype = rng.choices(kinds, weights)[0]
            status = rng.choices(["executed", "rejected", "cancelled"], [0.88, 0.07, 0.05])[0]
            value = round(total_ok * rng.uniform(0.1, 0.9), 2)
            oid = add_order(uid, otype, status, t, value)
            if status == "executed":
                if otype in ("equity_buy", "equity_sell"):
                    fee_t = min(t + timedelta(minutes=1), SNAPSHOT - timedelta(seconds=1))
                    add_fee(uid, oid, "brokerage", brokerage_fee(value), fee_t)
                    had_buy = had_buy or otype == "equity_buy"
                elif t < FUND_FEE_CUTOFF:
                    add_fee(uid, oid, "mgmt_fee", round(value * 0.015 / 12, 2), FUND_FEE_RUN)
            t += timedelta(hours=lag_hours(60, 1.0))


for i in range(N_RANDOM):
    gen_random_user(FIRST_RANDOM_ID + i)

# ----------------------------------------------------------------------------
# SQL file (T-SQL)
# ----------------------------------------------------------------------------


def sql_val(v):
    if v is None:
        return "NULL"
    if isinstance(v, datetime):
        return "'" + v.strftime("%Y-%m-%d %H:%M:%S") + "'"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return f"{v:.2f}"
    return "'" + str(v).replace("'", "''") + "'"


def insert_batches(table, cols, rows, size=500):
    out = []
    for i in range(0, len(rows), size):
        chunk = rows[i:i + size]
        vals = ",\n".join("  (" + ", ".join(sql_val(v) for v in r) + ")" for r in chunk)
        out.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES\n{vals};\n")
    return "\n".join(out)


DDL = """
-- SYNTHETIC DATA. Not real Wilzy data. Design, rates and funnel behaviour are assumptions.
-- All timestamps are UTC. Snapshot: 2026-12-05 00:00 UTC.
IF DB_ID('wilzy_case') IS NULL CREATE DATABASE wilzy_case;
GO
USE wilzy_case;
GO
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'gold') EXEC('CREATE SCHEMA gold');
GO
DROP TABLE IF EXISTS gold.fact_fees;
DROP TABLE IF EXISTS gold.fact_orders;
DROP TABLE IF EXISTS gold.fact_deposits;
DROP TABLE IF EXISTS gold.fact_kyc_events;
DROP TABLE IF EXISTS gold.dim_users;
GO
CREATE TABLE gold.dim_users (            -- grain: one row per user
  user_id        INT          NOT NULL PRIMARY KEY,
  signup_ts_utc  DATETIME2(0) NOT NULL,
  channel        VARCHAR(20)  NOT NULL
);
CREATE TABLE gold.fact_kyc_events (      -- grain: one row per KYC attempt
  kyc_event_id   INT          NOT NULL PRIMARY KEY,
  user_id        INT          NOT NULL,
  attempt_no     TINYINT      NOT NULL,
  status         VARCHAR(10)  NOT NULL,  -- approved | rejected
  event_ts_utc   DATETIME2(0) NOT NULL
);
CREATE TABLE gold.fact_deposits (        -- grain: one row per deposit attempt
  deposit_id     INT           NOT NULL PRIMARY KEY,
  user_id        INT           NOT NULL,
  amount_egp     DECIMAL(18,2) NOT NULL,
  status         VARCHAR(10)   NOT NULL, -- success | failed | reversed
  created_ts_utc DATETIME2(0)  NOT NULL
);
CREATE TABLE gold.fact_orders (          -- grain: one row per order
  order_id         INT           NOT NULL PRIMARY KEY,
  user_id          INT           NOT NULL,
  order_type       VARCHAR(20)   NOT NULL, -- equity_buy | equity_sell | fund_subscription
  status           VARCHAR(10)   NOT NULL, -- executed | rejected | cancelled
  order_ts_utc     DATETIME2(0)  NOT NULL,
  traded_value_egp DECIMAL(18,2) NOT NULL
);
CREATE TABLE gold.fact_fees (            -- grain: one row per fee charged
  fee_id         INT           NOT NULL PRIMARY KEY,
  user_id        INT           NOT NULL,
  order_id       INT           NOT NULL,
  fee_type       VARCHAR(10)   NOT NULL, -- brokerage | mgmt_fee
  fee_egp        DECIMAL(18,2) NOT NULL,
  charged_ts_utc DATETIME2(0)  NOT NULL
);
GO
"""

CHECK = """
SELECT 'dim_users' AS tbl, COUNT(*) AS n FROM gold.dim_users
UNION ALL SELECT 'fact_kyc_events', COUNT(*) FROM gold.fact_kyc_events
UNION ALL SELECT 'fact_deposits',   COUNT(*) FROM gold.fact_deposits
UNION ALL SELECT 'fact_orders',     COUNT(*) FROM gold.fact_orders
UNION ALL SELECT 'fact_fees',       COUNT(*) FROM gold.fact_fees;
"""

parts = [DDL]
parts.append(insert_batches("gold.dim_users", ["user_id", "signup_ts_utc", "channel"], users))
parts.append(insert_batches("gold.fact_kyc_events",
                            ["kyc_event_id", "user_id", "attempt_no", "status", "event_ts_utc"], kyc))
parts.append(insert_batches("gold.fact_deposits",
                            ["deposit_id", "user_id", "amount_egp", "status", "created_ts_utc"], deposits))
parts.append(insert_batches("gold.fact_orders",
                            ["order_id", "user_id", "order_type", "status", "order_ts_utc", "traded_value_egp"], orders))
parts.append(insert_batches("gold.fact_fees",
                            ["fee_id", "user_id", "order_id", "fee_type", "fee_egp", "charged_ts_utc"], fees))
parts.append("GO\n" + CHECK)
with open("wilzy_gold_seed.sql", "w", encoding="utf-8") as f:
    f.write("\n".join(parts))

# ----------------------------------------------------------------------------
# Answer key (computed from the tables above, not from the generator's intentions)
# ----------------------------------------------------------------------------


def build_profile():
    P = {uid: {"signup": s, "kyc_n": 0, "kyc_ok": None, "dep_n": 0, "dep_ok_n": 0,
               "first_ok": None, "first_ok_amt": None, "ord_first": None, "fee_first": None}
         for uid, s, _ in users}
    for _, uid, _, status, t in kyc:
        p = P[uid]
        p["kyc_n"] += 1
        if status == "approved" and (p["kyc_ok"] is None or t < p["kyc_ok"]):
            p["kyc_ok"] = t
    for _, uid, amt, status, t in sorted(deposits, key=lambda r: r[4]):
        p = P[uid]
        p["dep_n"] += 1
        if status == "success":
            p["dep_ok_n"] += 1
            if p["first_ok"] is None:
                p["first_ok"], p["first_ok_amt"] = t, amt
    for _oid, uid, _otype, status, t, _val in orders:
        if status == "executed":
            p = P[uid]
            if p["ord_first"] is None or t < p["ord_first"]:
                p["ord_first"] = t
    for _fid, uid, _oid, _ft, _amt, t in fees:
        p = P[uid]
        if p["fee_first"] is None or t < p["fee_first"]:
            p["fee_first"] = t
    return P


P = build_profile()


def fmt(t):
    return t.strftime("%Y-%m-%d %H:%M") if t else "NULL"


def cairo_date(t):
    return (t + CAIRO_OFFSET).strftime("%Y-%m-%d") if t else "NULL"


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def month_split(key):
    utc, cai = defaultdict(int), defaultdict(int)
    for p in P.values():
        t = p[key]
        if t is not None:
            utc[t.month] += 1
            cai[(t + CAIRO_OFFSET).month] += 1
    return utc, cai


n_users = len(users)
started = sum(1 for p in P.values() if p["kyc_n"] > 0)
approved = sum(1 for p in P.values() if p["kyc_ok"])
funded = sum(1 for p in P.values() if p["first_ok"])
ordered = sum(1 for p in P.values() if p["ord_first"])
feed = sum(1 for p in P.values() if p["fee_first"])

naive_fanout = sum(p["kyc_n"] * p["dep_ok_n"] for p in P.values())
naive_fanout_all = sum(p["kyc_n"] * p["dep_n"] for p in P.values())
naive_any_status = sum(1 for p in P.values() if p["kyc_n"] > 0 and p["dep_n"] > 0)

ttf_h = [(p["first_ok"] - p["kyc_ok"]).total_seconds() / 3600 for p in P.values() if p["first_ok"] and p["kyc_ok"]]
first_amts = [p["first_ok_amt"] for p in P.values() if p["first_ok"]]

lines = []
A = lines.append
A("# Answer key (synthetic data)\n")
A("Use this to check your SQL. Snapshot: 2026-12-05 00:00 UTC. Cairo = UTC+2 for all dates here.\n")
A("Definitions used for the key (simple versions, formal ones come in the definitions sheet):")
A("- **Funded (Growth):** first deposit with status = success.")
A("- **Traded (Product):** first order with status = executed (buy, sell or fund subscription).")
A("- **Fee-paying (Finance):** first row in fact_fees.\n")

A("## 1. Row counts per table\n")
A(md_table(["table", "rows"], [["dim_users", len(users)], ["fact_kyc_events", len(kyc)],
                               ["fact_deposits", len(deposits)], ["fact_orders", len(orders)],
                               ["fact_fees", len(fees)]]))

A("\n\n## 2. The 12 hand-made users\n")
A(md_table(["id", "name", "story"], [[u, GOLDEN[u][0], GOLDEN[u][1]] for u in sorted(GOLDEN)]))

rows = []
for u in sorted(GOLDEN):
    p = P[u]
    ttf = round((p["first_ok"] - p["kyc_ok"]).total_seconds() / 3600, 1) if p["first_ok"] and p["kyc_ok"] else "NULL"
    rows.append([u, GOLDEN[u][0], p["kyc_n"], p["dep_n"], p["dep_ok_n"], fmt(p["first_ok"]), cairo_date(p["first_ok"]),
                 int(bool(p["first_ok"])), int(bool(p["ord_first"])), int(bool(p["fee_first"])), ttf,
                 p["kyc_n"] * p["dep_ok_n"]])
A("\n\nExpected output per user:\n")
A(md_table(["id", "name", "kyc_attempts", "deposit_rows", "success_deposits", "first_valid_deposit_utc",
            "first_valid_deposit_date_cairo", "growth", "product", "finance", "time_to_fund_hours",
            "naive_fanout_rows"], rows))
A("\n\n`naive_fanout_rows` = rows this user produces in users JOIN kyc JOIN deposits (success only). It should be 1 per funded user.\n")
A(md_table(["id", "name", "first_executed_order_utc", "first_fee_utc"],
           [[u, GOLDEN[u][0], fmt(P[u]["ord_first"]), fmt(P[u]["fee_first"])] for u in sorted(GOLDEN)]))

A("\n\n## 3. Funnel totals (all users)\n")
pct = lambda x: f"{100 * x / n_users:.1f}%"
A(md_table(["step", "users", "% of signups"],
           [["signed up", n_users, "100.0%"], ["started KYC", started, pct(started)],
            ["KYC approved", approved, pct(approved)], ["funded (first success deposit)", funded, pct(funded)],
            ["traded (first executed order)", ordered, pct(ordered)],
            ["fee-paying (first fee)", feed, pct(feed)]]))

A("\n\n## 4. Three definitions, three numbers (by month of activation)\n")
rows = []
for label, key, total in [("Growth: funded", "first_ok", funded), ("Product: traded", "ord_first", ordered),
                          ("Finance: fee-paying", "fee_first", feed)]:
    utc, cai = month_split(key)
    rows.append([label, total, cai[11], cai[12], utc[11], utc[12]])
A(md_table(["definition", "total", "Nov (Cairo)", "Dec (Cairo)", "Nov (UTC)", "Dec (UTC)"], rows))
A("\n\nThe Cairo vs UTC columns differ because of deposits made late on Nov 30 UTC.\n")

A("\n## 5. Naive vs correct (Growth definition)\n")
A(md_table(["method", "result", "what it gets wrong"],
           [["COUNT(*) of users JOIN kyc JOIN deposits WHERE status='success'", naive_fanout,
             "fan-out: one row per KYC attempt x deposit"],
            ["COUNT(*) of the same join, no status filter", naive_fanout_all, "fan-out + failed + reversed"],
            ["COUNT(DISTINCT user) with any deposit, any status", naive_any_status, "failed + reversed counted as funded"],
            ["**Correct: users with >=1 success deposit**", f"**{funded}**", "-"]]))

A("\n\n## 6. Stats checks\n")
A(md_table(["metric", "value"],
           [["time-to-fund (KYC approved to first valid deposit), median hours", round(statistics.median(ttf_h), 1)],
            ["time-to-fund, mean hours", round(statistics.mean(ttf_h), 1)],
            ["first valid deposit, median EGP", round(statistics.median(first_amts), 2)],
            ["first valid deposit, mean EGP", round(statistics.mean(first_amts), 2)],
            ["first valid deposit, max EGP", round(max(first_amts), 2)]]))

A("\n\n## 7. Assumptions baked into the data\n")
A("- Deposit status is the final status of each deposit row. A reversed deposit is one row with status = reversed.")
A("- Brokerage fee: 0.2% of traded value, minimum 5 EGP, charged 1 minute after execution (illustrative rate).")
A("- Fund management fee: charged by a monthly billing run on 2026-11-30 20:00 UTC, only for subscriptions executed before 2026-11-25.")
A("- Only users with a successful deposit can place orders.")
with open("answer_key.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print("users", len(users), "kyc", len(kyc), "deposits", len(deposits), "orders", len(orders), "fees", len(fees))
print("started", started, "approved", approved, "funded", funded, "ordered", ordered, "fee", feed)
print("naive_fanout", naive_fanout, "naive_fanout_all", naive_fanout_all, "naive_any_status", naive_any_status)