module "glue_ambev_raw_to_cleaned" {
  source                  = "../../modules/glue-job"

  job_name                = "${var.name_ambev_raw_to_cleaned}"
  role_glue_job_arn       = "${aws_iam_role.role_ambev_raw_to_cleaned.arn}"
  number_of_workers       = "${var.number_of_workers_ambev_raw_to_cleaned}"
  script_location_s3      = "${var.script_location_s3_ambev_raw_to_cleaned}"
  script_file_name        = "${var.script_file_name_ambev_raw_to_cleaned}"
  arguments = merge(
    var.arguments_ambev_raw_to_cleaned,
    {

    }
  )
  support_bucket_name     = "${data.aws_ssm_parameter.ssm_param_support_bucket_name.value}"
  source_bucket_name      = "${data.aws_ssm_parameter.ssm_param_raw_bucket_name.value}"
  destination_bucket_name = "${data.aws_ssm_parameter.ssm_param_cleaned_bucket_name.value}"
  glue_version            = "${var.glue_version_ambev_raw_to_cleaned}"
  worker_type             = "${var.worker_type_ambev_raw_to_cleaned}"
  description             = "${var.description_ambev_raw_to_cleaned}"
  max_retries             = "${var.max_retries_ambev_raw_to_cleaned}"
  timeout                 = "${var.timeout_ambev_raw_to_cleaned}"
  max_concurrent          = "${var.max_concurrent_ambev_raw_to_cleaned}"
}

module "glue_ambev_cleaned_to_curated" {
  source                   = "../../modules/glue-job"

  job_name                 = "${var.name_ambev_cleaned_to_curated}"
  role_glue_job_arn        = "${aws_iam_role.role_ambev_cleaned_to_curated.arn}"
  number_of_workers        = "${var.number_of_workers_ambev_cleaned_to_curated}"
  script_location_s3       = "${var.script_location_s3_ambev_cleaned_to_curated}"
  script_file_name         = "${var.script_file_name_ambev_cleaned_to_curated}"
  arguments = merge(
    var.arguments_ambev_cleaned_to_curated,
    {
      conf                       = "${var.parameter_conf_ambev_cleaned_to_curated}${data.aws_ssm_parameter.ssm_param_curated_bucket_name.value}"
      datalake-formats           = "${var.parameter_iceberg_ambev_cleaned_to_curated}"
      database                   = "${data.aws_ssm_parameter.curated_database_name.value}"
    }
  )
  source_bucket_name       = "${data.aws_ssm_parameter.ssm_param_cleaned_bucket_name.value}"
  destination_bucket_name  = "${data.aws_ssm_parameter.ssm_param_curated_bucket_name.value}"
  silver_database_name     = "${aws_glue_catalog_database.silver_database.name}"
  glue_version             = "${var.glue_version_ambev_cleaned_to_curated}"
  worker_type              = "${var.worker_type_ambev_cleaned_to_curated}"
  description              = "${var.description_ambev_cleaned_to_curated}"
  max_retries              = "${var.max_retries_ambev_cleaned_to_curated}"
  timeout                  = "${var.timeout_ambev_cleaned_to_curated}"
  max_concurrent           = "${var.max_concurrent_ambev_cleaned_to_curated}"
}

resource "aws_glue_catalog_database" "silver_database" {
  name = "ambev_silver_${module.workspace.environment}"
}

resource "aws_glue_catalog_database" "gold_database" {
  name = "ambev_gold_${module.workspace.environment}"
}

