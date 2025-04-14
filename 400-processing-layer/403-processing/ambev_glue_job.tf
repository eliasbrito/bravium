######################################################################################################################
# RESOURCE CONFIGURATION
######################################################################################################################
resource "aws_glue_catalog_database" "ambev_cleaned_database" {
  name = "ambev_cleaned_${module.workspace.environment}"
}

resource "aws_glue_catalog_database" "ambev_curated_database" {
  name = "ambev_curated_${module.workspace.environment}"
}

######################################################################################################################
# RAW TO CLEANED AMBEV
######################################################################################################################
resource "aws_glue_job" "glue_ambev_raw_to_cleaned" {
  name              = "${module.workspace.organization}-glue-ambev-raw-to-cleaned-${module.workspace.environment}"
  role_arn          = aws_iam_role.role_raw_to_cleaned.arn
  glue_version      = var.glue_version_ambev_raw_to_cleaned
  number_of_workers = var.number_of_workers_ambev_raw_to_cleaned
  worker_type       = var.worker_type_ambev_raw_to_cleaned

  command {
    script_location = "s3://${data.aws_ssm_parameter.ssm_param_support_bucket_name.value}/glue_job/${var.script_file_name_ambev_raw_to_cleaned}"
  }

  default_arguments = {
    "--source_bucket_name"      = "${data.aws_ssm_parameter.ssm_param_raw_bucket_name.value}",
    "--destination_bucket_name" = "${data.aws_ssm_parameter.ssm_param_cleaned_bucket_name.value}",
    "--conf"                    = "spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions --conf spark.sql.catalog.glue_catalog=org.apache.iceberg.spark.SparkCatalog --conf spark.sql.catalog.glue_catalog.warehouse=s3://${data.aws_ssm_parameter.ssm_param_cleaned_bucket_name.value}",
    "--datalake-formats"        = "iceberg",
    "--job-language"            = "${var.arguments_ambev_raw_to_cleaned["job_language"]}",
    "--enable-job-insights"     = "${var.arguments_ambev_raw_to_cleaned["enable_job_insights"]}",
    "--ambev_cleaned_database_name" = "${aws_glue_catalog_database.ambev_cleaned_database.name}",
    "--dynamodb_table_name"       = "${data.aws_ssm_parameter.ssm_dynamodb_config_table_name.value}"
  }

  description = var.description_ambev_raw_to_cleaned
  max_retries = var.max_retries_ambev_raw_to_cleaned
  timeout     = var.timeout_ambev_raw_to_cleaned

  execution_property {
    max_concurrent_runs = var.max_concurrent_ambev_raw_to_cleaned
  }
}

resource "null_resource" "ambev_raw_to_cleaned_entry_point_in_s3" {
  provisioner "local-exec" {
    command = "aws s3 cp src/${var.script_file_name_ambev_raw_to_cleaned} s3://${data.aws_ssm_parameter.ssm_param_support_bucket_name.value}/glue_job/"
  }
  triggers = {
    time = timestamp()
  }
}

######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################

resource "aws_ssm_parameter" "ambev_job_raw_to_cleaned_name" {
  name  = "/${module.workspace.environment}/ambev-job-raw-to-cleaned/name"
  type  = "String"
  value = aws_glue_job.glue_ambev_raw_to_cleaned.id
}

resource "aws_ssm_parameter" "ambev_job_raw_to_cleaned_arn" {
  name  = "/${module.workspace.environment}/ambev-job-raw-to-cleaned/arn"
  type  = "String"
  value = aws_glue_job.glue_ambev_raw_to_cleaned.arn
}

######################################################################################################################
# CLEANED TO CURATED AMBEV
######################################################################################################################

resource "aws_glue_job" "glue_ambev_cleaned_to_curated" {
  name              = "${module.workspace.organization}-glue-ambev-cleaned-to-curated-${module.workspace.environment}"
  role_arn          = aws_iam_role.role_cleaned_to_curated.arn
  glue_version      = var.glue_version_ambev_cleaned_to_curated
  number_of_workers = var.number_of_workers_ambev_cleaned_to_curated
  worker_type       = var.worker_type_ambev_cleaned_to_curated

  command {
    script_location = "s3://${data.aws_ssm_parameter.ssm_param_support_bucket_name.value}/glue_job/${var.script_file_name_ambev_cleaned_to_curated}"
  }

  default_arguments = {
    "--source_bucket_name"      = "${data.aws_ssm_parameter.ssm_param_cleaned_bucket_name.value}",
    "--destination_bucket_name" = "${data.aws_ssm_parameter.ssm_param_curated_bucket_name.value}",
    "--conf"                    = "spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions --conf spark.sql.catalog.glue_catalog=org.apache.iceberg.spark.SparkCatalog --conf spark.sql.catalog.glue_catalog.warehouse=s3://${data.aws_ssm_parameter.ssm_param_curated_bucket_name.value}",
    "--datalake-formats"        = "iceberg",
    "--job-language"            = "${var.arguments_ambev_cleaned_to_curated["job_language"]}",
    "--enable-job-insights"     = "${var.arguments_ambev_cleaned_to_curated["enable_job_insights"]}",
    "--ambev_cleaned_database_name"    = "${aws_glue_catalog_database.ambev_cleaned_database.name}",
    "--ambev_curated_database_name"    = "${aws_glue_catalog_database.ambev_curated_database.name}",
    "--dynamodb_table_name"       = "${data.aws_ssm_parameter.ssm_dynamodb_config_table_name.value}"
  }

  description = var.description_ambev_cleaned_to_curated
  max_retries = var.max_retries_ambev_cleaned_to_curated
  timeout     = var.timeout_ambev_cleaned_to_curated

  execution_property {
    max_concurrent_runs = var.max_concurrent_ambev_cleaned_to_curated
  }
}

resource "null_resource" "ambev_cleaned_to_curated_entry_point_in_s3" {
  provisioner "local-exec" {
    command = "aws s3 cp src/${var.script_file_name_ambev_cleaned_to_curated} s3://${data.aws_ssm_parameter.ssm_param_support_bucket_name.value}/glue_job/"
  }
  triggers = {
    time = timestamp()
  }
}

######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################

resource "aws_ssm_parameter" "ambev_job_cleaned_to_curated_name" {
  name  = "/${module.workspace.environment}/ambev-job-cleaned-to-curated/name"
  type  = "String"
  value = aws_glue_job.glue_ambev_cleaned_to_curated.id
}

resource "aws_ssm_parameter" "ambev_job_cleaned_to_curated_arn" {
  name  = "/${module.workspace.environment}/ambev-job-cleaned-to-curated/arn"
  type  = "String"
  value = aws_glue_job.glue_ambev_cleaned_to_curated.arn
}

resource "aws_ssm_parameter" "ambev_cleaned_database_name" {
  name  = "/${module.workspace.environment}/ambev-cleaned-database/name"
  type  = "String"
  value = aws_glue_catalog_database.ambev_cleaned_database.name
}

resource "aws_ssm_parameter" "ambev_curated_database_name" {
  name  = "/${module.workspace.environment}/ambev-curated-database/name"
  type  = "String"
  value = aws_glue_catalog_database.ambev_curated_database.name
}
