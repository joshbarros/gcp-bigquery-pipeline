select
    language,
    count(*) as repos,
    sum(stars) as stars,
    round(sum(size_kb) / 1024.0, 1) as total_mb
from {{ ref('stg_repo_events') }}
group by language
order by repos desc
