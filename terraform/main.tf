locals {
  common_labels = merge(
    var.labels,
    {
      environment = var.environment
    }
  )
}

resource "google_storage_bucket" "data_lake" {
  name                        = var.gcs_bucket_name
  location                    = var.region
  force_destroy               = false
  uniform_bucket_level_access = true
  labels                      = local.common_labels

  versioning {
    enabled = true
  }
}

resource "google_bigquery_dataset" "raw" {
  dataset_id                 = var.raw_dataset_id
  friendly_name              = "Retail Raw"
  description                = "Raw PostgreSQL extracts loaded from the retail source database."
  location                   = var.bigquery_location
  delete_contents_on_destroy = false
  labels                     = local.common_labels
}

resource "google_bigquery_dataset" "staging" {
  dataset_id                 = var.staging_dataset_id
  friendly_name              = "Retail Staging"
  description                = "Cleaned and standardized dbt staging models."
  location                   = var.bigquery_location
  delete_contents_on_destroy = false
  labels                     = local.common_labels
}

resource "google_bigquery_dataset" "mart" {
  dataset_id                 = var.mart_dataset_id
  friendly_name              = "Retail Mart"
  description                = "Dashboard-ready retail analytics models for Data Studio."
  location                   = var.bigquery_location
  delete_contents_on_destroy = false
  labels                     = local.common_labels
}
