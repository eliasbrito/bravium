######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
data "aws_ssm_parameter" "curated_bucket_arn"{
  name = "/${module.workspace.environment}/curated-bucket/arn"
} 

data "aws_ssm_parameter" "cleaned_bucket_arn"{
  name = "/${module.workspace.environment}/cleaned-bucket/arn"
} 

data "aws_ssm_parameter" "cleaned_bucket_name"{
  name = "/${module.workspace.environment}/cleaned-bucket/name"
} 

data "aws_ssm_parameter" "curated_bucket_name"{
  name = "/${module.workspace.environment}/curated-bucket/name"
} 

data "aws_ssm_parameter" "ambev_cleaned_database_name"{
  name = "/${module.workspace.environment}/ambev-cleaned-database/name"
} 

data "aws_ssm_parameter" "ambev_curated_database_name"{
  name = "/${module.workspace.environment}/ambev-curated-database/name"
}



######################################################################################################################
# RESOURCE CONFIGURATION
######################################################################################################################
resource "aws_glue_crawler" "cleaned_crawler" {
  database_name = "${data.aws_ssm_parameter.ambev_cleaned_database_name.value}"
  name          = "ambev_cleaned_${module.workspace.environment}"
  role          = "${aws_iam_role.ambev_cleaned_crawler_role.name}"

  dynamic "s3_target" {
     for_each = "${var.cleaned_crawler_targets}"
    content {
      path = "s3://${data.aws_ssm_parameter.cleaned_bucket_name.value}/${data.aws_ssm_parameter.ambev_cleaned_database_name.value}/${s3_target.value}"
    }
  }
}

resource "aws_glue_crawler" "curated_crawler" {
  database_name = "${data.aws_ssm_parameter.ambev_curated_database_name.value}"
  name          = "ambev_curated_${module.workspace.environment}"
  role          = "${aws_iam_role.ambev_curated_crawler_role.name}"

  dynamic "s3_target" {
     for_each = "${var.curated_crawler_targets}"
    content {
      path = "s3://${data.aws_ssm_parameter.curated_bucket_name.value}/${data.aws_ssm_parameter.ambev_curated_database_name.value}/${s3_target.value}"
    }
  }
}

######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################
resource "aws_ssm_parameter" "cleaned_crawler_arn" {
  name  = "/${module.workspace.environment}/cleaned-crawler/arn"
  type  = "String"
  value = "${aws_glue_crawler.cleaned_crawler.arn}"
}

resource "aws_ssm_parameter" "cleaned_crawler_name" {
  name  = "/${module.workspace.environment}/cleaned-crawler/name"
  type  = "String"
  value = "${aws_glue_crawler.cleaned_crawler.name}"
}

resource "aws_ssm_parameter" "curated_crawler_arn" {
  name  = "/${module.workspace.environment}/curated-crawler/arn"
  type  = "String"
  value = "${aws_glue_crawler.curated_crawler.arn}"
}

resource "aws_ssm_parameter" "curated_crawler_name" {
  name  = "/${module.workspace.environment}/curated-crawler/name"
  type  = "String"
  value = "${aws_glue_crawler.curated_crawler.name}"
}
