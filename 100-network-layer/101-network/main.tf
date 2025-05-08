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
  name  = "/${terraform.workspace}/public-subnet-0/id" 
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
resource "aws_ssm_parameter" "route_table_private_id" {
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
  name  = "/${terraform.workspace}/private-subnet-1/id"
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


