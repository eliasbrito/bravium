######################################################################################################################
# VARIABLES
######################################################################################################################
variable "aws_region" {
  description = "The AWS region to work in"
  type        = string
  default     = "us-east-1"
}
# ECS CLUSTER
variable "ecs_cluster_name" {
  type    = string
  default = "ecs-extraction"
}

variable "security_group_sql_conn" {
  description = "ID do security group que possui as regras para conectar ao banco da Bravium"
  type    = string
}

