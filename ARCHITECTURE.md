# Architecture

```mermaid
flowchart LR
    API[GitHub API<br/>/users/:user/repos] --> LOAD[load_gcs_bq.py]
    LOAD --> GCS[(GCS bucket<br/>github_repos.ndjson)]
    GCS -->|BigQuery load job| RAW[(repo_raw)]
    RAW -->|CTAS| EV[(repo_events<br/>PARTITION BY DATE pushed_at<br/>CLUSTER BY language)]
    EV --> STG[dbt: stg_repo_events]
    STG --> LANG[agg_repos_by_language]
    STG --> ACT[agg_repo_activity]
    LANG --> BI[BI / Looker Studio]
    ACT --> BI
```

## Flow
- **Ingest**: GitHub API → NDJSON → **GCS** object.
- **Load**: BigQuery load job into `portfolio.repo_raw` (explicit schema).
- **Model layer**: CTAS creates `portfolio.repo_events` **partitioned** by `DATE(pushed_at)` and
  **clustered** by `language` (cost/latency optimization).
- **dbt-bigquery**: `stg_repo_events` (view) → `agg_repos_by_language`, `agg_repo_activity` (tables), tested.
- **BI**: Looker Studio on the BigQuery marts.

## Cost notes
- BigQuery free tier: 1 TB queries/month + 10 GB storage.
- Partitioning + clustering reduce bytes scanned.
- Teardown: `TEARDOWN=1 python load/load_gcs_bq.py` drops tables and the GCS bucket.
