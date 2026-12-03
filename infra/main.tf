terraform {
  required_version = ">= 1.7.0" # mock_provider in `terraform test`
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.15"
    }
  }
  # Partial backend: the pipeline supplies the storage account and a per-run
  # state key at `terraform init -backend-config=...`. Blob leases lock state.
  # `terraform init -backend=false` (local validation, CI checks) skips it.
  backend "azurerm" {}
}

provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
  # Authentication comes from the environment (ARM_USE_OIDC / ARM_CLIENT_ID /
  # ARM_TENANT_ID in CI): no client secret is ever stored.
  storage_use_azuread = true
}

locals {
  tags = {
    owner           = var.owner
    purpose         = "milestone-rms-test"
    creation_time   = var.creation_time
    ttl_hours       = tostring(var.ttl_hours)
    pipeline_run_id = var.pipeline_run_id
  }
  # Globally unique, 3-24 lowercase alphanumerics, stable for one environment name.
  storage_account_name = "strms${substr(md5(var.environment_name), 0, 16)}"
}

resource "azurerm_resource_group" "test" {
  name     = "rg-${var.environment_name}"
  location = var.location
  tags     = local.tags
}

# Run evidence (JUnit, logs, screenshots, Allure) outlives the container: it is
# written to an Azure Files share that the pipeline downloads before destroy.
# Accepted risk AZU-0012 (no network deny rule): ACI without VNet integration and
# the hosted CI runner both reach the share over the public endpoint. The account
# is TLS 1.2/HTTPS only, has no public blobs, lives for one run and is destroyed
# with it. Production fix: VNet-integrated ACI plus a storage private endpoint.
#trivy:ignore:AZU-0012
resource "azurerm_storage_account" "artifacts" {
  name                            = local.storage_account_name
  resource_group_name             = azurerm_resource_group.test.name
  location                        = azurerm_resource_group.test.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  allow_nested_items_to_be_public = false
  tags                            = local.tags
}

resource "azurerm_storage_share" "artifacts" {
  name               = "artifacts"
  storage_account_id = azurerm_storage_account.artifacts.id
  quota              = 1
}

resource "azurerm_container_group" "test" {
  name                = var.environment_name
  location            = azurerm_resource_group.test.location
  resource_group_name = azurerm_resource_group.test.name
  os_type             = "Linux"
  ip_address_type     = "None"
  restart_policy      = "Never"
  tags                = local.tags

  # Private registry pull. The password is sensitive and short-lived in CI
  # (the job's GITHUB_TOKEN for GHCR); omit the username for a public image.
  dynamic "image_registry_credential" {
    for_each = var.registry_username == null ? [] : [var.registry_server]
    content {
      server   = image_registry_credential.value
      username = var.registry_username
      password = var.registry_password
    }
  }

  container {
    name   = "automation"
    image  = var.image
    cpu    = 2
    memory = 4
    environment_variables = {
      HEADLESS        = "true"
      OFFLINE         = "false"
      ARTIFACT_DIR    = "/artifacts"
      RANDOM_SEED     = tostring(var.random_seed)
      MAX_FAILURES    = tostring(var.max_failures)
      SOURCE_REVISION = var.source_revision
      PIPELINE_RUN_ID = var.pipeline_run_id
    }
    volume {
      name                 = "artifacts"
      mount_path           = "/artifacts"
      share_name           = azurerm_storage_share.artifacts.name
      storage_account_name = azurerm_storage_account.artifacts.name
      storage_account_key  = azurerm_storage_account.artifacts.primary_access_key
    }
  }
}

output "resource_group" {
  value = azurerm_resource_group.test.name
}

output "container_group" {
  value = azurerm_container_group.test.name
}

output "storage_account" {
  value = azurerm_storage_account.artifacts.name
}

output "artifact_share" {
  value = azurerm_storage_share.artifacts.name
}

output "cleanup_tags" {
  description = "Exact tag set evaluated by rms.cleanup."
  value       = local.tags
}
