#------------------------------------------------------------------------------
# Variables
#------------------------------------------------------------------------------
variable "aws_region" {
  description = "AWS region."
  type        = string
  default     = "us-east-1"
}

# variable "ecr_db_extraction_repository_name" {
#   type    = string
#   default = "lambda-mssql-db-extraction-bravium"
# }

variable "secret_sql_id" {
  description = "O nome ou ARN do Secret no Secrets Manager"
  type        = string
}