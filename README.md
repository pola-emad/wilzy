

## Contents
- [Objective](#objective)
- [About Wilzy](#about-wilzy)
- [Schema](#schema)
- [Task 1: User Activatoin with multiple definitions accross departments](#task-1-user-activatoin-with-multiple-definitions-accross-departments)
  - [Situation](#situation)
  - [Problem](#problem)
  - [Impact](#impact)
  - [Consumers and decisions](#consumers-and-decisions)
  - [Required output](#required-output)
  - [Sample output](#sample-output)
  - [Edge cases handled](#edge-cases-handled)
- [Task 2: Learn effect on user behaviour](#task-2-learn-effect-on-user-behaviour)
  - [Situation](#situation-1)
  - [Problem](#problem-1)
  - [Impact](#impact-1)
  - [Consumers and decisions](#consumers-and-decisions-1)
  - [Required output](#required-output-1)
  - [Sample output](#sample-output-1)
  - [Edge cases handled](#edge-cases-handled-1)

# Objective

• This repo mimics Wilzy's data model, its typical data errors and the use cases a data analyst is likely to be asked for.

• That analyst sits between Data Engineering (the Gold layer) and the Business Analysts, turn raw facts and dimensions into tables the BAs can report from, and align definitions and edge cases with them.

# About Wilzy

• Egyptian, FRA-regulated wealthtech app for guided retail investing, launched in November 2026.
• Three pillars: Learn (education and the Ask Wilzy assistant), Plan (goals and net worth) and Invest (EGX equities and funds).
• Revenue: brokerage commissions on trades and management fees on funds.

# Schema:
![alt text](image.png)

## Task 1: User Activatoin with multiple definitions accross departments

### Situation
The Growth, Product and Finance BAs report the activation funnel from Gold tables that store events, not users. They need one user-level table to report from.

### Problem
- Funnel data sits in Gold as events: one row per KYC attempt, deposit attempt, order and fee.
- Funnel reporting needs one row per user: sign-up, KYC approval, first deposit, first trade.
- Each BA converts events to users inside their own report, with their own joins and their own idea of which deposit or trade counts as the first.
### Impact
- Before
  - The same funnel question gets a different answer depending on whose report is open.
  - November, the first month after launch, cannot be reconciled across Growth, Product and Finance.
  - Every new report repeats the same join work.
- After
  - Events are converted to users once, in one table.
  - The teams' counts become stages of one funnel and can be reconciled step by step.
  - Reports differ only by the stage each team filters on, and new reports start from the table.
### Consumers and decisions
| Consumer | Reports built from it |
| --- | --- |
| Growth BA | Users reaching each funnel step, by acquisition channel and sign-up week |
| Product BA | Conversion between steps; time from KYC approval to first deposit |
| Finance BA | Users who have paid a fee, by month |
The BAs own the reports and the decisions. The table is their shared input. Once the logic is approved, Data Engineering schedules it daily.

### Required output:
- Table: user_activation
- Grain: one row per user in dim_users, including users who never started KYC
- Columns: one timestamp per funnel step, plus stage flags

### Sample output

| user_id | signup_ts_utc | last_approval_ts | kyc_attempts | first_fund_amount | first_fund_ts | FIRST_order_ts_utc | FIRST_fee_ts_utc | time_to_fund_minutes |
| --- | --- | --- | ---: | ---: | --- | --- | --- | ---: |
| 1 | 2026-11-03 08:00:00 | 2026-11-04 09:00:00 | 3 | 3000.00 | 2026-11-04 10:00:00 | 2026-11-05 09:30:00 | 2026-11-05 09:31:00 | 1560 |
| 2 | 2026-11-05 10:00:00 | NULL | NULL | NULL | NULL | NULL | NULL | NULL |
| 3 | 2026-11-06 09:00:00 | 2026-11-06 12:00:00 | 1 | NULL | NULL | NULL | NULL | NULL |
| 4 | 2026-11-07 09:00:00 | 2026-11-07 11:00:00 | 1 | NULL | NULL | NULL | NULL | NULL |
| 5 | 2026-11-08 09:00:00 | 2026-11-08 10:00:00 | 1 | 2000.00 | 2026-11-10 10:00:00 | NULL | NULL | 2940 |
| 6 | 2026-11-29 20:00:00 | 2026-11-30 10:00:00 | 1 | 4000.00 | 2026-11-30 23:30:00 | NULL | NULL | 1650 |
| 7 | 2026-11-10 09:00:00 | 2026-11-10 10:00:00 | 1 | 4000.00 | 2026-11-11 10:00:00 | NULL | NULL | 1500 |
| 8 | 2026-11-11 09:00:00 | 2026-11-11 10:00:00 | 1 | 6000.00 | 2026-11-12 10:00:00 | NULL | NULL | 1500 |
| 9 | 2026-11-12 09:00:00 | 2026-11-12 10:00:00 | 1 | 5000.00 | 2026-11-13 10:00:00 | 2026-11-27 12:00:00 | NULL | 1500 |
| 10 | 2026-11-13 09:00:00 | 2026-11-13 10:00:00 | 1 | 10000.00 | 2026-11-14 10:00:00 | 2026-11-15 10:00:00 | 2026-11-15 10:01:00 | 1500 |
| 11 | 2026-11-14 09:00:00 | 2026-11-15 10:00:00 | 1 | NULL | NULL | NULL | NULL | NULL |

---
### Edge cases handled

- A user with several KYC attempts or deposit attempts is still one row.
- Only successful deposits and executed orders count as funding and trading.
- "First" means the earliest valid event, not the first row returned.
- Business dates use Cairo time (UTC+2); stored timestamps stay in UTC.
- A user who never reached a step stays in the table with NULL timestamps.

---
## Task 2: Learn effect on user behaviour

### Situation
Growth and Product need to know whether Learn and Ask Wilzy turn users into investors.

### Problem
- Leadership asks: "Does Learn lead people to invest?"
- Learn activity is logged as events: article views, video views and questions.
- BAs need each user's Learn activity before their first deposit.
- Each BA links events to funding independently, using different rules.

### Impact
- Before
  - Reports give different funding rates for Learn users.
  - Leadership cannot tell whether Learn attracts investors or investors simply read more.
  - Each report repeats the same joins.
- After
  - One row per user counts Learn activity before their first deposit.
  - Funding rates with and without Learn use come from the same table.
  - Growth and Product report from the same results.

### Consumers and decisions
| Consumer | Reports built from the table | Decision it informs |
| --- | --- | --- |
| Growth BA | Share of users who fund, with and without Learn use, by channel | Whether to keep paying for educator content |
| Product BA | Time from first Learn use to first deposit; Ask Wilzy use before funding | Whether to put Learn inside onboarding |

The table is the BAs' shared input. Once its logic is approved, Data Engineering schedules it daily.

### Required output
- Table: `user_learn_exposure`
- Grain: one row per user in `dim_users`, including users with no Learn activity
- Columns: Learn and Ask Wilzy activity before first deposit, funded flag, time to fund

### Sample output
| user_id | channel | first_fund_ts_utc | learn_events_before_funding | ask_wilzy_queries_before_funding | used_learn_before_funding | used_ask_wilzy_query_before_funding | first_learn_event_ts_utc | hours_first_learn_event_to_fund |
| ---: | --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| 1 | paid_social | 2026-11-04 10:00:00 | 3 | 1 | 1 | 1 | 2026-11-03 09:00:00 | 25 |
| 2 | organic | NULL | 2 | 0 | 1 | 0 | 2026-11-06 10:00:00 | 723 |
| 3 | organic | NULL | 2 | 0 | 1 | 0 | 2026-11-06 12:30:00 | 721 |
| 4 | referral | NULL | 1 | 1 | 1 | 1 | 2026-11-07 12:00:00 | 697 |
| 5 | influencer | 2026-11-10 10:00:00 | 1 | 0 | 1 | 0 | 2026-11-09 12:00:00 | 22 |
| 6 | paid_social | 2026-11-30 23:30:00 | 1 | 0 | 1 | 0 | 2026-11-30 23:29:00 | 0 |
| 7 | organic | 2026-11-11 10:00:00 | 0 | 0 | 0 | 0 | NULL | NULL |
| 8 | referral | 2026-11-12 10:00:00 | 1 | 0 | 1 | 0 | 2026-11-11 15:00:00 | 19 |
| 9 | influencer | 2026-11-13 10:00:00 | 0 | 2 | 0 | 1 | 2026-11-12 20:00:00 | 14 |
| 10 | organic | 2026-11-14 10:00:00 | 5 | 0 | 1 | 0 | 2026-11-13 11:00:00 | 23 |
| 11 | paid_social | NULL | 1 | 0 | 1 | 0 | 2026-11-16 09:00:00 | 484 |
| 12 | referral | 2026-11-16 10:00:00 | 40 | 0 | 1 | 0 | 2026-11-15 12:00:00 | 22 |
| 101 | paid_social | 2026-11-03 22:28:38 | 1 | 0 | 1 | 0 | 2026-11-03 08:05:48 | 14 |
| 102 | paid_social | NULL | 1 | 0 | 1 | 0 | 2026-11-22 05:05:01 | 344 |

### Edge cases handled
- Users with no Learn activity remain in the table.
- Learn and Ask Wilzy activity is counted only before the first deposit.