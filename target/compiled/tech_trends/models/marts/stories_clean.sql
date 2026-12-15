select * exclude (reject_reason)
from "warehouse"."main"."int_hn_stories_checked"
where reject_reason is null