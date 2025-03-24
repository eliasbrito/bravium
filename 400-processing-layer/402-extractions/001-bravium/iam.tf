# =============================================================================
# =============================== INGESTION LAMBDA Bravium ====================
# =============================================================================
resource "aws_iam_role" "iam_role_extraction_bravium_lambda" {
  name = "${module.workspace.organization}-lambda-extraction_bravium-${module.workspace.environment}-role"
  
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

resource "aws_iam_policy" "iam_policy_extraction_bravium_lambda" {
  	name = "${module.workspace.organization}-lambda-extraction_bravium-${module.workspace.environment}-policy"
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
			"Effect": "Allow",
			"Action": [						
				"s3:ListBucket",
				"s3:PutObject"
				
			],
			"Resource": [
				"${data.aws_ssm_parameter.ssm_param_raw_bucket_arn.value}",
				"${data.aws_ssm_parameter.ssm_param_raw_bucket_arn.value}/*"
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
			"Action":  [
				"ssm:GetParameter",
				"ssm:PutParameter"
      			],
			"Resource": [
				"${aws_ssm_parameter.extraction_bravium_lambda_function_parameter_date_insert_extraction.arn}",
                "${aws_ssm_parameter.extraction_bravium_lambda_function_parameter_date_update_extraction.arn}"
			]
		},
		{
			"Effect": "Allow",
			"Action": [						
				"dynamodb:UpdateItem",
        "dynamodb:GetItem"
			],
			"Resource": [
				"${data.aws_ssm_parameter.dynamodb_config_ingestion_tables_arn.value}"
			]
		},
		{
			"Effect": "Allow",
			"Action":  [
				"secretsmanager:GetSecretValue"
      			],
			"Resource": [
				"*"
			]
		},
    	{
      		"Effect": "Allow",
     		 "Action": [
       		 "kms:Decrypt"
      		],
      			"Resource": [
        		"arn:aws:kms:us-east-1:532931296774:key/54972102-2a0c-4705-bf17-e0fe88c2022f"
      		]
    	}
	]
}
EOF
}

resource "aws_iam_policy_attachment" "extraction_bravium_policy_attach" {
  name       = "${module.workspace.organization}-extraction_bravium-lambda-policy-attach-${module.workspace.environment}"
  roles 	 = [aws_iam_role.iam_role_extraction_bravium_lambda.name]
  policy_arn = aws_iam_policy.iam_policy_extraction_bravium_lambda.arn
}
