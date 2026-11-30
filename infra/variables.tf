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
}
variable "creation_time" {
  type        = string
  description = "Stable RFC3339 UTC timestamp supplied once by pipeline."
  validation {
    condition     = can(formatdate("YYYY", var.creation_time))
    error_message = "Supply an RFC3339 timestamp."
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
}
