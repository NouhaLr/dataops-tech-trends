
    
    

select
    story_id as unique_field,
    count(*) as n_records

from "warehouse"."main"."stories_clean"
where story_id is not null
group by story_id
having count(*) > 1


