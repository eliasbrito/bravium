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

variable "security_group_sql_conn" {
  description = "ID do security group que possui as regras para conectar ao banco da Bravium"
  type    = string
}



# variable "owner_name" {
#   type    = string
#   default = "web"
# }

# variable "context_name" {
#   type    = string
#   default = "db"
# }

variable "chunk_size" {
  type    = string
  default = "60000" #testar em meio milhão
}

# DB EXTRACTION REPOSITORY
variable "ecr_db_extraction_repository_name" {
  type    = string
  default = "ecs-extraction"
}

variable "secrets_cred_name" {
  type    = string
  default = "ambev/conexao"
}

#ECS Variables

variable "docker_file_path" {
  type    = string
  default = "docker/Dockerfile.extraction"
}

# ECS CLUSTER
variable "ecs_cluster_name" {
  type    = string
  default = "ecs-extraction"
}


# ECS CLOUDWATCH
variable "ecs_log_group_name" {
  type    = string
  default = "ecs-extraction"
}

# ECS TASK DEFINITION
variable "ecs_task_definition_name" {
  type    = string
  default = "ecs-extraction"
}
variable "ecs_task_definition_memory" {
  type    = number
  default = 30720
}
variable "ecs_task_definition_cpu" {
  type    = number
  default = 4096
}
variable "ecs_task_definition_newtwork_mode" {
  type    = string
  default = "awsvpc"
}
variable "ecs_task_definition_requires_compatibilities" {
  type    = string
  default = "FARGATE"
}

### BUCKET NAME
variable "raw_bucket_prefix" {
  description = "Raw bucket name"
  type        = string
  default     = "raw"
}