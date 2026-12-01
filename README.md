# gcp-bigquery-pipeline

Serverless ELT on **GCP**: GitHub API → **GCS** → **BigQuery** (partitioned + clustered) →
**dbt-bigquery** marts → BI. Runs on the GCP free tier (~$0).

## What it proves
- **GCS → BigQuery** load job with explicit schema
- **Partitioning + clustering** for cost/latency (`repo_events`)
- **dbt-bigquery** staging + marts with tests
- **Cost discipline**: free tier + teardown script

## Evidence (captured live)
| Check | Result |
| --- | --- |
| Source rows | **216** repos from GitHub API |
| GCS object | `gs://portfolio-free-credits-461021-7891/github_repos.ndjson` (35,940 bytes) |
| BigQuery load | `repo_raw` DONE, **216** rows |
| Model table | `repo_events` **partitioned** by `DATE(pushed_at)`, **clustered** by `language` |
| Count | **216** rows · **15** languages |
| Top languages | Unknown 72 · Java 31 · Python 27 · Go 21 · C# 20 |
| dbt-bigquery | **3** models built · **6/6** tests PASS |

## Run
```bash
export GCP_PROJECT=free-credits-461021
export BQ_DATASET=portfolio
pip install -r requirements.txt
python load/load_gcs_bq.py          # GCS -> BigQuery -> partitioned/clustered table
dbt run  --profiles-dir .           # stg -> marts
dbt test --profiles-dir .           # data tests
# teardown (optional):
TEARDOWN=1 python load/load_gcs_bq.py
```

## Architecture
See [`ARCHITECTURE.md`](ARCHITECTURE.md).
