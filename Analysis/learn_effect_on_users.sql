/*
Output:
    • Table: user_learn_exposure
    • Grain: one row per user in dim_users, including users with no Learn activity
    • Columns: Learn and Ask Wilzy activity before first deposit, first Learn event,
      and hours from first Learn event to first fund

Columns:
    user_id,
    channel,
    first_fund_ts_utc,
    learn_events_before_funding,
    ask_wilzy_queries_before_funding,
    used_learn_before_funding,
    used_ask_wilzy_query_before_funding,
    first_learn_event_ts_utc,
    hours_first_learn_event_to_fund
*/
USE wilzy_case;
go
-- 1. first funded ts
with 
ranked_deposits AS (
    SELECT
        user_id,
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
    created_ts_utc AS first_fund_ts_utc
FROM ranked_deposits
WHERE rn = 1
), 
-- one row per user with first funded ts

-- 2. learn and ask wilzy activity before first deposit
    /*
        2.1 filter eventts before first deposit
    */
-- All Learn and Ask Wilzy events before the first successful fund
learn_events_before_funding as (
    select
        lrn.user_id,
        lrn.event_type,
        lrn.event_ts_utc
    from gold.fact_learn_events as lrn
    LEFT join first_funds as ff on lrn.user_id = ff.user_id
    where lrn.event_ts_utc < coalesce(ff.first_fund_ts_utc,'2030-12-12')
),
learn_summary_before_funding as (
    SELECT
        lrn.user_id,
        SUM(CASE
            WHEN lrn.event_type IN ('article_view', 'video_view') THEN 1
            ELSE 0
        END) AS learn_event_count,
        SUM(CASE
            WHEN lrn.event_type = 'ask_wilzy_query' THEN 1
            ELSE 0
        END) AS ask_wilzy_query_count,
        MIN( lrn.event_ts_utc) AS first_learn_event_ts_utc
    FROM learn_events_before_funding AS lrn
    GROUP BY lrn.user_id
)
SELECT top 50
    u.user_id,
    u.channel,
    ff.first_fund_ts_utc,
    COALESCE(ls.learn_event_count, 0) AS learn_events_before_funding,
    COALESCE(ls.ask_wilzy_query_count, 0) AS ask_wilzy_queries_before_funding,
    CASE WHEN ls.learn_event_count > 0 THEN 1 ELSE 0 END AS used_learn_before_funding,
    CASE WHEN ls.ask_wilzy_query_count > 0 THEN 1 ELSE 0 END AS used_ask_wilzy_query_before_funding,
    ls.first_learn_event_ts_utc,
     DATEDIFF(HOUR, ls.first_learn_event_ts_utc, coalesce(ff.first_fund_ts_utc,getdate())) 
        AS hours_first_learn_event_to_fund
FROM gold.dim_users AS u
LEFT JOIN first_funds AS ff
    ON ff.user_id = u.user_id
LEFT JOIN learn_summary_before_funding AS ls
    ON ls.user_id = u.user_id
ORDER BY u.user_id;