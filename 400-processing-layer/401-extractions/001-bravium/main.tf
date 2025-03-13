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
      path             = "src/extraction_bravium.py"
      pip_requirements = false
    }
  ]
  vpc_subnet_ids = data.aws_ssm_parameter.private_subnets[*].value
  vpc_security_group_ids = [var.security_group_sql_conn] #colocar como variável
  attach_network_policy = true
  environment_variables = {
     REGION  = "${var.aws_region}"
     INGESTION_BUCKET_NAME   = "${data.aws_ssm_parameter.ssm_param_raw_bucket_name.value}"    
     SECRET_SQL_ID = "${var.secret_sql_id}"
     PARAMETER_DATE = "${aws_ssm_parameter.extraction_bravium_lambda_function_parameter_date_extraction.name}"
  }
  create_role = false
  layers = [aws_lambda_layer_version.aws_wrangler_layer.arn, aws_lambda_layer_version.aws_pyodbc_layer.arn]

  depends_on = [ aws_lambda_layer_version.aws_wrangler_layer, aws_lambda_layer_version.aws_pyodbc_layer]
}


######################################################################################################################
# DATA INPUT CONFIGURATION -  daqui pra baixo veio da Jessica
######################################################################################################################
#data "aws_caller_identity" "current" {}

# data "aws_ssm_parameter" "ssm_param_raw_bucket_arn"{
#     name = "/${module.workspace.environment}/raw-bucket/arn"
# } 
# data "aws_ssm_parameter" "ssm_param_raw_bucket_name"{
#     name = "/${module.workspace.environment}/raw-bucket/name"
# } 

# data "aws_ssm_parameter" "private_subnets" {
#   count           = 2
#   name            = "/${module.workspace.environment}/private-subnet-${count.index}/id"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "lambda_ingestion_security_group" {  
#   name            = "/${module.workspace.environment}/lambda-ingestion-sg/id"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "lambda_ingestion_security_group_arn" {  
#   name            = "/${module.workspace.environment}/lambda-ingestion-sg/arn"
#   with_decryption = true
# }



# #LAMBDA EXTRAÇÃO CREFAZON
# module "ingestion_crefazon_lambda_function" {
#   source  = "terraform-aws-modules/lambda/aws"
#   version = "6.0.1"

#   function_name = "${module.workspace.organization}-ingestion-crefazon-${module.workspace.environment}"
#   lambda_role   = aws_iam_role.iam_role_ingestion_crefazon_lambda.arn
#   description = "Lambda that extracts data from the CrefazOn database  and stores it in the raw bucket"
#   handler = "ingestion_crefazon.lambda_handler"
#   runtime = "python3.11"
#   architectures = ["arm64"]
#   memory_size = 812
#   timeout = 300

#   source_path = [
#     {
#       path             = "src/ingestion_crefazon.py"
#       pip_requirements = false
#     }
#   ]
#   vpc_subnet_ids = data.aws_ssm_parameter.private_subnets[*].value
#   vpc_security_group_ids = [data.aws_ssm_parameter.lambda_ingestion_security_group.value]
#   attach_network_policy = true
#   environment_variables = {
#     REGION  = "${var.aws_region}"
#     INGESTION_BUCKET_NAME   = "${data.aws_ssm_parameter.ssm_param_raw_bucket_name.value}"    
#     STAGE   = "${module.workspace.environment}"
#     PARAMETER_DBO_PROPOSTA = "${aws_ssm_parameter.ingestion_crefazon_proposta_lambda_function_parameter_date_extraction.name}"
#     PARAMETER_LOG_ENTIDADE = "${aws_ssm_parameter.ingestion_crefazon_entidade_lambda_function_parameter_date_extraction.name}"
#     PARAMETER_LOG_SALVAMENTOPROPOSTA = "${aws_ssm_parameter.ingestion_crefazon_salvamentoproposta_lambda_function_parameter_date_extraction.name}"
#   }
#   create_role = false
#   layers = [aws_lambda_layer_version.aws_wrangler_layer.arn, aws_lambda_layer_version.aws_pyodbc_layer.arn]

#   depends_on = [ aws_lambda_layer_version.aws_wrangler_layer, aws_lambda_layer_version.aws_pyodbc_layer]
# }

######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################

# resource "aws_ssm_parameter" "ingestion_crivo_lambda_function_parameter_arn" {
#   name      = "/${module.workspace.environment}/ingestion-crivo-lambda-function/arn"
#   type      = "String"
#   value     = module.ingestion_crivo_lambda_function.lambda_function_arn
# }
# resource "aws_ssm_parameter" "ingestion_crivo_lambda_function_parameter_date_extraction" {
#   name      = "/${module.workspace.environment}/ingestion-crivo-lambda-function/date-extraction"
#   type      = "String"
#   value     = "2024-05-03 00:00:00"
# }

