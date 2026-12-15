
    

    create  table
      "warehouse"."main"."stories_clean__dbt_tmp"
  
    
    as (
      select * exclude (reject_reason)
from "warehouse"."main"."int_hn_stories_checked"
where reject_reason is null
    );
    
  