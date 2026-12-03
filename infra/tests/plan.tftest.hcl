# Offline infrastructure tests: `terraform test` with a mocked azurerm provider.
# No Azure account or credentials are needed; CI runs these on every push.
#   terraform -chdir=infra init -backend=false && terraform -chdir=infra test

mock_provider "azurerm" {}

variables {
  subscription_id  = "00000000-0000-0000-0000-000000000000"
  environment_name = "rms-run-101"
  image            = "ghcr.io/example/milestone-rms@sha256:0000000000000000000000000000000000000000000000000000000000000000"
  owner            = "rms"
  creation_time    = "2026-11-30T12:00:00Z"
  ttl_hours        = 6
  pipeline_run_id  = "101-1"
  source_revision  = "0123456789abcdef0123456789abcdef01234567"
}

run "every_resource_carries_the_cleanup_tag_contract" {
  command = plan

  assert {
    condition = alltrue([for t in [
      azurerm_resource_group.test.tags,
      azurerm_container_group.test.tags,
      azurerm_storage_account.artifacts.tags,
      ] : t == tomap({
        owner           = "rms"
        purpose         = "milestone-rms-test"
        creation_time   = "2026-11-30T12:00:00Z"
        ttl_hours       = "6"
        pipeline_run_id = "101-1"
    })])
    error_message = "Resources must carry exactly the five tags rms.cleanup reads."
  }
}

run "naming_and_isolation_follow_the_environment_name" {
  command = plan

  assert {
    condition     = azurerm_resource_group.test.name == "rg-rms-run-101" && azurerm_container_group.test.name == "rms-run-101"
    error_message = "Resource names must derive from environment_name."
  }
  assert {
    condition     = can(regex("^strms[0-9a-f]{16}$", azurerm_storage_account.artifacts.name))
    error_message = "Storage account name must be a valid, deterministic 21-character name."
  }
}

run "container_is_private_one_shot_and_traceable" {
  command = plan

  assert {
    condition     = azurerm_container_group.test.ip_address_type == "None" && azurerm_container_group.test.restart_policy == "Never"
    error_message = "The automation container must have no public IP and must not restart."
  }
  assert {
    condition     = azurerm_container_group.test.container[0].environment_variables["SOURCE_REVISION"] == var.source_revision && azurerm_container_group.test.container[0].environment_variables["PIPELINE_RUN_ID"] == "101-1"
    error_message = "The run must be traceable to its commit and pipeline run."
  }
  assert {
    condition     = azurerm_container_group.test.container[0].volume[0].mount_path == "/artifacts"
    error_message = "Artifacts must be written to the persistent share."
  }
  assert {
    condition     = length(azurerm_container_group.test.image_registry_credential) == 0
    error_message = "No registry credential is configured unless a username is given."
  }
}

run "storage_is_hardened" {
  command = plan

  assert {
    condition     = azurerm_storage_account.artifacts.min_tls_version == "TLS1_2" && azurerm_storage_account.artifacts.https_traffic_only_enabled && !azurerm_storage_account.artifacts.allow_nested_items_to_be_public
    error_message = "Artifact storage must enforce TLS 1.2, HTTPS only and no public blobs."
  }
}

run "private_registry_credential_is_wired" {
  command = plan

  variables {
    registry_username = "ci"
    registry_password = "short-lived-token"
  }

  assert {
    condition     = length(azurerm_container_group.test.image_registry_credential) == 1
    error_message = "A registry username must add an image registry credential."
  }
}

run "rejects_unsafe_inputs" {
  command = plan

  variables {
    environment_name = "Bad_Name-"
    creation_time    = "2026-11-30T12:00:00+02:00"
    ttl_hours        = 1.5
    owner            = " "
    pipeline_run_id  = ""
    max_failures     = -1
  }

  expect_failures = [
    var.environment_name,
    var.creation_time,
    var.ttl_hours,
    var.owner,
    var.pipeline_run_id,
    var.max_failures,
  ]
}
