# guided-marvel-Repo-DE
# Marvel Movies ETL

**Project**: Marvel Movies ETL — scrape, clean, and store Marvel Cinematic Universe movie data (movies, actors, characters, IMDb ratings).

**Short description**
This repo contains an end-to-end ETL pipeline that pulls Marvel movie data (all phases) from Wikipedia and OMDb API, cleans and normalizes the data, stores cleaned data in an AWS S3 bucket, and runs/testing using AWS Lambda. The code was developed and tested in a local environment and deployed to AWS Lambda for scheduled/triggered runs.

---

## Table of Contents

* [Project Overview](#project-overview)
* [Data Sources](#data-sources)
* [What this repo contains](#what-this-repo-contains)
* [Folder structure](#folder-structure)
* [Environment setup](#environment-setup)
* [How it works (pipeline flow)](#how-it-works-pipeline-flow)
* [Usage / Run locally](#usage--run-locally)
* [Deploy to AWS Lambda](#deploy-to-aws-lambda)
* [S3 layout](#s3-layout)
* [Data schema](#data-schema)
* [Testing](#testing)
* [Troubleshooting & tips](#troubleshooting--tips)
* [Contributing](#contributing)
* [License & Contact](#license--contact)

---

## Project Overview

This project automates collection and storage of MCU movie metadata:

* Scrapes film lists and cast/character tables from Wikipedia.
* Enriches records with IMDb ratings and other metadata via the OMDb API.
* Performs cleaning, normalization, and validation.
* Stores final CSV/Parquet files in an AWS S3 bucket.
* The ETL runs inside an AWS Lambda function (or locally for development).

## Data Sources

* **Wikipedia** — lists of Marvel Cinematic Universe films, cast tables, character names.
* **OMDb API** — additional metadata and IMDb ratings. (Requires an OMDb API key.)

> Note: Wikipedia scraping respects robots.txt and page structure may change. If scraping fails, consult the specific Wikipedia page HTML and update selectors.

## What this repo contains

* ETL scripts (Python) to scrape, enrich, clean and upload to S3.
* Lambda handler for production runs.
* Requirements file for dependencies.
* Infrastructure / deployment helper (SAM template or deployment script).
* Tests for core cleaning/parsing logic.
* Documentation (this README).

---

## Folder structure

```
.
├── README.md
├── requirements.txt
├── src/
│   ├── lambda_handler.py        # AWS Lambda entrypoint
│   
├── examples/
│   └── sample_output.csv
└── .gitignore
```

---

## Environment setup (local dev)

1. Clone repo:

```bash
git clone <repo-url>
cd <repo>
```

2. Create virtual environment and install:

```bash
python -m venv .venv
source .venv/bin/activate          # macOS/Linux
# .venv\Scripts\activate           # Windows PowerShell
pip install -r requirements.txt
```

3. Required environment variables (use `.env` or your system env):

```
OMDB_API_KEY=your_omdb_api_key
AWS_PROFILE=your_aws_profile      # optional if using profiles
S3_BUCKET=your-target-s3-bucket


---

## How it works (pipeline flow)

1. **Scrape Wikipedia**:  fetches MCU film pages and extracts tables with cast, release dates, etc.
2. **Enrich via OMDb**: For each movie, `omdb_client.py` fetches IMDb rating and other fields.
3. **Clean & Normalize**:  standardizes field names, parses dates, deduplicates cast entries, and validates types.
4. **Write local**: export CSV or Parquet to `/tmp` (for Lambda) or `examples/` (local).
5. **Upload to S3**:  writes cleaned files to S3, with partitioning by release year/phase if desired.
6. **Lambda**: `lambda_handler.py` wires everything, suitable for scheduled runs (CloudWatch Events).

---
---

## Data schema (example)

`movies` table (CSV/Parquet)

* `movie_id` (string) — unique id (e.g., imdbID or custom)
* `title` (string)
* `release_date` (date)
* `phase` (string) — Phase 1/2/3/4...
* `imdb_rating` (float)
* `imdb_votes` (int)
* `runtime_minutes` (int)
* `genres` (array/string)
* `cast` (array of objects or delimited string) — actor / character pairs
* `source_url` (string) — wikipedia page
* `ingest_ts` (timestamp)

`cast` (if normalized into separate file)

* `movie_id`, `actor_name`, `character_name`, `billing_order`

---



## Troubleshooting & tips

* **Wikipedia structure changes**: If scraper fails, open the relevant Wikipedia page and inspect table/class names. Update selectors in `scraper.py`.
* **OMDb rate limits**: OMDb may throttle API calls. Implement retry/backoff and caching of retrieved movie details.
* **Encoding issues**: Use UTF-8 when writing CSV; prefer Parquet for typed storage.
* **Large runs in Lambda**: For heavy processing, consider using AWS Batch, Fargate, or AWS Glue instead of Lambda due to execution time limits.
* **Secret management**: Do **not** hardcode `OMDB_API_KEY`. Use AWS Secrets Manager, Parameter Store, or environment variables set via deployment.

---

