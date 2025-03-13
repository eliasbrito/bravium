#------------------------------------------------------------------------------
# Variables
#------------------------------------------------------------------------------
variable "aws_region" {
  description = "AWS region."
  type        = string
  default     = "us-east-1"
}

variable "security_group_sql_conn" {
  description = "ID do security group que possui as regras para conectar ao banco da Bravium"
  type    = string
}

variable "secret_sql_id" {
  description = "O nome ou ARN do Secret no Secrets Manager"
  type        = string
}
### BUCKET NAME
variable "raw_bucket_prefix" {
  description = "Raw bucket name"
  type        = string
  default     = "raw"
}