######################################################################################################################
# VARIABLES
######################################################################################################################
variable "aws_region" {
  description = "The AWS region to work in"
  type        = string
  default     = "us-east-1"
}

variable "azs" {
  type    = list(string)
  default = ["us-east-1a", "us-east-1b"]
}

variable "cidr" {
  type = string
}

variable "name" {
  type = string
}

variable "vpc_id" {
  type = string
}

######################################################################################################################
# SECURITY GROUPS
######################################################################################################################
variable "lambda_ingestion_sg_name" {
  type    = string
  default = "lambda-ingestion-sg"
}

variable "ecs_full_load_name" {
  type    = string
  default = "ecs-full-load"
}

variable "redshift_sg_name" {
  type    = string
  default = "redshift-sg"
}