select
    date_trunc(date(pushed_at), month) as month,
    count(*) as repos_pushed
from {{ ref('stg_repo_events') }}
where pushed_at is not null
group by 1
order by 1
