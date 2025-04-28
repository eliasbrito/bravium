######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
data "aws_ssm_parameter" "vpc_id" {
  name            = "/${terraform.workspace}/vpc/id"
  with_decryption = true
}

######################################################################################################################
# RESOURCE CONFIGURATION
######################################################################################################################

# LAMBDA SECURITY GROUP
resource "aws_security_group" "lambda_ingestion_sg" {
  name   = "${module.workspace.organization}-${var.lambda_ingestion_sg_name}-${module.workspace.environment}"
  vpc_id = data.aws_ssm_parameter.vpc_id.value
  tags   = { Name = var.lambda_ingestion_sg_name }

  lifecycle {
    ignore_changes = [
      name,
    ]
  }
}

resource "aws_security_group_rule" "egress_lambda_ingestion_sg" {
  type    = "egress"
  from_port = -1
  to_port = -1
  protocol = "-1"
  cidr_blocks = ["0.0.0.0/0"]
  security_group_id = aws_security_group.lambda_ingestion_sg.id
}

resource "aws_security_group_rule" "ingress_lambda_ingestion_sg" {
  type    = "ingress"
  from_port = 0
  to_port = 65535
  protocol = "-1"
  source_security_group_id = aws_security_group.lambda_ingestion_sg.id
  security_group_id = aws_security_group.lambda_ingestion_sg.id
}

# ECS SECURITY GROUP
resource "aws_security_group" "ecs_full_load_sg" {
  name   = "${module.workspace.organization}-${var.ecs_full_load_name}-${module.workspace.environment}"
  vpc_id = data.aws_ssm_parameter.vpc_id.value
  tags   = { Name = var.ecs_full_load_name }

  lifecycle {
    ignore_changes = [
      name,
    ]
  }
}

resource "aws_security_group_rule" "egress_ecs_full_load" {
  type    = "egress"
  from_port = -1
  to_port = -1
  protocol = "-1"
  cidr_blocks = ["0.0.0.0/0"]
  security_group_id = aws_security_group.ecs_full_load_sg.id
}

resource "aws_security_group_rule" "ingress_ecs_full_load" {
  type    = "ingress"
  from_port = 0
  to_port = 65535
  protocol = "-1"
  source_security_group_id = aws_security_group.ecs_full_load_sg.id
  security_group_id = aws_security_group.ecs_full_load_sg.id
}


# Openmetadata Security Group
resource "aws_security_group" "openmetadata_sg" {
  name   = "${module.workspace.organization}-openmetadata-sg-${module.workspace.environment}"
  vpc_id = data.aws_ssm_parameter.vpc_id.value
  tags   = { Name = "${module.workspace.organization}-openmetadata-sg-${module.workspace.environment}" }

  lifecycle {
    ignore_changes = [
      name,
    ]
  }
}

# liberando acesso geral de entrada
resource "aws_security_group_rule" "ingress_openmetadata_sg" {
  type                     = "ingress"
  from_port                = 0
  to_port                  = 65535
  protocol                 = "-1" 
  cidr_blocks             = ["0.0.0.0/0"]  # Permite acesso de qualquer IP
  security_group_id        = aws_security_group.openmetadata_sg.id
}

#forma original
# resource "aws_security_group_rule" "ingress_openmetadata_sg" {
#   type                     = "ingress"
#   from_port                = 0
#   to_port                  = 65535
#   protocol                 = "-1"
#   source_security_group_id = aws_security_group.openmetadata_sg.id
#   security_group_id        = aws_security_group.openmetadata_sg.id
# }

resource "aws_security_group_rule" "egress_openmetadata_sg" {
  type              = "egress"
  from_port         = 0
  to_port           = 65535
  protocol          = "-1"
  cidr_blocks       = ["0.0.0.0/0"]
  security_group_id = aws_security_group.openmetadata_sg.id
}


# REDSHIFT SECURITY GROUP
resource "aws_security_group" "redshift_sg" {
  name   = "${module.workspace.organization}-${var.redshift_sg_name}-${module.workspace.environment}"
  vpc_id = data.aws_ssm_parameter.vpc_id.value
  tags   = { Name = var.redshift_sg_name }

  lifecycle {
    ignore_changes = [
      name,
    ]
  }
}

# resource "aws_security_group_rule" "egress_lambda_ingestion_sg" {
#   type    = "egress"
#   from_port = -1
#   to_port = -1
#   protocol = "-1"
#   cidr_blocks = ["0.0.0.0/0"]
#   security_group_id = aws_security_group.lambda_ingestion_sg.id
# }

resource "aws_security_group_rule" "ingress_redshift_sg" {
  type    = "ingress"
  from_port = 0
  to_port = 65535
  protocol = "-1"
  source_security_group_id = aws_security_group.redshift_sg.id
  security_group_id = aws_security_group.redshift_sg.id
}

resource "aws_security_group_rule" "ingress_openmetadata_redshift_sg" {
  type    = "ingress"
  from_port = 0
  to_port = 65535
  protocol = "-1"
  source_security_group_id = aws_security_group.openmetadata_sg.id
  security_group_id = aws_security_group.redshift_sg.id
}



resource "aws_security_group_rule" "ingress_allow_redshift_self_sg" {
  type    = "ingress"
  from_port = 0
  to_port = 5439
  protocol = "tcp"
  source_security_group_id = aws_security_group.redshift_sg.id
  security_group_id = aws_security_group.redshift_sg.id
}



######## FAZER ISSO PARA PERMITIR O BASTION. PRECISA PASSAR O SG DO BASTION ############
# esource "aws_security_group_rule" "ingress_allow_redshift_from_external_sg" {
#   type    = "ingress"
#   from_port = 0
#   to_port = 5439
#   protocol = "tcp"
#   source_security_group_id = aws_security_group.redshift_sg.id
#   security_group_id = aws_security_group.redshift_sg.id
# }


######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################

resource "aws_ssm_parameter" "lambda_ingestion_sg" {
  name      = "/${terraform.workspace}/lambda-ingestion-sg/id"
  value     = aws_security_group.lambda_ingestion_sg.id
  type      = "String"
}

resource "aws_ssm_parameter" "lambda_ingestion_sg_arn" {
  name      = "/${terraform.workspace}/lambda-ingestion-sg/arn"
  value     = aws_security_group.lambda_ingestion_sg.arn
  type      = "String"
}

resource "aws_ssm_parameter" "ecs_full_load_sg" {
  name      = "/${terraform.workspace}/ecs-full-load-sg/id"
  value     = aws_security_group.ecs_full_load_sg.id
  type      = "String"
}

resource "aws_ssm_parameter" "ecs_full_load_sg_arn" {
  name      = "/${terraform.workspace}/ecs-full-load-sg/arn"
  value     = aws_security_group.ecs_full_load_sg.arn
  type      = "String"
}

#OpenMetadata
resource "aws_ssm_parameter" "openmetadata_sg" {
  name  = "/${terraform.workspace}/openmetadata-sg/id"
  value = aws_security_group.openmetadata_sg.id
  type  = "String"
}

#redshift
resource "aws_ssm_parameter" "redshift_sg" {
  name      = "/${terraform.workspace}/redshift-sg/id"
  value     = aws_security_group.redshift_sg.id
  type      = "String"
}