-- The Hacker News stories behind each event (day before, same day, day after).
select
e.event_id,
e.topic,
e.day as event_day,
m.story_id,
m.title,
m.url,
m.points,
m.num_comments,
m.created_at
from {{ ref('tech_events') }} as e
inner join {{ ref('int_hn_topic_mentions') }} as m
on m.topic = e.topic
   and m.day between e.day - 1 and e.day + 1
