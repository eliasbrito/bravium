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


resource "aws_glue_catalog_database" "bravium_cleaned_database" {
  name = "bravium_cleaned_${module.workspace.environment}"
}
resource "aws_glue_catalog_database" "bravium_curated_database" {
  name = "bravium_curated_${module.workspace.environment}"
}

#######################################################################################################################
# GLUE JOB
#######################################################################################################################
resource "aws_glue_job" "bravium_glue_job_raw_to_cleaned" {
  name               = "${module.workspace.organization}-${var.name_raw_to_cleaned}-${module.workspace.environment}"
  role_arn           = "${aws_iam_role.role_raw_to_cleaned.arn}"
  glue_version       = "${var.glue_version_raw_to_cleaned}"
  number_of_workers  = "${var.number_of_workers_raw_to_cleaned}"
  worker_type        = "${var.worker_type_raw_to_cleaned}"

  command {
    script_location = "s3://${data.aws_ssm_parameter.ssm_param_support_bucket_name.value}${var.script_location_s3_raw_to_cleaned}${var.script_file_name_raw_to_cleaned}"
  }

  default_arguments = merge(
    {
    "--source_bucket_name"              = "${data.aws_ssm_parameter.ssm_param_raw_bucket_name.value}",
    "--destination_bucket_name"         = "${data.aws_ssm_parameter.ssm_param_cleaned_bucket_name.value}",
    "--region_name"                     = "${var.aws_region}",
    "--dynamo_table_name"               = "${data.aws_ssm_parameter.ssm_dynamodb_config_table_name.value}",
    "--cleaned_database"                = "${aws_glue_catalog_database.bravium_cleaned_database.name}",
    "--datalake-formats"                = "iceberg", # <-- Necessário para rodar iceberg
    },
  )
  description             = "${var.description_raw_to_cleaned}"
  max_retries             = "${var.max_retries_raw_to_cleaned}"
  timeout                 = "${var.timeout_raw_to_cleaned}"
  execution_property {
    max_concurrent_runs = "${var.max_concurrent_raw_to_cleaned}"
  }
}

resource "null_resource" "bravium_raw_to_cleaned_entry_point_in_s3" {
  provisioner "local-exec" {
    command = "aws s3 cp src/${var.script_file_name_raw_to_cleaned} s3://${data.aws_ssm_parameter.ssm_param_support_bucket_name.value}${var.script_location_s3_raw_to_cleaned}"
  }
  triggers = {
    time = timestamp()
  }
}

resource "aws_glue_job" "bravium_glue_job_cleaned_to_curated" {
  name               = "${module.workspace.organization}-${var.name_cleaned_to_curated}-${module.workspace.environment}"
  role_arn           = "${aws_iam_role.role_cleaned_to_curated.arn}"
  glue_version       = "${var.glue_version_cleaned_to_curated}"
  number_of_workers  = "${var.number_of_workers_cleaned_to_curated}"
  worker_type        = "${var.worker_type_cleaned_to_curated}"

  command {
    script_location = "s3://${data.aws_ssm_parameter.ssm_param_support_bucket_name.value}${var.script_location_s3_cleaned_to_curated}${var.script_file_name_cleaned_to_curated}"
  }

  default_arguments = merge(
    {
    "--source_bucket_name"              = "${data.aws_ssm_parameter.ssm_param_cleaned_bucket_name.value}",
    "--destination_bucket_name"         = "${data.aws_ssm_parameter.ssm_param_curated_bucket_name.value}",
    "--region_name"                     = "${var.aws_region}",
    "--dynamo_table_name"               = "${data.aws_ssm_parameter.ssm_dynamodb_config_table_name.value}",
    "--cleaned_database"                = "${aws_glue_catalog_database.bravium_cleaned_database.name}",
    "--curated_database"                = "${aws_glue_catalog_database.bravium_curated_database.name}",
    "--datalake-formats"                = "iceberg", # <-- Necessário para rodar iceberg
    },
  )
  description             = "${var.description_cleaned_to_curated}"
  max_retries             = "${var.max_retries_cleaned_to_curated}"
  timeout                 = "${var.timeout_cleaned_to_curated}"
  execution_property {
    max_concurrent_runs = "${var.max_concurrent_cleaned_to_curated}"
  }
}

resource "null_resource" "bravium_cleaned_to_curated_entry_point_in_s3" {
  provisioner "local-exec" {
    command = "aws s3 cp src/${var.script_file_name_cleaned_to_curated} s3://${data.aws_ssm_parameter.ssm_param_support_bucket_name.value}${var.script_location_s3_cleaned_to_curated}"
  }
  triggers = {
    time = timestamp()
  }
}


######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################

resource "aws_ssm_parameter" "bravium_glue_job_raw_to_cleaned" {
  name  = "/${module.workspace.environment}/job-raw-to-cleaned/name"
  type  = "String"
  value = "${module.workspace.organization}-${var.name_raw_to_cleaned}-${module.workspace.environment}"
}

resource "aws_ssm_parameter" "bravium_glue_job_raw_to_cleaned_arn" {
  name  = "/${module.workspace.environment}/job-raw-to-cleaned/arn"
  type  = "String"
  value = "${module.workspace.organization}-${var.name_raw_to_cleaned}-${module.workspace.environment}"
}

resource "aws_ssm_parameter" "raw_to_cleaned_role_arn" {
  name      = "/${module.workspace.environment}/job-raw-to-cleaned-role/arn"
  value     = "${aws_iam_role.role_raw_to_cleaned.arn}"
  type      = "String"
}

resource "aws_ssm_parameter" "raw_to_cleaned_role_name" {
  name      = "/${module.workspace.environment}/job-raw-to-cleaned-role/name"
  value     = "${aws_iam_role.role_raw_to_cleaned.name}"
  type      = "String"
}

resource "aws_ssm_parameter" "job_cleaned_to_curated_name" {
  name  = "/${module.workspace.environment}/job-cleaned-to-curated/name"
  value = "${module.workspace.organization}-${var.name_cleaned_to_curated}-${module.workspace.environment}"
  type  = "String"
}

resource "aws_ssm_parameter" "job_cleaned_to_curated_arn" {
  name  = "/${module.workspace.environment}/job-cleaned-to-curated/arn"
  value = "${module.workspace.organization}-${var.name_cleaned_to_curated}-${module.workspace.environment}"
  type  = "String"
}

resource "aws_ssm_parameter" "cleaned_to_curated_role_arn" {
  name      = "/${module.workspace.environment}/job-cleaned-to-curated-role/arn"
  value     = "${aws_iam_role.role_cleaned_to_curated.arn}"
  type      = "String"
}

resource "aws_ssm_parameter" "cleaned_to_curated_role_name" {
  name      = "/${module.workspace.environment}/job-cleaned-to-curated-role/name"
  value     = "${aws_iam_role.role_cleaned_to_curated.name}"
  type      = "String"
}