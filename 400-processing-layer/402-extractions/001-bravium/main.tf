######################################################################################################################
# DATA INPUT CONFIGURATION -  
######################################################################################################################

data "aws_caller_identity" "current" {}

data "aws_ssm_parameter" "vpc_id" {
  name = "/${module.workspace.environment}/vpc/id"
}

data "aws_ssm_parameter" "private_subnets" {
  count           = 2
  name            = "/${module.workspace.environment}/private-subnet-${count.index}/id"
  with_decryption = true
}

data "aws_ssm_parameter" "ssm_param_raw_bucket_arn"{
    name =  "/${module.workspace.environment}/${var.raw_bucket_prefix}-bucket/arn"
          
} 
data "aws_ssm_parameter" "ssm_param_raw_bucket_name"{
    name =  "/${module.workspace.environment}/${var.raw_bucket_prefix}-bucket/name"
} 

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
resource "aws_lambda_layer_version" "aws_pyodbc_layer" {
  filename   = "src/lambda-layer/pyodbc-mssql-python-3.11-arm64.zip"
  layer_name = "${module.workspace.organization}-${module.workspace.environment}-pyodbc-layer"
  compatible_architectures = ["arm64"]
  compatible_runtimes = ["python3.11"]
}
resource "aws_lambda_layer_version" "aws_wrangler_layer" {
  filename   = "src/lambda-layer/awswrangler-layer-3.7.2-py3.11-arm64.zip"
  layer_name = "${module.workspace.organization}-${module.workspace.environment}-wrangler-layer"
  compatible_architectures = ["arm64"]
  compatible_runtimes = ["python3.11"]
}

# LAMBDA EXTRAÇÃO BRAVIUM
module "extraction_bravium_lambda_function" {
  source  = "terraform-aws-modules/lambda/aws"
  version = "6.0.1"

  function_name = "${module.workspace.organization}-extraction-bravium-${module.workspace.environment}"
  lambda_role   =  aws_iam_role.iam_role_extraction_bravium_lambda.arn
  description = "Lambda that extracts data from the Bravium database and stores it in the raw bucket"
  handler = "extraction_bravium.lambda_handler"
  runtime = "python3.11"
  architectures = ["arm64"]
  memory_size = 3008
  timeout = 600

  source_path = [
    {
      path             = "src/"
      pip_requirements = false
    }
  ]
  vpc_subnet_ids = data.aws_ssm_parameter.private_subnets[*].value
  vpc_security_group_ids = [var.security_group_sql_conn] 
  attach_network_policy = true
  environment_variables = {
     REGION  = "${var.aws_region}"
     INGESTION_BUCKET_NAME   = "${data.aws_ssm_parameter.ssm_param_raw_bucket_name.value}"    
     SECRET_SQL_ID = "${var.secret_sql_id}"
     PARAMETER_DATE_INSERT = "${aws_ssm_parameter.extraction_bravium_lambda_function_parameter_date_insert_extraction.name}"
     PARAMETER_DATE_UPDATE = "${aws_ssm_parameter.extraction_bravium_lambda_function_parameter_date_update_extraction.name}"
     DYNAMO_TABLE_NAME_CONFIG_INGESTION = "${data.aws_ssm_parameter.dynamodb_config_ingestion_tables_name.value}"
  }
  create_role = false
  layers = [aws_lambda_layer_version.aws_wrangler_layer.arn, aws_lambda_layer_version.aws_pyodbc_layer.arn]

  depends_on = [ aws_lambda_layer_version.aws_wrangler_layer, aws_lambda_layer_version.aws_pyodbc_layer]
}



resource "aws_ssm_parameter" "aws_wrangler_layer_parameter_arn" {
  name      = "/${module.workspace.environment}/aws-wrangler-layer/arn"
  type      = "String"
  value     = aws_lambda_layer_version.aws_wrangler_layer.arn
}



resource "aws_ssm_parameter" "extraction_bravium_lambda_function_parameter_date_insert_extraction" {
  name      = "/${module.workspace.environment}/extraction-bravium-lambda-function/date-insert-extraction"
  type      = "String"
  value     = "2025-03-10 00:00:00"
}
resource "aws_ssm_parameter" "extraction_bravium_lambda_function_parameter_date_update_extraction" {
  name      = "/${module.workspace.environment}/extraction-bravium-lambda-function/date-update-extraction"
  type      = "String"
  value     = "2025-03-10 00:00:00"
}