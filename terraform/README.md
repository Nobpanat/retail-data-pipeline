# Terraform

This directory defines the GCP infrastructure for the retail data pipeline.

## Resources

- GCS bucket for raw and intermediate pipeline files
- BigQuery raw dataset
- BigQuery staging dataset
- BigQuery mart dataset for Data Studio

## Setup

Create a service account key in GCP and store it outside git, for example:

```text
secrets/gcp-service-account.json
```

Create a local tfvars file:

```bash
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` with your project ID, bucket name, and service account key path.

## Commands

```bash
terraform init
terraform fmt
terraform validate
terraform plan -var-file=terraform.tfvars
terraform apply -var-file=terraform.tfvars
```

## Security Notes

Do not commit:

- `terraform.tfvars`
- service account JSON keys
- `.terraform/`
- Terraform state files

