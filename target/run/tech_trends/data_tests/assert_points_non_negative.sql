
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  -- A data test passes when it returns no rows.
select story_id, points
from "warehouse"."main"."stories_clean"
where points < 0
  
  
      
    ) dbt_internal_test