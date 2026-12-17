
    

    create  table
      "warehouse"."main"."stories_per_day__dbt_tmp"
  
    
    as (
      -- One row per day (UTC): how many stories passed the quality rules.
select
    cast(created_at as date)    as day,
    count(*)                    as n_stories,
    round(avg(points), 1)       as avg_points
from "warehouse"."main"."stories_clean"
group by 1
order by 1
    );
    
  