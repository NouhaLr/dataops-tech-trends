-- The detector must respect its own thresholds. Any row returned here is a bug in the SQL.
select *
from {{ ref('tech_events') }}
where z_score < {{ var('spike_min_z') }}
   or views_ratio < {{ var('spike_min_ratio') }}
   or hn_stories_3d < {{ var('event_min_hn_stories') }}
