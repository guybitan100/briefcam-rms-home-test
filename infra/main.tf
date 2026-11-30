terraform {
  required_version = ">= 1.6.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}
provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}
locals {
  tags = {
    owner           = var.owner
    purpose         = "briefcam-rms-test"
    creation_time   = var.creation_time
    ttl_hours       = tostring(var.ttl_hours)
    pipeline_run_id = var.pipeline_run_id
  }
}
resource "azurerm_resource_group" "test" {
  name     = "rg-${var.environment_name}"
  location = var.location
  tags     = local.tags
}
resource "azurerm_container_group" "test" {
  name                = var.environment_name
  location            = azurerm_resource_group.test.location
  resource_group_name = azurerm_resource_group.test.name
  os_type             = "Linux"
  ip_address_type     = "None"
  restart_policy      = "Never"
  tags                = local.tags
  container {
    name   = "automation"
    image  = var.image
    cpu    = 2
    memory = 4
    environment_variables = {
      HEADLESS        = "true"
      OFFLINE         = "false"
      RANDOM_SEED     = tostring(var.random_seed)
      MAX_FAILURES    = tostring(var.max_failures)
      SOURCE_REVISION = var.source_revision
      PIPELINE_RUN_ID = var.pipeline_run_id
    }
  }
}
output "resource_group" {
  value = azurerm_resource_group.test.name
}
output "container_group" {
  value = azurerm_container_group.test.name
}
output "cleanup_tags" {
  description = "Exact tag set evaluated by rms.cleanup."
  value       = local.tags
}
