######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
data "aws_caller_identity" "current" {}

# data "aws_ssm_parameter" "ssm_param_bronze_bucket_arn" {
#   name = "/${module.workspace.environment}/1bronze-bucket/arn"
# }
# data "aws_ssm_parameter" "ssm_param_bronze_bucket_name" {
#   name = "/${module.workspace.environment}/1bronze-bucket/name"
# }

data "aws_ssm_parameter" "ssm_param_raw_bucket_arn"{
    name =  "/${module.workspace.environment}/${var.raw_bucket_prefix}-bucket/arn"
          
} 
data "aws_ssm_parameter" "ssm_param_raw_bucket_name"{
    name =  "/${module.workspace.environment}/${var.raw_bucket_prefix}-bucket/name"
} 



# data "aws_ssm_parameter" "private_subnet_0" {
#   name = "/${module.workspace.environment}/private-subnet-0/id"
# }

# data "aws_ssm_parameter" "private_subnet_1" {
#   name = "/${module.workspace.environment}/private-subnet-1/id"
# }

data "aws_ssm_parameter" "private_subnet_0" {
  name = "/${module.workspace.environment}/public-subnet-0/id"
}

data "aws_ssm_parameter" "private_subnet_1" {
  name = "/${module.workspace.environment}/public-subnet-1/id"
}

# data "aws_ssm_parameter" "private_subnet_2" {
#   name = "/${module.workspace.environment}/private-subnet-2/id"
# }

# data "aws_ssm_parameter" "lambda_db_extraction_sg_id" {
#   name = "/${module.workspace.environment}/lambda-extraction-sg/id"
# }
