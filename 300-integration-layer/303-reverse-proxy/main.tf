######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
data "aws_ssm_parameter" "redshift_sg_id" {
  name = "/${module.workspace.environment}/redshift-sg/id"
} 

data "aws_ssm_parameter" "vpc_id" {
  name = "/${terraform.workspace}/vpc/id"
}

data "aws_ssm_parameter" "redshift_endpoint" {
  name = "/${terraform.workspace}/redshift-cluster/host"
}

data "aws_ssm_parameter" "subnets_list" {
  count = 2
  name = "/${module.workspace.environment}/public-subnet-${count.index}/id"
}

##################################################
# Create IAM ROLE
##################################################
resource "aws_iam_role" "ec2_role_bastion" {
  name = "${module.workspace.organization}-redshift-bastion-${module.workspace.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Sid    = ""
        Principal = {
          Service = "ec2.amazonaws.com"
        }
      },
    ]
  })
}

##################################################
# Create POLICY
##################################################
resource "aws_iam_policy" "ec2_policy_bastion" {
  name        = "${module.workspace.organization}-redshift-bastion-${module.workspace.environment}"
  description = "Policy for Bastion EC2 Role"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = [
          "ec2:Describe*",
        ]
        Effect   = "Allow"
        Resource = "*"
      },
    ]
  })
}

###################################################
# Attach the IAM policy to the IAM role
###################################################
resource "aws_iam_policy_attachment" "attach_bastion" {
  name       = "Policy Attachement"
  roles      = [aws_iam_role.ec2_role_bastion.name]
  policy_arn = aws_iam_policy.ec2_policy_bastion.arn
}

##################################################
#Create an IAM instance profile
##################################################
resource "aws_iam_instance_profile" "bastion_instance_profile" {
  name = var.bastion_instance_type
  role = aws_iam_role.ec2_role_bastion.name
}

########################################################
## Modulo Security Group For Bastion
########################################################
resource "aws_security_group" "bastion_redshift_sg" {
  name   = "${module.workspace.organization}-bastion-redshift-sg-${module.workspace.environment}"
  vpc_id = data.aws_ssm_parameter.vpc_id.value
}

resource "aws_security_group_rule" "egress_bastion_redshift_sg" {
  type    = "egress"
  from_port = -1
  to_port = -1
  protocol = "-1"
  cidr_blocks = ["0.0.0.0/0"]
  security_group_id = aws_security_group.bastion_redshift_sg.id
}

########################################################
## Configuring the ingress rule for the bastion security group on redshift sg
########################################################
resource "aws_security_group_rule" "ingress_redshift_sg" {
  type    = "ingress"
  from_port = 5439
  to_port = 5439  
  protocol = "tcp"
  source_security_group_id = aws_security_group.bastion_redshift_sg.id
  security_group_id = data.aws_ssm_parameter.redshift_sg_id.value
  description = "Allow access from Bastion to Redshift"
}

resource "aws_security_group_rule" "ingress_qlik_sg_1" {
  type              = "ingress"
  from_port         = 5439
  to_port           = 5439
  protocol          = "tcp"
  cidr_blocks       = ["34.237.68.254/32"]
  security_group_id = aws_security_group.bastion_redshift_sg.id
  description = "Allow access from Qlik Sense"
}

resource "aws_security_group_rule" "ingress_qlik_sg_2" {
  type              = "ingress"
  from_port         = 5439
  to_port           = 5439
  protocol          = "tcp"
  cidr_blocks       = ["18.232.32.199/32"]
  security_group_id = aws_security_group.bastion_redshift_sg.id
  description = "Allow access from Qlik Sense"
}

resource "aws_security_group_rule" "ingress_qlik_sg_3" {
  type              = "ingress"
  from_port         = 5439
  to_port           = 5439
  protocol          = "tcp"
  cidr_blocks       = ["18.205.71.36/32"]
  security_group_id = aws_security_group.bastion_redshift_sg.id
  description = "Allow access from Qlik Sense"
}

########################################################
## Resource EC2
########################################################
resource "aws_instance" "redshift_proxy" {
  ami                    = var.ami
  instance_type          = var.bastion_instance_type
  key_name               = var.key_pair_name
  subnet_id              = data.aws_ssm_parameter.subnets_list[0].value
  vpc_security_group_ids = [aws_security_group.bastion_redshift_sg.id]
  iam_instance_profile   = aws_iam_instance_profile.bastion_instance_profile.name
  associate_public_ip_address = true

  tags = {
    Name = "${module.workspace.organization}-bastion-redshift-${module.workspace.environment}"
  }

  user_data = <<-EOF
              #!/bin/bash
              yum update -y
              yum install socat -y

              # Rodar socat como daemon
              nohup socat TCP-LISTEN:5439,fork TCP:${data.aws_ssm_parameter.redshift_endpoint.value}:${var.redshift_port} &
              EOF
}