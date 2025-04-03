######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
data "aws_caller_identity" "current" {}
data "aws_ssm_parameter" "ssm_param_raw_bucket_arn"{
    name =  "/${module.workspace.environment}/${var.raw_bucket_prefix}-bucket/arn"
          
} 
data "aws_ssm_parameter" "ssm_param_raw_bucket_name"{
    name =  "/${module.workspace.environment}/${var.raw_bucket_prefix}-bucket/name"
} 

# data "aws_ssm_parameter" "private_subnet_0" {
#   name = "/${module.workspace.environment}/public-subnet-0/id"
# }

# data "aws_ssm_parameter" "private_subnet_1" {
#   name = "/${module.workspace.environment}/public-subnet-1/id"
# }
data "aws_ssm_parameter" "private_subnets" {
  count           = 2
  name            = "/${module.workspace.environment}/private-subnet-${count.index}/id"
  with_decryption = true
}