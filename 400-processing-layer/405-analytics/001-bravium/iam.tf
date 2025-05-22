######################################################################################################################
# ROLE AND POLICY LAMBDDA analytics 
######################################################################################################################
resource "aws_iam_role" "iam_role_analytics_bravium_lambda" {
  name = "${module.workspace.organization}-analytics-bravium-${module.workspace.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Sid    = ""
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      },
    ]
  })
}

resource "aws_iam_policy" "iam_policy_analytics_bravium_lambda" {
  name   = "${module.workspace.organization}-analytics-bravium-${module.workspace.environment}"
  policy = <<EOT
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "*",
      "Effect": "Allow"
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:Scan",
        "dynamodb:Query"
      ],
      "Resource": [
        "${data.aws_ssm_parameter.dynamodb_config_ingestion_tables_arn.value}"
      ]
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
		},
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": [
        "${data.aws_ssm_parameter.redshift_credentials_secret.value}"
      ]
    }
  ]
}
EOT
}


resource "aws_iam_policy_attachment" "analytics_bravium_policy_attach" {
  name       = "${module.workspace.organization}-analytics-bravium-lambda-policy-attach-${module.workspace.environment}"
  roles      = [aws_iam_role.iam_role_analytics_bravium_lambda.name]
  policy_arn = aws_iam_policy.iam_policy_analytics_bravium_lambda.arn
}