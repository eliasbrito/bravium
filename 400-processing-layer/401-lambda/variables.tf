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

variable "ingestion_event_memory_size" {
  description = "Specifies the amount of memory allocated to the Lambda function."
  type = string
}

variable "ingestion_event_timeout" {
  description = "Sets the maximum allowed runtime for the Lambda function, in seconds. If the function exceeds this limit, it will be terminated. Valid values range from 1 to 900 seconds."
  type = string
}

