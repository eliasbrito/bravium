# ######################################################################################################################
# # ECS - TASK ROLE/POLICY
# ######################################################################################################################
# POLICY
resource "aws_iam_policy" "ecs_task_policy" {
  name   = "${module.workspace.organization}-ecs-redshift-load-ambev-task-policy-${module.workspace.environment}"
  policy = <<EOF
{
	"Version": "2012-10-17",
	"Statement": [
		{
			"Effect": "Allow",
			"Action":  [
				"secretsmanager:GetSecretValue"
      		],
			"Resource": [
				"arn:aws:secretsmanager:${var.aws_region}:${data.aws_caller_identity.current.account_id}:secret:*"
			]
		},
		{
      "Action": [
          "states:SendTaskSuccess",
          "states:SendTaskFailure",
          "states:DescribeStateMachine",
          "states:ListStateMachines",
          "states:StartExecution"
      ],
      "Effect": "Allow",
      "Resource": "arn:aws:states:us-east-1:${data.aws_caller_identity.current.account_id}:*"
    },
    {
        "Action": [
            "dynamodb:*"
        ],
        "Effect": "Allow",
        "Resource": [
          "${data.aws_ssm_parameter.dynamodb_config_ingestion_tables_arn.value}"
        ]
    }
	]
}
EOF
}

# ROLE
resource "aws_iam_role" "ecs_task_role" {
  name               = "${module.workspace.organization}-ecs-redshift-load-ambev-task-role-${module.workspace.environment}"
  path               = "/"
  assume_role_policy = data.aws_iam_policy_document.ecs_task_iam_policy.json
}

# ASSUME ROLE
data "aws_iam_policy_document" "ecs_task_iam_policy" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

# ATTACHMENT
resource "aws_iam_role_policy_attachment" "ecs_task_role_attachment" {
  role       = aws_iam_role.ecs_task_role.name
  policy_arn = aws_iam_policy.ecs_task_policy.arn
}

# ######################################################################################################################
# # ECS - EXECUTION ROLE/POLICY
# ######################################################################################################################
# POLICY
resource "aws_iam_policy" "ecs_execution_policy" {
  name   = "${module.workspace.organization}-ecs-redshift-load-ambev-execution-policy-${module.workspace.environment}"
  policy = <<EOF
{
	"Version": "2012-10-17",
	"Statement": [
		{
			"Effect": "Allow",
			"Action": [
				"logs:CreateLogStream",
				"logs:CreateLogGroup",
				"logs:PutLogEvents",
				"logs:GetLogEvents",
				"logs:GetLogRecord",
				"logs:GetLogGroupFields",
				"logs:GetQueryResults"
			],
			"Resource": [
				"*"
			]
		},
    {
      "Action": [
          "ecr:GetAuthorizationToken",
          "ecr:BatchCheckLayerAvailability",
          "ecr:GetDownloadUrlForLayer",
          "ecr:BatchGetImage"
      ],
      "Effect": "Allow",
      "Resource": "*"
    },
		{
			"Effect": "Allow",
			"Action":  [
				"ec2:DescribeNetworkInterfaces",
				"ec2:CreateNetworkInterface",			
				"ec2:AttachNetworkInterface",
				"ec2:DeleteNetworkInterface"
      			],
			"Resource": [
				"*"
			]
		}
	]
}
EOF
}

# ROLE
resource "aws_iam_role" "ecs_execution_role" {
  name               = "${module.workspace.organization}-ecs-redshift-load-ambev-execution-role-${module.workspace.environment}"
  path               = "/"
  assume_role_policy = data.aws_iam_policy_document.ecs_execution_iam_policy.json
}

# ASSUME ROLE
data "aws_iam_policy_document" "ecs_execution_iam_policy" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

# ATTACHMENT
resource "aws_iam_role_policy_attachment" "ecs_execution_role_attachment" {
  role       = aws_iam_role.ecs_execution_role.name
  policy_arn = aws_iam_policy.ecs_execution_policy.arn
}
