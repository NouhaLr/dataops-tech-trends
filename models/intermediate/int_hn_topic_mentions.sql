-- One row per (topic, story) when the story title matches the topic's pattern.
-- A story about two topics ("OpenAI rewrites its CLI in Rust") appears twice: once per topic.
select
t.topic,
t.wikipedia_article,
s.story_id,
s.title,
s.url,
s.points,
s.num_comments,
s.created_at,
cast(s.created_at as date) as day    -- UTC day: the same clock as Wikipedia
from {{ ref('stories_clean') }} as s
inner join {{ ref('tracked_topics') }} as t
on regexp_matches(lower(s.title), t.hn_pattern)
