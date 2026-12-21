-- Staging: same names as the rest of the project. No row is removed here.
select
article as wikipedia_article,
day,
views,
_loaded_at
from {{ source('raw', 'wiki_pageviews') }}
