-- Business question 3: at what time (Paris time) does a Hacker News story have the best chance to succeed?
-- Only "mature" stories: loaded at least 24 h after their creation, so their score has stopped moving.
with mature as (
    select
        hour(timezone('Europe/Paris', timezone('UTC', created_at))) as hour_paris,
        points
    from {{ ref('stories_clean') }}
    where _loaded_at >= created_at + interval 24 hour
)

select
    hour_paris,
    count(*)                                         as n_stories,
    median(points)                                   as median_points,
    round(100.0 * avg((points >= 100)::integer), 1)  as pct_over_100_points
from mature
group by hour_paris
order by hour_paris
