"""GCS -> BigQuery ELT: GitHub API -> GCS (NDJSON) -> BigQuery -> partitioned/clustered table."""
import json
import os
import urllib.request

from google.cloud import bigquery, storage

PROJ = os.environ.get("GCP_PROJECT", "free-credits-461021")
DS = os.environ.get("BQ_DATASET", "portfolio")
BUCKET = os.environ.get("GCS_BUCKET", f"portfolio-{PROJ}")
GH_USER = os.environ.get("GH_USER", "joshbarros")

SCHEMA = [
    bigquery.SchemaField("full_name", "STRING"),
    bigquery.SchemaField("name", "STRING"),
    bigquery.SchemaField("language", "STRING"),
    bigquery.SchemaField("size_kb", "INTEGER"),
    bigquery.SchemaField("stars", "INTEGER"),
    bigquery.SchemaField("forks", "INTEGER"),
    bigquery.SchemaField("pushed_at", "STRING"),
]


def fetch_repos():
    repos, page = [], 1
    while page <= 5:
        url = f"https://api.github.com/users/{GH_USER}/repos?per_page=100&page={page}&sort=updated"
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "gcp-portfolio"})
        with urllib.request.urlopen(req, timeout=30) as r:
            batch = json.load(r)
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def main():
    repos = fetch_repos()
    nd = "\n".join(json.dumps({
        "full_name": r.get("full_name"), "name": r.get("name"), "language": r.get("language"),
        "size_kb": r.get("size"), "stars": r.get("stargazers_count"), "forks": r.get("forks_count"),
        "pushed_at": r.get("pushed_at"),
    }) for r in repos)

    gcs = storage.Client(project=PROJ)
    bucket = gcs.bucket(BUCKET)
    if not bucket.exists():
        bucket = gcs.create_bucket(BUCKET, location="US")
    bucket.blob("github_repos.ndjson").upload_from_string(nd, content_type="application/x-ndjson")

    bq = bigquery.Client(project=PROJ)
    cfg = bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
                                 schema=SCHEMA, write_disposition="WRITE_TRUNCATE")
    bq.load_table_from_uri(f"gs://{BUCKET}/github_repos.ndjson", f"{PROJ}.{DS}.repo_raw", job_config=cfg).result()

    bq.query(f"""
        CREATE OR REPLACE TABLE `{PROJ}.{DS}.repo_events`
        PARTITION BY DATE(SAFE_CAST(pushed_at AS TIMESTAMP))
        CLUSTER BY language
        AS SELECT full_name, name, COALESCE(language,'Unknown') AS language,
                  SAFE_CAST(size_kb AS INT64) size_kb, SAFE_CAST(stars AS INT64) stars,
                  SAFE_CAST(forks AS INT64) forks, SAFE_CAST(pushed_at AS TIMESTAMP) pushed_at
        FROM `{PROJ}.{DS}.repo_raw`
    """).result()
    print(f"loaded {len(repos)} repos -> gs://{BUCKET}/github_repos.ndjson -> {PROJ}.{DS}.repo_events")


def teardown():
    bq = bigquery.Client(project=PROJ)
    for t in ("repo_events", "repo_raw", "stg_repo_events", "agg_repos_by_language", "agg_repo_activity"):
        bq.delete_table(f"{PROJ}.{DS}.{t}", not_found_ok=True)
    storage.Client(project=PROJ).bucket(BUCKET).delete(force=True)
    print("teardown done")


if __name__ == "__main__":
    if os.environ.get("TEARDOWN") == "1":
        teardown()
    else:
        main()
