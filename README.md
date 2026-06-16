# Retail Data Pipeline

End-to-end retail data pipeline for simulated e-commerce transactions using PostgreSQL, GCS, BigQuery, dbt, Airflow, Terraform, and Data Studio.

## Project Overview

This project builds a complete data engineering workflow around the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce/data).

The original Olist CSV files are used as historical seed data for a PostgreSQL source database. The project then simulates new daily retail transactions, extracts them to a cloud data lake, loads them into BigQuery, transforms them with dbt, and exposes a dashboard-ready mart table for Data Studio.

The pipeline covers:

- Local source database setup with PostgreSQL
- Historical data seeding from CSV files
- Daily transaction simulation
- Incremental extraction to GCS as Parquet
- Raw warehouse loading in BigQuery
- dbt staging, marts, and data tests
- Airflow orchestration
- Terraform-managed GCP infrastructure
- Data Studio dashboard reporting

## Problem Description

Retail transaction data usually starts as operational tables such as orders, order items, payments, reviews, products, customers, and sellers. These tables are useful for source systems, but they are not ready for analytics because reporting queries need cleaned data, reliable batch loading, tested transformations, and dashboard-friendly metrics.

This project solves that by turning source-like transactional data into a tested analytics layer:

- PostgreSQL represents the operational source system.
- GCS stores extracted Parquet files by batch date.
- BigQuery raw tables preserve ingested batches with load metadata.
- dbt staging models clean and deduplicate source-shaped data.
- dbt mart models create dimension, fact, and dashboard-ready tables.
- Airflow runs the daily workflow in the correct order.
- Data Studio connects to `retail_mart.obt_sales` for business reporting.

The final output is a BI-ready sales table that supports date filtering, sales trend analysis, order status tracking, product category analysis, delivery performance, and geography-based reporting.

## Architecture

![Architecture](images/overall-architecture.jpg)

Daily orchestration:

![Airflow DAG](images/airflow-dags.jpg)

Data layers / dbt model design:

![Data layers and dbt model design](images/dbt-model-design.jpg)

Star schema / mart design:

![Star schema](images/star-schema.jpg)

`retail_mart.obt_sales` is partitioned by `order_purchase_date` and clustered by common dashboard filters such as customer state, seller state, and product category.

## Technology

| Area | Tools |
| --- | --- |
| Language | Python |
| Dependency management | uv |
| Local services | Docker Compose |
| Source database | PostgreSQL |
| Database admin UI | pgAdmin |
| Orchestration | Apache Airflow |
| Infrastructure as code | Terraform |
| Cloud storage | Google Cloud Storage |
| Warehouse | BigQuery |
| Transformation | dbt-bigquery |
| File format | Parquet with Snappy compression |
| Dashboard | Data Studio |

## Project Structure

```text
.
├── airflow/
│   ├── dags/                         # Airflow DAG definitions
│   ├── logs/                         # Local Airflow logs, ignored except .gitkeep
│   └── plugins/                      # Airflow plugin folder
├── data/raw/                         # Olist CSV files, ignored by git
├── dbt/
│   ├── dbt_project.yml               # dbt project config
│   ├── profiles.yml                  # dbt BigQuery profile
│   └── models/
│       ├── staging/olist/            # Cleaned source-shaped staging views
│       └── marts/core/               # Dimension, fact, and OBT mart models
├── docker/
│   ├── airflow/                      # Airflow image dependencies
│   └── pgadmin/                      # pgAdmin server registration
├── scripts/
│   ├── config.py                     # Shared environment config
│   ├── extract/                      # PostgreSQL to GCS Parquet extraction
│   ├── load/                         # GCS manifest and BigQuery raw loading
│   ├── ops/                          # Operational rebuild/backfill scripts
│   ├── seed/                         # Initial Olist CSV seed loader
│   └── simulate/                     # Daily transaction simulator
├── sql/
│   ├── 01_create_schema.sql          # PostgreSQL source schema
│   ├── 02_create_indexes.sql         # Source database indexes
│   └── 03_validate_source_counts.sql # Source validation checks
├── terraform/                        # GCP infrastructure definition
├── docker-compose.yml                # Local PostgreSQL, pgAdmin, and Airflow stack
├── pyproject.toml                    # Python project dependencies
├── uv.lock                           # Locked Python dependency versions
└── README.md
```

