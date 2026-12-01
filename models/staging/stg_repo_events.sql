with source as (
    select * from {{ source('portfolio', 'repo_events') }}
)

select
    full_name,
    name,
    coalesce(language, 'Unknown') as language,
    size_kb,
    stars,
    forks,
    pushed_at
from source
