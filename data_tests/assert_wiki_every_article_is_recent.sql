{{ config(tags=['volume']) }}
-- Completeness: every tracked article must have data for one of the last 3 days.
-- (Wikipedia publishes a day's views a few hours after midnight UTC, so "yesterday" can be missing.)
select
    t.wikipedia_article,
    max(w.day) as last_day
from {{ ref('tracked_topics') }} as t
left join {{ ref('stg_wiki_pageviews') }} as w
    on w.wikipedia_article = t.wikipedia_article
group by t.wikipedia_article
having max(w.day) is null
    or max(w.day) < current_date - 3