## Dashboard

The dashboard has been built in Data Studio using the BigQuery mart table:

```text
retail_mart.obt_sales
```

Dashboard link: https://datastudio.google.com/reporting/fc34a257-ef90-4133-a199-41f2a273f8d2

This table is designed as a dashboard-ready one big table. It joins order item facts with customer, seller, product, payment, delivery, and review fields so Data Studio does not need to join multiple source tables directly.

The dashboard contains two pages.

Page 1: `Retail Sales & Delivery Performance Dashboard`

![dashboard-overview](images/dashboard-overview.png)

This page provides a daily overview of sales, orders, delivery performance, and customer reviews.

Filters:

- Date range
- Customer State
- Seller State
- Product Category
- Order Status
- Late Delivery

KPI cards:

- Total Revenue
- Total Orders
- Order Items
- Avg Delivery
- Avg Review

Charts:

- Daily Revenue Trend
- Daily Orders Trend
- Top Categories by Revenue
- Revenue by Customer State
- Orders by Status
- Late Delivery Rate by Day

Page 2: `Detailed Performance Analysis`

![dashboard-detail](images/dashboard-detail.png)

This page provides a detailed breakdown of revenue, orders, delivery performance, and review score by product category and seller state.

Filters:

- Product Category
- Seller State
- Customer State
- Late Delivery

Main table:

- `Category & Seller Performance`

Table fields:

- Product Category
- Seller State
- Revenue
- Orders
- Order Items
- Avg Delivery
- Avg Review
- Late Delivery Rate

## Reproducibility Guide

These steps describe how to reproduce the project from a fresh local setup.

### 1. Prerequisites

Install:

- Docker and Docker Compose
- uv
- Terraform
- Google Cloud SDK or a GCP service account key with access to GCS and BigQuery

### 2. GCP Setup and Service Account

Create a new GCP project or use an existing project. Billing must be enabled for the project because the pipeline uses BigQuery and GCS.

Enable these APIs in the GCP project:

```text
BigQuery API
Cloud Storage API
```

Create a service account for this project, for example:

```text
retail-data-pipeline-sa
```

Grant the service account these roles:

```text
BigQuery Admin
Storage Admin
```

Generate and download a JSON key file for the service account.

Place the key file at:

```text
secrets/gcp-service-account.json
```

Create the folder if it does not exist:

```bash
mkdir -p secrets
```

Critical: `secrets/` is gitignored. Never commit or share the service account JSON key.

This project uses the same key in two places:

```text
.env:
GCP_SERVICE_ACCOUNT_KEY_FILE=secrets/gcp-service-account.json

terraform/terraform.tfvars:
service_account_key_file = "../secrets/gcp-service-account.json"
```

The paths are different because `.env` is read from the project root, while Terraform commands are run inside the `terraform/` directory.

### 3. Environment Setup

Install Python dependencies:

```bash
uv sync
```

Create a local environment file:

```bash
cp .env.example .env
```

Edit `.env` with your local and GCP values:

```text
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
GCS_BUCKET_NAME=<your-gcs-bucket>
GCP_PROJECT_ID=<your-gcp-project-id>
GCP_SERVICE_ACCOUNT_KEY_FILE=secrets/gcp-service-account.json
```

Local scripts and Docker Compose read values from `.env`.

### 4. Prepare GCP Infrastructure

Create Terraform variables:

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars`, then run:

```bash
terraform init
terraform fmt
terraform validate
terraform plan -var-file=terraform.tfvars
terraform apply -var-file=terraform.tfvars
cd ..
```

Terraform creates the GCS bucket and BigQuery datasets used by the pipeline.

### 5. Prepare Source Data

Place the Olist CSV files in:

```text
data/raw/
```

Expected files:

```text
olist_customers_dataset.csv
olist_geolocation_dataset.csv
olist_order_items_dataset.csv
olist_order_payments_dataset.csv
olist_order_reviews_dataset.csv
olist_orders_dataset.csv
olist_products_dataset.csv
olist_sellers_dataset.csv
product_category_name_translation.csv
```

### 6. Start PostgreSQL

Start the source database and pgAdmin:

```bash
docker compose up -d postgres pgadmin
```

Useful local URLs:

- pgAdmin: `http://localhost:5050`

