data "aws_ssm_parameter" "dynamodb_config_ingestion_tables_name" {
  name            = "/${terraform.workspace}/dynamodb-config-ingestion-tables/name"
  with_decryption = true
}
data "aws_ssm_parameter" "dynamodb_config_ingestion_tables_arn" {
  name            = "/${terraform.workspace}/dynamodb-config-ingestion-tables/arn"
  with_decryption = true
}
######################################################################################################################
# RESOURCE CONFIGURATION
######################################################################################################################
# ECS TASK DEFINITION 
resource "aws_ecs_task_definition" "ecs_task_definition" {
  family                   = "${module.workspace.organization}-${var.ecr_db_extraction_repository_name}-task-definition-${module.workspace.environment}"
  memory                   = var.ecs_task_definition_memory
  cpu                      = var.ecs_task_definition_cpu
  network_mode             = var.ecs_task_definition_newtwork_mode
  requires_compatibilities = ["${var.ecs_task_definition_requires_compatibilities}"]
  task_role_arn            = aws_iam_role.ecs_task_role.arn
  execution_role_arn       = aws_iam_role.ecs_execution_role.arn
  container_definitions    = <<TASK_DEFINITION
  [
    {
      "essential":true,
      "memory":${var.ecs_task_definition_memory},
      "name":"${module.workspace.organization}-${var.ecs_cluster_name}-${module.workspace.environment}",
      "cpu":${var.ecs_task_definition_cpu},
      "image":"${aws_ecr_repository.aws_ecr_db_extraction_repository.repository_url}:latest",
      "environment": [
          {"name": "RAW_BUCKET_NAME","value":"${data.aws_ssm_parameter.ssm_param_raw_bucket_name.value}"},
          {"name": "REGION", "value":"${var.aws_region}"},
          {"name": "SECRET_NAME", "value": "${var.secrets_cred_name}"},
          {"name": "SOURCE_NAME", "value": "${var.source_name}"},
          {"name": "OWNER_NAME", "value": "${var.owner_name}"}, 
          {"name": "CONTEXT_NAME", "value": "${var.context_name}"},
          {"name": "DYNAMO_TABLE_NAME_CONFIG_INGESTION", "value": "${data.aws_ssm_parameter.dynamodb_config_ingestion_tables_name.value}"}                
        ],
      "logConfiguration":{
      "logDriver":"awslogs",
      "options":{
          "awslogs-group":"${module.workspace.organization}-${var.ecs_log_group_name}-log-${module.workspace.environment}",
          "awslogs-region":"${var.aws_region}",
          "awslogs-create-group":"true",
          "awslogs-stream-prefix":"${module.workspace.environment}"
      }
      }
    }
  ]
  TASK_DEFINITION
}

# ECS - CLUSTER
module "ecs_cluster" {
  source             = "../../../modules/ecs"
  aws_region         = var.aws_region
  ecs_log_group_name = var.ecs_log_group_name
  ecs_cluster_name   = var.ecs_cluster_name
}

######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################
# CLUSTERS
resource "aws_ssm_parameter" "ssm_param_ecs" {
  name  = "/${module.workspace.environment}/${var.ecs_cluster_name}/arn"
  type  = "String"
  value = module.ecs_cluster.ecs_cluster_arn
}
resource "aws_ssm_parameter" "ssm_param_ecs_name" {
  name  = "/${module.workspace.environment}/${var.ecs_cluster_name}/name"
  type  = "String"
  value = "${module.workspace.organization}-${var.ecs_cluster_name}-${module.workspace.environment}"
}
# TASK DEFINITION
resource "aws_ssm_parameter" "aws_ecs_task_definition" {
  name  = "/${module.workspace.environment}/${var.ecs_cluster_name}-task-definition/arn"
  value = aws_ecs_task_definition.ecs_task_definition.arn
  type  = "String"
}

# TASK DEFINITION - EXECUTION ROLE
resource "aws_ssm_parameter" "aws_ecs_task_definition_execution_role_arn" {
  name  = "/${module.workspace.environment}/${var.ecs_cluster_name}-execution-task-definition-role/arn"
  value = aws_iam_role.ecs_execution_role.arn
  type  = "String"
}
resource "aws_ssm_parameter" "aws_ecs_task_definition_execution_role_name" {
  name  = "/${module.workspace.environment}/${var.ecs_cluster_name}-execution-task-definition-role/name"
  value = aws_iam_role.ecs_execution_role.name
  type  = "String"
}

# TASK DEFINITION - TASK ROLE
resource "aws_ssm_parameter" "aws_ecs_task_definition_task_role_arn" {
  name  = "/${module.workspace.environment}/${var.ecs_cluster_name}-task-task-definition-role/arn"
  value = aws_iam_role.ecs_task_role.arn
  type  = "String"
}
resource "aws_ssm_parameter" "aws_ecs_task_definition_task_role_name" {
  name  = "/${module.workspace.environment}/${var.ecs_cluster_name}-task-task-definition-role/name"
  value = aws_iam_role.ecs_task_role.name
  type  = "String"
}