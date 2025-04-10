######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
data "aws_caller_identity" "current" {}

data "aws_ssm_parameter" "ssm_param_support_bucket"{
  name = "/${module.workspace.environment}/support-bucket/arn"
} 

data "aws_ssm_parameter" "ssm_param_curated_bucket"{
  name = "/${module.workspace.environment}/curated-bucket/arn"
} 

data "aws_ssm_parameter" "ssm_param_cleaned_bucket"{
  name = "/${module.workspace.environment}/cleaned-bucket/arn"
} 

data "aws_ssm_parameter" "ssm_param_raw_bucket"{
  name = "/${module.workspace.environment}/raw-bucket/arn"
} 

data "aws_ssm_parameter" "ssm_param_support_bucket_name"{
  name = "/${module.workspace.environment}/support-bucket/name"
   
} 

data "aws_ssm_parameter" "ssm_param_cleaned_bucket_name"{
  name = "/${module.workspace.environment}/cleaned-bucket/name"
} 

data "aws_ssm_parameter" "ssm_param_curated_bucket_name"{
  name = "/${module.workspace.environment}/curated-bucket/name"
} 

data "aws_ssm_parameter" "ssm_param_raw_bucket_name"{
  name = "/${module.workspace.environment}/raw-bucket/name"
} 

data "aws_ssm_parameter" "ssm_dynamodb_config_table_name" {
  name  = "/${module.workspace.environment}/dynamodb-${var.dynamodb_table_name}/name"
 }

data "aws_ssm_parameter" "ssm_dynamodb_config_table_arn" {
  name  = "/${module.workspace.environment}/dynamodb-${var.dynamodb_table_name}/arn"
 }