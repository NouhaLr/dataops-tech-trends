-- One row per topic and day: Wikipedia attention and Hacker News mentions side by side.
with hn as (
select
    topic,
    day,
    count(*)    as hn_stories,
    sum(points) as hn_points
from {{ ref('int_hn_topic_mentions') }}
group by topic, day
),

joined as (
select
    t.topic,
    w.wikipedia_article,
    w.day,
    w.views,
    w.baseline_avg,
    w.z_score,
    w.views_ratio,
    w.history_days,
    w.is_spike,
    coalesce(hn.hn_stories, 0) as hn_stories,
    coalesce(hn.hn_points, 0)  as hn_points
from {{ ref('int_wiki_baseline') }} as w
inner join {{ ref('tracked_topics') }} as t
    on t.wikipedia_article = w.wikipedia_article
left join hn
    on hn.topic = t.topic and hn.day = w.day
)

select
topic,
wikipedia_article,
day,
views,
round(baseline_avg)    as baseline_avg,
round(z_score, 1)      as z_score,
round(views_ratio, 1)  as views_ratio,
history_days,
is_spike,
hn_stories,
hn_points,
-- News often crosses midnight: count HN stories the day before, the same day and the day after
sum(hn_stories) over (
    partition by topic
    order by day
    range between interval 1 day preceding and interval 1 day following
)::integer as hn_stories_3d
from joined
