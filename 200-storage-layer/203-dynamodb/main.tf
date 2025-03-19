######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
locals {
  json_data = jsondecode(file("src/data_itens.json"))

  chunked_data = chunklist(local.json_data, 25)
  
  batch_operations = [
    for batch in local.chunked_data : {
      "${module.workspace.organization}-${var.dynamodb_table_name}-${module.workspace.environment}" = batch
    }
  ]
}

######################################################################################################################
# RESOURCE CONFIGURATION
######################################################################################################################
resource "aws_dynamodb_table" "dynamodb_config_table" {
  name         = "${module.workspace.organization}-${var.dynamodb_table_name}-${module.workspace.environment}"
  billing_mode = var.dynamodb_table_billing_mode
  hash_key     = var.dynamodb_table_hash_key
  range_key    = var.dynamodb_table_range_key

  attribute {
    name = "${var.dynamodb_table_hash_key}"
    type = "${var.dynamodb_table_hash_key_attribute_type}"
  }

  attribute {
    name = "${var.dynamodb_table_range_key}"
    type = "${var.dynamodb_table_range_key_attribute_type}"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }
}

resource "local_file" "transformed_json" {
  for_each = { for idx, batch in local.batch_operations : idx => batch }
  filename = "${path.module}/src/transformed_data_${each.key}.json"
  content  = jsonencode(each.value)
}

resource "terraform_data" "dynamodb_batch_insert" {
  for_each = local_file.transformed_json

  triggers_replace = [aws_dynamodb_table.dynamodb_config_table.arn]
  provisioner "local-exec" {
    command = "aws dynamodb batch-write-item --request-items file://${each.value.filename}"
  }

  depends_on = [local_file.transformed_json]
}

######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################

resource "aws_ssm_parameter" "dynamodb_config_table_name" {
  name  = "/${module.workspace.environment}/dynamodb-${var.dynamodb_table_name}/name"
  type  = "String"
  value = aws_dynamodb_table.dynamodb_config_table.name
}

resource "aws_ssm_parameter" "dynamodb_config_table_arn" {
  name  = "/${module.workspace.environment}/dynamodb-${var.dynamodb_table_name}/arn"
  type  = "String"
  value = aws_dynamodb_table.dynamodb_config_table.arn
}