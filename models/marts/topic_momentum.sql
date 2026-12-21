-- Business question 2: which topics are gaining attention this week, compared with their usual level?
-- Last 7 days of data vs the 28 days before, for both signals (developers on HN, public on Wikipedia).
with last_day as (
    select max(day) as day from {{ ref('topic_daily') }}
),

periods as (
    select
        t.topic,
        case
            when t.day > l.day - 7  then 'last_7d'
            when t.day > l.day - 35 then 'previous_28d'
        end as period,
        t.views,
        t.hn_stories
    from {{ ref('topic_daily') }} as t
    cross join last_day as l
    where t.day > l.day - 35
),

per_topic as (
    select
        topic,
        sum(views)      filter (where period = 'last_7d') / 7.0       as views_per_day_7d,
        sum(views)      filter (where period = 'previous_28d') / 28.0 as views_per_day_28d,
        sum(hn_stories) filter (where period = 'last_7d') / 7.0       as hn_per_day_7d,
        sum(hn_stories) filter (where period = 'previous_28d') / 28.0 as hn_per_day_28d
    from periods
    group by topic
)

select
    topic,
    round(views_per_day_7d)                                       as views_per_day_7d,
    round(views_per_day_28d)                                      as views_per_day_28d,
    round(views_per_day_7d / nullif(views_per_day_28d, 0), 2)     as wiki_growth,
    round(hn_per_day_7d, 2)                                       as hn_per_day_7d,
    round(hn_per_day_28d, 2)                                      as hn_per_day_28d,
    -- +1 on both sides: a topic going from 0 to 1 story is not "infinitely" hot
    round((hn_per_day_7d + 1) / (coalesce(hn_per_day_28d, 0) + 1), 2) as hn_growth
from per_topic
