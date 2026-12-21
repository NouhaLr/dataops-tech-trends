-- The detector: a Wikipedia spike AND Hacker News talking about the topic around the same day.
select
topic || ' · ' || strftime(day, '%Y-%m-%d') as event_id,
topic,
wikipedia_article,
day,
views,
baseline_avg,
z_score,
views_ratio,
hn_stories_3d,
case
    when views_ratio >= 5 then 'majeur'
    else 'notable'
end as level
from {{ ref('topic_daily') }}
where is_spike
  and hn_stories_3d >= {{ var('event_min_hn_stories') }}
