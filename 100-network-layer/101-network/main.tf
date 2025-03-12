# Data source para pegar as informações da VPC existente
data "aws_vpc" "selected_vpc" {
  id = var.vpc_id  # ID da VPC já existente, você pode passar como variável
}

# Agora, pegamos as AZs da VPC
data "aws_availability_zones" "available" {}


# Filtra as subnets públicas e privadas para a AZ 1a
data "aws_subnets" "subnets_1a" {
  filter {
    name   = "availability-zone"
    values = ["us-east-1a"]
  }

  filter {
    name   = "tag:Name"
    values = ["*public*"]
  }

  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.selected_vpc.id] #[var.vpc_id]  # Filtra pela VPC especificada
  }
}

# Filtra as subnets públicas e privadas para a AZ 1b
data "aws_subnets" "subnets_1b" {
  filter {
    name   = "availability-zone"
    values = ["us-east-1b"]
  }

  filter {
    name   = "tag:Name"
    values = ["*public*"]
  }

  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.selected_vpc.id]  # Filtra pela VPC especificada
  }
}

# AZ 1a - Public Subnet
resource "aws_ssm_parameter" "public_subnet_1a_id" {
  name  = "/${terraform.workspace}/public-subnet-0/id" # "/vpc/subnet/public-subnet-1a/id"
  type  = "String"
  value = data.aws_subnets.subnets_1a.ids[0]
}

# AZ 1a - Private Subnet
data "aws_subnets" "subnets_1a_private" {
  filter {
    name   = "availability-zone"
    values = ["us-east-1a"]
  }

  filter {
    name   = "tag:Name"
    values = ["*private*"]
  }

  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.selected_vpc.id]  # Filtra pela VPC especificada
  }
}

resource "aws_ssm_parameter" "private_subnet_1a_id" {
  name  = "/${terraform.workspace}/private-subnet-0/id"
  type  = "String"
  value = data.aws_subnets.subnets_1a_private.ids[0]
}

# Obter a Route Table associada à subnet
data "aws_route_table" "route_table_1a" {
  filter {
    name   = "association.subnet-id"
    values = [data.aws_subnets.subnets_1a.ids[0]]  # ID da primeira subnet da AZ 1a
  }
}

# Armazenar o ID da Route Table no AWS SSM Parameter Store
resource "aws_ssm_parameter" "oute_table_private_id" {
  name  = "/${terraform.workspace}/route-table-private/id"  # Nome do parâmetro
  type  = "String"
  value = data.aws_route_table.route_table_1a.id  # ID da Route Table
}

# AZ 1b - Public Subnet
data "aws_subnets" "subnets_1b_public" {
  filter {
    name   = "availability-zone"
    values = ["us-east-1b"]
  }

  filter {
    name   = "tag:Name"
    values = ["*public*"]
  }

  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.selected_vpc.id]  # Filtra pela VPC especificada
  }
}

resource "aws_ssm_parameter" "public_subnet_1b_id" {
  name  = "/${terraform.workspace}/public-subnet-1/id"
  type  = "String"
  value = data.aws_subnets.subnets_1b_public.ids[0]
}

# AZ 1b - Private Subnet
data "aws_subnets" "subnets_1b_private" {
  filter {
    name   = "availability-zone"
    values = ["us-east-1b"]
  }

  filter {
    name   = "tag:Name"
    values = ["*private*"]
  }

  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.selected_vpc.id]  # Filtra pela VPC especificada
  }
}

resource "aws_ssm_parameter" "private_subnet_1b_id" {
  name  = "/${terraform.workspace}/private-subnet-1/id" #"/vpc/subnet/private-subnet-1b/id"
  type  = "String"
  value = data.aws_subnets.subnets_1b_private.ids[0]
}

# Criando parâmetros no Parameter Store para as AZs da VPC
resource "aws_ssm_parameter" "subnets_az" {
  count      = length(data.aws_availability_zones.available.names)  # Número de AZs disponíveis
  name       = "/${terraform.workspace}/subnet-${count.index}/az"
  value      = data.aws_availability_zones.available.names[count.index]
  type       = "String"
  depends_on = [
    data.aws_vpc.selected_vpc  # Certificando-se de que a VPC foi lida
  ]
}

resource "aws_ssm_parameter" "vpc" {
  name       = "/${terraform.workspace}/vpc/id"
  value      = var.vpc_id
  type       = "String"
}

######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
# data "aws_ssm_parameter" "vpc_id" {
#   name            = "/${terraform.workspace}/vpc/id"
#   with_decryption = true
# }

######################################################################################################################
# RESOURCE CONFIGURATION
######################################################################################################################

# LAMBDA SECURITY GROUP
resource "aws_security_group" "lambda_ingestion_sg" {
  name   = "${module.workspace.organization}-${var.lambda_ingestion_sg_name}-${module.workspace.environment}"
  vpc_id = data.aws_vpc.selected_vpc.id # data.aws_ssm_parameter.vpc_id.value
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
  vpc_id = data.aws_vpc.selected_vpc.id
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
  vpc_id = data.aws_vpc.selected_vpc.id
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
  vpc_id = data.aws_vpc.selected_vpc.id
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