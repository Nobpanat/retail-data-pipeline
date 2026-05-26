variable "project_id" {
  description = "GCP project ID where resources will be created."
  type        = string
}

variable "region" {
  description = "Default GCP region for regional resources."
  type        = string
  default     = "asia-southeast1"
}

variable "bigquery_location" {
  description = "BigQuery dataset location."
  type        = string
  default     = "asia-southeast1"
}

variable "environment" {
  description = "Environment name used for labels and resource naming."
  type        = string
  default     = "dev"
}

variable "service_account_key_file" {
  description = "Local path to a GCP service account JSON key file. Do not commit the key."
  type        = string
  sensitive   = true
}

variable "gcs_bucket_name" {
  description = "Globally unique GCS bucket name for raw and intermediate pipeline files."
  type        = string
}

variable "raw_dataset_id" {
  description = "BigQuery dataset for raw loaded source data."
  type        = string
  default     = "retail_raw"
}

variable "staging_dataset_id" {
  description = "BigQuery dataset for dbt staging models."
  type        = string
  default     = "retail_staging"
}

variable "mart_dataset_id" {
  description = "BigQuery dataset for dashboard-ready marts."
  type        = string
  default     = "retail_mart"
}

variable "labels" {
  description = "Common labels applied to supported GCP resources."
  type        = map(string)
  default = {
    app     = "retail-data-pipeline"
    managed = "terraform"
  }
}
