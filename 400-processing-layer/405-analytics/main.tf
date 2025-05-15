######################################################################################################################
# DATA INPUT CONFIGURATION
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

data "aws_ssm_parameter" "dynamodb_config_ingestion_tables_name" {
  name            = "/${terraform.workspace}/dynamodb-config-ingestion-tables/name"
  with_decryption = true
}

data "aws_ssm_parameter" "dynamodb_config_ingestion_tables_arn" {
  name            = "/${terraform.workspace}/dynamodb-config-ingestion-tables/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "ssm_param_curated_bucket_name"{
  name = "/${module.workspace.environment}/curated-bucket/name"
} 


data "aws_ssm_parameter" "redshift_credentials_secret" {
  name  = "/${module.workspace.environment}/secret-credentials-redshift/arn"
}

data aws_ssm_parameter "aws_glue_catalog_database_bravium_curated" {
  name      = "/${module.workspace.environment}/bravium-glue-catalog-curated-database/name"
}

data aws_ssm_parameter "aws_glue_catalog_database_ambev_curated" {
  name      = "/${module.workspace.environment}/ambev-curated-database/name"
}

data "aws_ssm_parameter" "redshift_role" {
  name  = "/${module.workspace.environment}/redshift-role/arn"
}
data "aws_ssm_parameter" "redshift_cluster_host_name" {
  name  = "/${module.workspace.environment}/redshift-cluster/host"
}

######################################################################################################################
# RESOURCE CONFIGURATION - BRAVIUM
######################################################################################################################
# Esta layer está aqui para podermos usar a psycopg2 para conectar com Redshift
resource "aws_lambda_layer_version" "psycopg2_layer" {
  filename   = "src/lambda-layer/psycopg2-layer-py3.11-arm64.zip"
  layer_name = "${module.workspace.organization}-${module.workspace.environment}-psycopg2-layer"
  compatible_architectures = ["arm64"]
  compatible_runtimes = ["python3.11"]
}
# INGESTION BRAVIUM LAMBDA
module "analytics_bravium_lambda_function" {
  source  = "terraform-aws-modules/lambda/aws"
  version = "7.2.6"

  function_name = "${module.workspace.organization}-analytics-bravium-${module.workspace.environment}"
  lambda_role   = "${aws_iam_role.iam_role_analytics_bravium_lambda.arn}"
  description   = "Lambda responsible for get data from curated bucket via iceberg and load into Redshift creating the analytics bravium according to the parameterization of the Dynamodb table"
  handler       = "load_bravium_redshift.lambda_handler"
  runtime       = "python3.12"
  memory_size   = "${var.analytics_bravium_memory_size}"
  timeout       = "${var.analytics_bravium_timeout}"
  architectures = ["arm64"]

  source_path = [
    {
      path             = "src/analytics/"
    }
  ]
  vpc_subnet_ids = data.aws_ssm_parameter.private_subnets[*].value
  vpc_security_group_ids = [var.security_group_redshift_conn] 
    layers = [aws_lambda_layer_version.psycopg2_layer.arn]

    depends_on = [aws_lambda_layer_version.psycopg2_layer]
  
  environment_variables = {
    REGION                             = "${var.aws_region}"
    STAGE                              = "${module.workspace.environment}"
    DYNAMO_TABLE_NAME_CONFIG_INGESTION = "${data.aws_ssm_parameter.dynamodb_config_ingestion_tables_name.value}"
    REDSHIFT_SECRET_ARN                = "${data.aws_ssm_parameter.redshift_credentials_secret.value}"
    REDSHIFT_HOST                      = "${data.aws_ssm_parameter.redshift_cluster_host_name.value}"
    REDSHIFT_DATABASE                  = "${var.redshift_database}"
    REDSHIFT_PORT                      = "${var.redshift_port}"
    SCHEMA_EXTERNAL                    = "${var.redshift_external_schema}"
    SCHEMA_TARGET                      = "${var.redshift_schema}"
    GLUE_DATABASE                      = "${data.aws_ssm_parameter.aws_glue_catalog_database_bravium_curated.value}"
    IAM_ROLE                           = "${data.aws_ssm_parameter.redshift_role.value}"
    DYNAMO_PK_VALUE                    = "${var.dynamodb_pk_value}"
  }
  create_role = false
}


# INGESTION AMBEV LAMBDA
module "analytics_ambev_lambda_function" {
  source  = "terraform-aws-modules/lambda/aws"
  version = "7.2.6"

  function_name = "${module.workspace.organization}-analytics-ambev-${module.workspace.environment}"
  lambda_role   = "${aws_iam_role.iam_role_analytics_bravium_lambda.arn}"
  description   = "Lambda responsible for get data from curated bucket via COPY command and load into Redshiftthe creating the analytics ambev according to the parameterization of the Dynamodb table"
  handler       = "load_ambev_redshift.lambda_handler"
  runtime       = "python3.12"
  memory_size   = "${var.analytics_ambev_memory_size}"
  timeout       = "${var.analytics_ambev_timeout}"
  architectures = ["arm64"]

  source_path = [
    {
      path             = "src/analytics/"
    }
  ]
  vpc_subnet_ids = data.aws_ssm_parameter.private_subnets[*].value
  vpc_security_group_ids = [var.security_group_redshift_conn] 
    layers = [aws_lambda_layer_version.psycopg2_layer.arn]

    depends_on = [aws_lambda_layer_version.psycopg2_layer]
  
  environment_variables = {
    REGION                             = "${var.aws_region}"
    STAGE                              = "${module.workspace.environment}"
    DYNAMO_TABLE_NAME_CONFIG_INGESTION = "${data.aws_ssm_parameter.dynamodb_config_ingestion_tables_name.value}"
    REDSHIFT_SECRET_ARN                = "${data.aws_ssm_parameter.redshift_credentials_secret.value}"
    REDSHIFT_HOST                      = "${data.aws_ssm_parameter.redshift_cluster_host_name.value}"
    REDSHIFT_DATABASE                  = "${var.redshift_database}"
    REDSHIFT_PORT                      = "${var.redshift_port}"
    SCHEMA_EXTERNAL                    = "${var.redshift_external_schema_ambev}"
    SCHEMA_TARGET                      = "${var.redshift_schema_ambev}"
    GLUE_DATABASE                      = "${data.aws_ssm_parameter.aws_glue_catalog_database_ambev_curated.value}"
    IAM_ROLE                           = "${data.aws_ssm_parameter.redshift_role.value}"
    CURATED_BUCKET_NAME                = "${data.aws_ssm_parameter.ssm_param_curated_bucket_name.value}"
    DYNAMO_PK_VALUE                    = "${var.dynamodb_pk_value}"
  }
  create_role = false
}

######################################################################################################################
# PARAMETER STORE OUTPUTS - BRAVIUM
######################################################################################################################
resource "aws_ssm_parameter" "analytics_bravium_lambda_function_parameter_arn" {
  name      = "/${module.workspace.environment}/lambda-function-analytics-bravium/arn"
  type      = "String"
  value     = module.analytics_bravium_lambda_function.lambda_function_arn
  lifecycle {
    ignore_changes = [value]
  }
}

######################################################################################################################
# PARAMETER STORE OUTPUTS - AMBEV
######################################################################################################################
resource "aws_ssm_parameter" "analytics_ambev_lambda_function_parameter_arn" {
  name      = "/${module.workspace.environment}/lambda-function-analytics-ambev/arn"
  type      = "String"
  value     = module.analytics_ambev_lambda_function.lambda_function_arn
  lifecycle {
    ignore_changes = [value]
  }
}
