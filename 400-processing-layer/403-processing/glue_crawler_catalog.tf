######################################################################################################################
# RESOURCE CONFIGURATION
######################################################################################################################
resource "aws_glue_catalog_database" "ambev_cleaned_database" {
  name = "ambev_cleaned_${module.workspace.environment}"
}

resource "aws_glue_catalog_database" "ambev_curated_database" {
  name = "ambev_curated_${module.workspace.environment}"
}

resource "aws_glue_crawler" "crawler_cleaned" {
  database_name = "${aws_glue_catalog_database.ambev_cleaned_database.name}"
  name          = "ambev_cleaned_${module.workspace.environment}"
  role          = "${aws_iam_role.cleaned_crawler_role.name}"

  dynamic "s3_target" {
     for_each = "${var.cleaned_crawler_targets}"
    content {
      path = "s3://${data.aws_ssm_parameter.cleaned_bucket_name.value}/${aws_glue_catalog_database.ambev_cleaned_database.name}/${s3_target.value}"
    }
  }
}

resource "aws_glue_crawler" "crawler_curated" {
  database_name = "${aws_glue_catalog_database.ambev_curated_database.name}"
  name          = "ambev_curated_${module.workspace.environment}"
  role          = "${aws_iam_role.curated_crawler_role.name}"

  dynamic "s3_target" {
     for_each = "${var.curated_crawler_targets}"
    content {
      path = "s3://${data.aws_ssm_parameter.curated_bucket_name.value}/${aws_glue_catalog_database.ambev_curated_database.name}/${s3_target.value}"
    }
  }
}

######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################
resource "aws_ssm_parameter" "cleaned_crawler_arn" {
  name  = "/${module.workspace.environment}/cleaned-crawler/arn"
  type  = "String"
  value = "${aws_glue_crawler.crawler_cleaned.arn}"
}

resource "aws_ssm_parameter" "cleaned_crawler_name" {
  name  = "/${module.workspace.environment}/cleaned-crawler/name"
  type  = "String"
  value = "${aws_glue_crawler.crawler_cleaned.name}"
}

resource "aws_ssm_parameter" "ambev_cleaned_database_name" {
  name  = "/${module.workspace.environment}/ambev-cleaned-database/name"
  type  = "String"
  value = "${aws_glue_catalog_database.ambev_cleaned_database.name}"
}

resource "aws_ssm_parameter" "ambev_curated_database_name" {
  name  = "/${module.workspace.environment}/ambev-curated-database/name"
  type  = "String"
  value = "${aws_glue_catalog_database.ambev_curated_database.name}"
}
