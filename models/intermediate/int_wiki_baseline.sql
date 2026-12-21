-- For each article and day: how far the views are from this article's own "normal".
-- Normal = the previous N days. The day itself is excluded, otherwise a spike would raise its own baseline.
with history as (
select
    wikipedia_article,
    day,
    views,
    avg(views)         over previous_days as baseline_avg,
    stddev_samp(views) over previous_days as baseline_std,
    count(views)       over previous_days as history_days
from {{ ref('stg_wiki_pageviews') }}
window previous_days as (
    partition by wikipedia_article
    order by day
    range between interval {{ var('baseline_days') }} day preceding
              and interval 1 day preceding
)
),

scored as (
select
    *,
    (views - baseline_avg) / nullif(baseline_std, 0) as z_score,
    views / nullif(baseline_avg, 0)                  as views_ratio
from history
)

select
*,
coalesce(
    history_days >= {{ var('min_history_days') }}
    and z_score >= {{ var('spike_min_z') }}
    and views_ratio >= {{ var('spike_min_ratio') }},
    false
) as is_spike
from scored
