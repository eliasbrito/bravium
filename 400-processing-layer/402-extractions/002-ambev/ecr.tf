######################################################################################################################
# DB EXTRACTION / ECR / DOCKERFILE / PYTHON CODE
######################################################################################################################

############### ECR ###############
#source_name = ambev
#owner = web
#context = db
# ecr_db_extraction_repository_name =  ecs-extraction
# ecs_cluster_name = ecs-extraction
resource "aws_ecr_repository" "aws_ecr_db_extraction_repository" {
  name = "${module.workspace.organization}-${var.source_name}-${var.ecr_db_extraction_repository_name}-fargate-${module.workspace.environment}"

  image_scanning_configuration {
    scan_on_push = true
  }
}


############### GENERATE UUID HASH ###############
resource "random_string" "generate_uuid_hash" {
  length    = 7
  min_lower = 7
  special   = false
  lower     = true

  keepers = {
    time = timestamp()
  }
}
############### IMG BUILD ###############
resource "null_resource" "build_ecr_db_extraction_image" {
  depends_on = [aws_ecr_repository.aws_ecr_db_extraction_repository, random_string.generate_uuid_hash]
  provisioner "local-exec" {
    command = "bash build.sh ${module.workspace.environment} ${module.workspace.organization} ${var.ecr_db_extraction_repository_name} ${aws_ecr_repository.aws_ecr_db_extraction_repository.repository_url} ${var.aws_region} ${random_string.generate_uuid_hash.result}"
  }
  triggers = {
    time = timestamp()
  }
}

############### PARAMETER STORE OUTPUTS ###############
resource "aws_ssm_parameter" "aws_ecr_db_extraction_repository" {
  name  = "/${module.workspace.environment}/${var.source_name}/${var.ecr_db_extraction_repository_name}/repository-url"
  value = aws_ecr_repository.aws_ecr_db_extraction_repository.repository_url
  type  = "String"
}
