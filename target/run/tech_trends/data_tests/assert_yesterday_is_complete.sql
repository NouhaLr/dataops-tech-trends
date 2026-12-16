
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
-- Completeness: yesterday (UTC) must have at least 500 stories.
-- The test fails (returns a row) if yesterday is missing or too small.
select
    current_date - 1                       as day,
    coalesce(max(n_stories), 0)            as n_stories
from "warehouse"."main"."stories_per_day"
where day = current_date - 1
having coalesce(max(n_stories), 0) < 500
  
  
      
    ) dbt_internal_test