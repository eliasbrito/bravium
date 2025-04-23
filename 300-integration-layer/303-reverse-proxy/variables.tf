################################################################################
# EC2 Bastion
################################################################################
variable "aws_region" {
  description = "environment region"
  type        = string
  default     = "us-east-1"
}

variable "ami" {
  type    = string
  default = "ami-0e449927258d45bc4" # Amazon Linux 2 AMI
}

variable "bastion_instance_type" {
  description = "The instance type for bastion instances"
  type        = string
  default     = "t2.micro"
}

variable "redshift_port" {
  description = "The port for Redshift"
  type        = string
  default     = "5439"
}

variable "key_pair_name" {
  description = "The name of the key pair to use for SSH access to the bastion host, created on AWS console"
  type        = string
  default     = "console-bastion-redshift"
}









