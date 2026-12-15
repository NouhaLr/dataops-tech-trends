
    
    

select
    hour_utc as unique_field,
    count(*) as n_records

from "warehouse"."main"."stories_by_hour"
where hour_utc is not null
group by hour_utc
having count(*) > 1


