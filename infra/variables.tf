variable "subscription_id" {
  type = string
}
variable "environment_name" {
  type = string
  validation {
    condition     = can(regex("^[a-z0-9]([a-z0-9-]{0,48}[a-z0-9])?$", var.environment_name))
    error_message = "Use 1-50 lowercase alphanumeric/hyphen characters; no leading or trailing hyphen."
  }
}
variable "location" {
  type    = string
  default = "westeurope"
}
variable "image" {
  type        = string
  description = "Accessible Linux amd64 container image, preferably pinned by digest."
}
variable "owner" {
  type = string
  validation {
    condition     = length(trimspace(var.owner)) > 0
    error_message = "Owner is required; cleanup treats resources without it as invalid."
  }
}
variable "creation_time" {
  type        = string
  description = "Stable RFC3339 UTC timestamp supplied once by pipeline."
  validation {
    condition     = can(formatdate("YYYY", var.creation_time)) && endswith(var.creation_time, "Z")
    error_message = "Supply an RFC3339 UTC timestamp ending in Z, e.g. 2026-11-30T12:00:00Z."
  }
}
variable "ttl_hours" {
  type    = number
  default = 6
  validation {
    condition     = var.ttl_hours > 0 && floor(var.ttl_hours) == var.ttl_hours
    error_message = "TTL must be a positive integer."
  }
}
variable "pipeline_run_id" {
  type = string
  validation {
    condition     = length(trimspace(var.pipeline_run_id)) > 0
    error_message = "Pipeline run ID is required for ownership and cleanup."
  }
}
variable "source_revision" {
  type        = string
  description = "Git commit SHA under test, recorded in the run summary and Allure report."
  default     = "unknown"
}
variable "random_seed" {
  type    = number
  default = 42
}
variable "max_failures" {
  type    = number
  default = 0
  validation {
    condition     = var.max_failures >= 0 && floor(var.max_failures) == var.max_failures
    error_message = "Allowed failures must be a non-negative integer."
  }
}
variable "registry_server" {
  type    = string
  default = "ghcr.io"
}
variable "registry_username" {
  type        = string
  description = "Registry user for a private image; null for a public image."
  default     = null
}
variable "registry_password" {
  type      = string
  sensitive = true
  default   = null
  validation {
    condition     = var.registry_password == null || try(length(var.registry_password) > 0, false)
    error_message = "Registry password must be non-empty when supplied."
  }
}
