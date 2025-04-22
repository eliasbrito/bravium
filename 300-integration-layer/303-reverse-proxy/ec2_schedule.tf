# variable "instance_id" {
#   type = string
#   description = "ID da EC2 que será controlada"
# }

# resource "aws_iam_role" "eventbridge_ec2_control" {
#   name = "${module.workspace.organization}-ec2-control-role-${module.workspace.environment}"
  
#   assume_role_policy = jsonencode({
#     Version = "2012-10-17",
#     Statement = [{
#       Effect = "Allow",
#       Principal = {
#         Service = "events.amazonaws.com"
#       },
#       Action = "sts:AssumeRole"
#     }]
#   })
# }

# resource "aws_iam_role_policy" "eventbridge_ec2_policy" {
#   name = "${module.workspace.organization}-ec2-control-policy-${module.workspace.environment}"
#   role = aws_iam_role.eventbridge_ec2_control.id

#   policy = jsonencode({
#     Version = "2012-10-17",
#     Statement = [
#       {
#         Effect   = "Allow",
#         Action   = ["ec2:StartInstances", "ec2:StopInstances"],
#         Resource = "*"
#       }
#     ]
#   })
# }

# # Regra para PARAR às 19h (UTC = 22h se for BRT)
# resource "aws_cloudwatch_event_rule" "stop_ec2_at_19h" {
#   name = "${module.workspace.organization}-stop-ec2-at-19h-${module.workspace.environment}"
#   schedule_expression = "cron(0 22 * * ? *)" # 22h UTC = 19h BRT
# }

# resource "aws_cloudwatch_event_target" "stop_ec2_target" {
#   rule      = aws_cloudwatch_event_rule.stop_ec2_at_19h.name
#   arn       = "arn:aws:ec2:${var.region}:${data.aws_caller_identity.current.account_id}:instance/${var.instance_id}"
#   role_arn  = aws_iam_role.eventbridge_ec2_control.arn
#   input     = jsonencode({ InstanceIds = [var.instance_id] })
# }

# # Regra para LIGAR às 9h (UTC = 12h)
# resource "aws_cloudwatch_event_rule" "start_ec2_at_9h" {
#   name = "${module.workspace.organization}-start-ec2-at-9h-${module.workspace.environment}"
#   schedule_expression = "cron(0 12 * * ? *)" # 12h UTC = 9h BRT
# }

# resource "aws_cloudwatch_event_target" "start_ec2_target" {
#   rule      = aws_cloudwatch_event_rule.start_ec2_at_9h.name
#   arn       = "arn:aws:ec2:${var.region}:${data.aws_caller_identity.current.account_id}:instance/${var.instance_id}"
#   role_arn  = aws_iam_role.eventbridge_ec2_control.arn
#   input     = jsonencode({ InstanceIds = [var.instance_id] })
# }


