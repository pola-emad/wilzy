/*
Situation
Growth, Product and Finance each report "activated users" from their own joins, and the numbers don't match:

Team (BA)	Their definition	Count
Growth	first successful deposit	1,399
Product	first executed order (buy, sell or fund subscription)	324
Finance	first fee charged (any type)	278

Request (from the three BAs)
One table, one row per user, with the timestamp of each funnel step. Each team's definition becomes a filter on it, so every report reads the same data.

Who uses it, and what it drives

Consumer	Decision	Wrong number costs
Growth BA	set paid-social budget from cost per activated user	Example: EGP 300K spend gives EGP 214 per user at 1,399 vs EGP 1,079 at 278, a 5x gap
Product BA	pick which funnel step to fix next (KYC, deposit, first trade)	fixing the wrong step
Finance BA	forecast fee revenue from users who reach a first fee	forecast miss

Output
user_activation: grain = one row per user, including users who dropped early. Columns: 
    signup, 
    KYC attempts and approval time, 
    first funded time and amount, 
    first trade time, first fee time, 
    time-to-fund, and one 0/1 flag per team.
*/

-- 1. get the user kyc and approval time
with approval_time as 
(
SELECT 
    [user_id],
    max(event_ts_utc) as last_approval_ts
    
from gold.fact_kyc_events 
WHERE [status] = 'approved'
GROUP BY [user_id]
),
kyc as 
(
    SELECT 
        ky.[user_id],
        max(last_approval_ts) as last_approval_ts ,
        max(attempt_no) as kyc_attempts
    FROM gold.fact_kyc_events ky LEFT JOIN approval_time app on ky.[user_id] = app.[user_id]
    GROUP BY ky.[user_id]
),
-- 2. first funded time & amount
ranked_deposits AS (
    SELECT
        user_id,
        amount_egp,
        created_ts_utc,
        ROW_NUMBER() OVER (
            PARTITION BY user_id
            ORDER BY created_ts_utc, deposit_id
        ) AS rn
    FROM gold.fact_deposits
    WHERE status = 'success'
),
first_funds as (
SELECT
    user_id,
    amount_egp AS first_fund_amount,
    created_ts_utc AS first_fund_ts
FROM ranked_deposits
WHERE rn = 1
),
--3.first trade time 
first_trades as (
select  
    [user_id], 
    min(order_ts_utc)as FIRST_order_ts_utc
from gold.fact_orders
WHERE [status] = 'executed'
GROUP BY [user_id]
),
-- 4.  first fee time
first_fees as (
SELECT 
    [user_id], 
    min(charged_ts_utc)as FIRST_fee_ts_utc
    from gold.fact_fees
    group by [user_id]
),
time_to_fund as (
SELECT
    u.user_id,
    signup_ts_utc,
    DATEDIFF(MINUTE, signup_ts_utc, first_fund_ts) AS time_to_fund_minutes

from gold.dim_users u
LEFT JOIN first_funds ff ON u.user_id = ff.user_id
)
-- 6. Main query : with flags for each team
SELECT 
    u.[user_id],
    u.signup_ts_utc,
    k.last_approval_ts,
    k.kyc_attempts,
    ff.first_fund_amount,
    ff.first_fund_ts,
    ft.FIRST_order_ts_utc,
    f_f.FIRST_fee_ts_utc,
    ttf.time_to_fund_minutes,
    is_growth_activated = CASE WHEN ff.first_fund_ts IS NOT NULL THEN 1 ELSE 0 END,
    is_product_activated = CASE WHEN ft.FIRST_order_ts_utc IS NOT NULL THEN 1 ELSE 0 END,
    is_finance_activated = CASE WHEN f_f.FIRST_fee_ts_utc IS NOT NULL THEN 1 ELSE 0 END
from gold.dim_users u
LEFT JOIN kyc k ON u.user_id = k.user_id
left JOIN first_funds ff ON u.user_id = ff.user_id
left JOIN first_trades ft ON u.user_id = ft.user_id
left join first_fees f_f ON u.user_id = f_f.user_id
left JOIN time_to_fund ttf ON u.user_id = ttf.user_id