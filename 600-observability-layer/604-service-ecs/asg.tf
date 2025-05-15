# AutoScaling Group
resource "aws_autoscaling_group" "auto_scalling_group" {
  depends_on                = [aws_vpc_endpoint.ecs_agent, aws_vpc_endpoint.ecs_telemetry, aws_vpc_endpoint.ecs]
  name                      = "${module.workspace.organization}-auto-scalling-${var.prefix}-${module.workspace.environment}"
  min_size                  = var.asg_min_size
  max_size                  = var.asg_max_size
  desired_capacity          = var.asg_desired_capacity
  health_check_type         = "EC2"
  health_check_grace_period = 300
  vpc_zone_identifier       = [data.aws_ssm_parameter.private_subnet_0_id.value, data.aws_ssm_parameter.private_subnet_1_id.value]

  launch_template {
    id      = aws_launch_template.ec2_configuration.id
    version = "$Latest"
  }

  lifecycle {
    create_before_destroy = true
  }
}


# Descomente o trecho abaixo para encerrar o serviço fora do horário comercial e retomar o serviço no horário comercial
# resource "aws_autoscaling_schedule" "start_in_working_hours" {
#   scheduled_action_name  = "${module.workspace.organization}-start-in-working-hours-${module.workspace.environment}"
#   autoscaling_group_name = aws_autoscaling_group.auto_scalling_group.name
#   desired_capacity       = 1
#   min_size               = 1
#   max_size               = 1
#   recurrence             = "0 7 * * *"
#   time_zone              = "America/Sao_Paulo"
# }

# resource "aws_autoscaling_schedule" "turn_off_in_not_working_hours" {
#   scheduled_action_name  = "${module.workspace.organization}-turn-off-in-not-working-hours-${module.workspace.environment}"
#   autoscaling_group_name = aws_autoscaling_group.auto_scalling_group.name
#   desired_capacity       = 0
#   min_size               = 0
#   max_size               = 0
#   recurrence             = "30 18 * * *"
#   time_zone              = "America/Sao_Paulo"
# }