Check containers:

```bash
docker compose ps postgres pgadmin
```

### 7. Seed PostgreSQL Source Data

Load the CSV files into PostgreSQL:

```bash
uv run python -m scripts.seed.load_olist_to_postgres
```

Validate source counts and relationships:

```bash
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /sql/03_validate_source_counts.sql'
```

### 8. Run an Initial Full Refresh

Extract all source tables to GCS:

```bash
uv run python -m scripts.extract.postgres_to_gcs --date 2026-05-25 --full-refresh
```

Load the full refresh into BigQuery raw:

```bash
uv run python -m scripts.load.gcs_to_bigquery --date 2026-05-25 --extract-mode full_refresh
```

Build dbt staging and mart models:

```bash
uv run dotenv -f .env run -- dbt build --project-dir dbt --profiles-dir dbt
```

### 9. Start and Run the Daily Pipeline with Airflow

Start Airflow after the source data and initial warehouse load are ready:

```bash
docker compose up --build airflow-init
docker compose up -d --build airflow-api-server airflow-scheduler airflow-dag-processor
```

Open Airflow:

```text
http://localhost:8080
```

Default Airflow login from `.env.example`:

- Username: `airflow`
- Password: `airflow`

The Airflow DAG is:

```text
retail_daily_source_simulation
```

It runs the daily chain:

```text
generate_daily_transactions
  -> extract_postgres_to_gcs
  -> load_gcs_to_bigquery_raw
  -> run_dbt_build
```

Check that Airflow can see the DAG:

```bash
docker compose exec -T airflow-scheduler airflow dags list
docker compose exec -T airflow-scheduler airflow tasks list retail_daily_source_simulation
```

Trigger the DAG from the Airflow UI, or from the CLI:

```bash
docker compose exec -T airflow-scheduler airflow dags trigger retail_daily_source_simulation
```

The DAG uses Airflow's logical date through `{{ ds }}` as the business date passed to each script.

### 10. Run One Daily Batch Manually

The Airflow DAG is the main daily entrypoint. The individual scripts can also be run manually for debugging or one-off checks.

Generate one simulated daily batch:

```bash
uv run python -m scripts.simulate.generate_daily_transactions --date 2026-06-10
```

Extract the daily batch to GCS:

```bash
uv run python -m scripts.extract.postgres_to_gcs --date 2026-06-10
```

Load the daily batch into BigQuery raw:

```bash
uv run python -m scripts.load.gcs_to_bigquery --date 2026-06-10 --extract-mode daily
```

Rebuild dbt models:

```bash
uv run dotenv -f .env run -- dbt build --project-dir dbt --profiles-dir dbt
```

### 11. Rebuild a Date Range

For local development or backfill after changing pipeline logic, rebuild an inclusive date range:

```bash
uv run python -m scripts.ops.rebuild_daily_pipeline --start-date 2026-05-25 --end-date 2026-06-10
```

This runs simulation, GCS extraction, BigQuery raw loading for each date, and then runs dbt once at the end.

### 12. Connect the Dashboard

In Data Studio, connect to BigQuery and select:

```text
Project: <your-gcp-project-id>
Dataset: retail_mart
Table: obt_sales
```

Use `order_purchase_date` as the main date range dimension.

## Data Quality and Reliability

- GCS extracts include a `manifest.json` with table-level row counts and file locations.
- BigQuery loading validates loaded row counts against the manifest.
- Raw BigQuery tables are partitioned by `_extract_date`.
- `obt_sales` is partitioned by `order_purchase_date` for dashboard filtering.
- dbt tests validate key fields, uniqueness, not-null constraints, and relationships.
- The simulator supports `--replace` for recreating a daily batch safely.
- The date range rebuild script is useful when local logic changes need to be applied to historical simulated batches.
