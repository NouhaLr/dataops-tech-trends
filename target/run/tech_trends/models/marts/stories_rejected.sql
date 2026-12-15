
    

    create  table
      "warehouse"."main"."stories_rejected__dbt_tmp"
  
    
    as (
      select *
from "warehouse"."main"."int_hn_stories_checked"
where reject_reason is not null
    );
    
  