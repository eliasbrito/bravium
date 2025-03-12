######################################################################################################################
# VARIABLES
######################################################################################################################
variable "workspace_name" {
  type        = string
  description = "The name of workspace"
}

variable "organization" {
  type    = string
  default = "bravium-dl"
}

variable "context" {
  type    = string
  default = ""
}