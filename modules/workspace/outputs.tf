######################################################################################################################
# OUTPUTS
######################################################################################################################
output "name" {
  value = local.name
}

output "prefix_name" {
  value = "bravium-dl"
}

output "context" {
  value = local.context
}

output "organization" {
  value = var.organization
}

output "environment" {
  value = local.environment
}

output "default_tags" {
  value = {
    "${var.organization}/context"        = local.context
    "${var.organization}/environment"    = local.environment
    "${var.organization}/provisioned-by" = "terraform"
    "${var.organization}/project"        = "bravium-dl"
  }
}
