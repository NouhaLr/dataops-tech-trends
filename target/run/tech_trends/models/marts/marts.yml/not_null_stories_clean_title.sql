
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select title
from "warehouse"."main"."stories_clean"
where title is null



  
  
      
    ) dbt_internal_test