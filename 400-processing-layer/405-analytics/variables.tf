######################################################################################################################
# VARIABLES
######################################################################################################################
variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}


variable "role_cross_account_dynamodb" {
  description = "Role arn to access DynamoDB tables in the other account"
  type        = string
  default     = "arn:aws:iam::339712989384:role/role-dynamodb-lambda"
}


variable "analytics_bravium_memory_size" {
  description = "Specifies the amount of memory allocated to the Lambda function."
  type        = string
}

variable "analytics_bravium_timeout" {
  description = "Sets the maximum allowed runtime for the Lambda function, in seconds. If the function exceeds this limit, it will be terminated. Valid values range from 1 to 900 seconds."
  type        = string
}

variable "analytics_ambev_memory_size" {
  description = "Specifies the amount of memory allocated to the Lambda function."
  type        = string
}

variable "analytics_ambev_timeout" {
  description = "Sets the maximum allowed runtime for the Lambda function, in seconds. If the function exceeds this limit, it will be terminated. Valid values range from 1 to 900 seconds."
  type        = string
}

variable "redshift_external_schema" {
  description = "Sets the name of the schema where the external tables will be created"
  type        = string
}

variable "redshift_external_schema_ambev" {
  description = "Sets the name of the schema where the external tables will be created"
  type        = string
}

variable "redshift_schema" {
  description = "Sets the name of the schema where the redshift tables will be created"
  type        = string
}

variable "redshift_schema_ambev" {
  description = "Sets the name of the schema where the redshift tables will be created"
  type        = string
}

variable "redshift_database" {
  description = "Sets the name of the database where the redshift tables will be created"
  type        = string
  default     = "teste-elias"
}

variable "redshift_port" {
  description = "Sets the redshift port number "
  type        = string
  default     = "5439"
}

variable "security_group_redshift_conn" {
  description = "ID do security group que possui as regras para conectar ao redshift da Bravium"
  type    = string
}
variable dynamodb_pk_value {
  description = "PK value"
  type        = string
  default     = "parameters#dl"
}