# resource "aws_ssm_parameter" "ingestion_crefazon_lambda_function_parameter_arn" {
#   name      = "/${module.workspace.environment}/ingestion-crefazon-lambda-function/arn"
#   type      = "String"
#   value     = module.ingestion_crefazon_lambda_function.lambda_function_arn
# }
# resource "aws_ssm_parameter" "ingestion_crefazon_proposta_lambda_function_parameter_date_extraction" {
#   name      = "/${module.workspace.environment}/ingestion-crefazon-lambda-function/date-extraction-dbo-proposta"
#   type      = "String"
#   value     = "2024-05-03 00:00:00"
# }
# resource "aws_ssm_parameter" "ingestion_crefazon_salvamentoproposta_lambda_function_parameter_date_extraction" {
#   name      = "/${module.workspace.environment}/ingestion-crefazon-lambda-function/date-extraction-log-salvamentoproposta"
#   type      = "String"
#   value     = "2024-05-03 00:00:00"
# }
# resource "aws_ssm_parameter" "ingestion_crefazon_entidade_lambda_function_parameter_date_extraction" {
#   name      = "/${module.workspace.environment}/ingestion-crefazon-lambda-function/date-extraction-log-entidade"
#   type      = "String"
#   value     = "2024-05-03 00:00:00"
# }

resource "aws_ssm_parameter" "aws_wrangler_layer_parameter_arn" {
  name      = "/${module.workspace.environment}/aws-wrangler-layer/arn"
  type      = "String"
  value     = aws_lambda_layer_version.aws_wrangler_layer.arn
}

# # criado pelo elias
# resource "aws_iam_role" "lambda_extraction_role" {
#   name = "${module.workspace.organization}-${module.workspace.environment}"

#   assume_role_policy = jsonencode({
#     Version = "2012-10-17"
#     Statement = [
#       {
#         Action = "sts:AssumeRole"
#         Effect = "Allow"
#         Sid    = ""
#         Principal = {
#           Service = "lambda.amazonaws.com"
#         }
#       },
#     ]
#   })
# }

# ############### POLICY ###############
# resource "aws_iam_policy" "lambda_rds_policy" {
#   name   = "${module.workspace.organization}-${module.workspace.environment}"
#   policy = <<EOT
# {
#   "Version": "2012-10-17",
#   "Statement": [
#     {
#       "Effect": "Allow",
#       "Action": [
#         "logs:CreateLogGroup",
#         "logs:CreateLogStream",
#         "logs:PutLogEvents"
#       ],
#       "Resource": "*"
#     },
#     {
#       "Effect": "Allow",
#       "Action":  [
#         "ec2:DescribeNetworkInterfaces",
#         "ec2:CreateNetworkInterface",
#         "ec2:AttachNetworkInterface",
#         "ec2:DeleteNetworkInterface"
#       ],
#       "Resource": "*"
#     },
#     {
#       "Effect": "Allow",
#       "Action":  [
#         "secretsmanager:GetSecretValue"
#       ],
#       "Resource": "*"
#     },
#     {
#       "Effect": "Allow",
#       "Action": [
#         "s3:PutObject"
#       ],
#       "Resource": "arn:aws:s3:::bravium-dl-raw-us-east-1-532931296774-dev/*"
#     }
#   ]
# }
# EOT
# }

# #${data.aws_ssm_parameter.rds_secret_version_arn.value}

# ############### POLICY ATTACHMENT TO ROLE ###############
# resource "aws_iam_policy_attachment" "db_extraction_policy_attach" {
#   name       = "${module.workspace.organization}-lambda-policy-attach-${module.workspace.environment}"
#   roles      = [aws_iam_role.lambda_extraction_role.name]
#   policy_arn = aws_iam_policy.lambda_rds_policy.arn
# }



# resource "aws_lambda_invocation" "invoke_extraction_bravium" {
#   function_name = "${module.workspace.organization}-extraction-bravium-${module.workspace.environment}"
#   input         = jsonencode({})

#   # Se você quiser usar o resultado da invocação
#   qualifier = "$LATEST"  # Pode ser alterado para uma versão específica, se necessário

#   depends_on = [
#     module.extraction_bravium_lambda_function
#   ]
# }

resource "aws_ssm_parameter" "extraction_bravium_lambda_function_parameter_date_extraction" {
  name      = "/${module.workspace.environment}/extraction-bravium-lambda-function/date-extraction"
  type      = "String"
  value     = "2025-03-10 00:00:00"
}