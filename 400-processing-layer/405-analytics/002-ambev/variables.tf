#######################################################################################
# Variables
#######################################################################################
variable "aws_region" {
  description = "The AWS region to work in"
  type        = string
  default     = "us-east-1"
}

variable "source_name" {
  type    = string
  default = "ambev"
}

variable "ecs_log_group_name" {
  type    = string
  default = "ecs-redshift-load-ambev"
}

variable "ecr_redshift_load_ambev_repository_name" {
  type    = string
  default = "ecs-redshift-load-ambev"
}

variable "secrets_cred_name" {
  type    = string
  default = "ambev/conexao"
}

#ECS Variables

variable "docker_file_path" {
  type    = string
  default = "docker/Dockerfile.redshift_load"
}

# ECS CLUSTER
variable "ecs_cluster_name" {
  type    = string
  default = "ecs-redshift-load-ambev"
}

# ECS TASK DEFINITION
variable "ecs_task_definition_name" {
  type    = string
  default = "ecs-redshift-load-ambev"
}
variable "ecs_task_definition_memory" {
  type    = number
  default = 4096
}
variable "ecs_task_definition_cpu" {
  type    = number
  default = 2048
}
variable "ecs_task_definition_newtwork_mode" {
  type    = string
  default = "awsvpc"
}
variable "ecs_task_definition_requires_compatibilities" {
  type    = string
  default = "FARGATE"
}

variable "redshift_external_schema_ambev" {
  description = "Sets the name of the schema where the external tables will be created"
  type        = string
}

variable "redshift_schema_ambev" {
  description = "Sets the name of the schema where the redshift tables will be created"
  type        = string
}

variable dynamodb_pk_value {
  description = "PK value"
  type        = string
  default     = "parameters#dl"
}