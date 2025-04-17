######################################################################################################################
# ROLE AND POLICY RAW TO CLEANED
######################################################################################################################
resource "aws_iam_role" "role_raw_to_cleaned" {
  name               = "${module.workspace.organization}-job-raw-to-cleaned-role-${module.workspace.environment}"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Sid    = ""
        Principal = {
          Service = "glue.amazonaws.com"
        }
      },
    ]
  })
}

resource "aws_iam_policy" "policy_raw_to_cleaned" {
  name        = "${module.workspace.organization}-job-raw-to-cleaned-policy-${module.workspace.environment}"
  path        = "/"
  description = "Policy to job glue raw to cleaned"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = [
            "s3:GetObject",
            "s3:ListBucket"
        ],
        Effect = "Allow",
        Resource = [
            "${data.aws_ssm_parameter.ssm_param_raw_bucket.value}",
            "${data.aws_ssm_parameter.ssm_param_raw_bucket.value}/*",
            "${data.aws_ssm_parameter.ssm_param_support_bucket.value}",
            "${data.aws_ssm_parameter.ssm_param_support_bucket.value}/*"
        ]
      },
      {
        Action = [
            "s3:GetObject", # <-- Preciso desta permissão para ler os metadados do Iceberg
            "s3:PutObject",
            "s3:ListBucket",
            "s3:DeleteObject"
        ],
        Effect = "Allow",
        Resource = [
            "${data.aws_ssm_parameter.ssm_param_cleaned_bucket.value}",
            "${data.aws_ssm_parameter.ssm_param_cleaned_bucket.value}/*"
        ]
      },
      {
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ],
         Effect   = "Allow",
         Resource = [
            "arn:aws:logs:*:*:/aws-glue/*"
          ]
       },
       {
         "Effect": "Allow",
         "Action": [
            "dynamodb:Scan",
            "dynamodb:Query"
          ]
         "Resource": "${data.aws_ssm_parameter.ssm_dynamodb_config_table_arn.value}"
       },
       {
        Effect = "Allow",
        Action = [
            "glue:CreateTable",
            "glue:GetTable",
            "glue:UpdateTable",
            "glue:GetDatabase",
            "glue:GetTables",
            "glue:GetPartitions",
            "glue:GetPartition",
            "glue:CreatePartition",
            "glue:UpdatePartition",
            "glue:DeletePartition",
            "glue:BatchCreatePartition",
            "glue:BatchDeletePartition",
            "glue:BatchGetPartition",
            "glue:GetTableVersion",
            "glue:GetTableVersions",
            "glue:DeleteTable",
            "glue:DeleteTableVersion",
            "glue:BatchDeleteTableVersion",
            "glue:BatchGetTableVersion"

        ],
        Resource = [
            "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.current.account_id}:database/*",
            "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.current.account_id}:catalog",
            "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.current.account_id}:table/*/*"
        ]
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "policy_attachment_raw_to_cleaned" {
  role       = "${aws_iam_role.role_raw_to_cleaned.name}"
  policy_arn = "${aws_iam_policy.policy_raw_to_cleaned.arn}"
}

######################################################################################################################
# ROLE AND POLICY CLEANED TO CURATED
######################################################################################################################
resource "aws_iam_role" "role_cleaned_to_curated" {
  name               = "${module.workspace.organization}-job-cleaned-to-curated-role-${module.workspace.environment}"
  assume_role_policy = jsonencode({
    Version          = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Sid    = ""
        Principal = {
          Service = "glue.amazonaws.com"
        }
      },
    ]
  })
}

resource "aws_iam_policy" "policy_cleaned_to_curated" {
  name        = "${module.workspace.organization}-job-cleaned-to-curated-policy-${module.workspace.environment}"
  path        = "/"
  description = "Policy to job glue cleaned to curated"
  policy      = jsonencode({
    Version   = "2012-10-17"
    Statement = [
      {
        Action = [
            "s3:GetObject",
            "s3:ListBucket"
        ],
        Effect = "Allow",
        Resource = [
            "${data.aws_ssm_parameter.ssm_param_cleaned_bucket.value}",
            "${data.aws_ssm_parameter.ssm_param_cleaned_bucket.value}/*",
            "${data.aws_ssm_parameter.ssm_param_curated_bucket.value}",
            "${data.aws_ssm_parameter.ssm_param_curated_bucket.value}/*",
            "${data.aws_ssm_parameter.ssm_param_support_bucket.value}",
            "${data.aws_ssm_parameter.ssm_param_support_bucket.value}/*"
        ]
      },
      {
        Action = [
            "s3:PutObject",
            "s3:ListBucket",
            "s3:GetObject",
            "s3:DeleteObject"
        ],
        Effect = "Allow",
        Resource = [
            "${data.aws_ssm_parameter.ssm_param_curated_bucket.value}",
            "${data.aws_ssm_parameter.ssm_param_curated_bucket.value}/*",
            "${data.aws_ssm_parameter.ssm_param_cleaned_bucket.value}",
            "${data.aws_ssm_parameter.ssm_param_cleaned_bucket.value}/*",
            "${data.aws_ssm_parameter.ssm_param_support_bucket.value}",
            "${data.aws_ssm_parameter.ssm_param_support_bucket.value}/*"
        ]
      },
      {
          "Effect": "Allow",
          "Action": [
              "ec2:DescribeSubnets",
              "ec2:DescribeVpcEndpoints",
              "ec2:DescribeSecurityGroups",
              "ec2:DescribeRouteTables",
              "ec2:DescribeNetworkInterfaces",
              "ec2:CreateNetworkInterface",
              "ec2:AttachNetworkInterface",
              "ec2:DeleteNetworkInterface",
              "ec2:DetachNetworkInterface",
              "ec2:CreateTags",
              "redshift:DescribeClusters",
              "redshift:GetClusterCredentials"
            ],
            "Resource": "*"
      },
      {
          "Effect": "Allow",
          "Action": [
              "secretsmanager:GetSecretValue"
          ],
          "Resource": "arn:aws:secretsmanager:us-east-1:532931296774:secret:dev/redshift-creds/master-Cweqtr"
      },
      {
        Action = [
            "s3:GetBucketLocation"
        ],
        Effect = "Allow",
        Resource = [
          "arn:aws:s3:::*"
        ]
      },
      {
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ],
         Effect   = "Allow",
         Resource = [
            "arn:aws:logs:*:*:/aws-glue/*"
          ]
       },
       {
         "Effect": "Allow",
         "Action": [
            "dynamodb:Scan",
            "dynamodb:Query"
          ]
         "Resource": "${data.aws_ssm_parameter.ssm_dynamodb_config_table_arn.value}"
       },
       {
        Effect = "Allow",
        Action = [
            "glue:CreateTable",
            "glue:GetTable",
            "glue:UpdateTable",
            "glue:GetDatabase",
            "glue:GetTables",
            "glue:GetPartitions",
            "glue:GetPartition",
            "glue:CreatePartition",
            "glue:UpdatePartition",
            "glue:DeletePartition",
            "glue:BatchCreatePartition",
            "glue:BatchDeletePartition",
            "glue:BatchGetPartition",
            "glue:GetTableVersion",
            "glue:GetTableVersions",
            "glue:DeleteTable",
            "glue:DeleteTableVersion",
            "glue:BatchDeleteTableVersion",
            "glue:BatchGetTableVersion",
            "glue:GetConnection"
        ],
        Resource = [
            "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.current.account_id}:catalog",
            "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.current.account_id}:table/*/*",
            "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.current.account_id}:database/*",
            "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.current.account_id}:connection/*"
        ]
      },
      {
      "Effect": "Allow",
      "Action": [
        "lakeformation:GetDataAccess"
      ],
      "Resource": "*"
      },
      {
        "Effect": "Allow",
        "Action": [
            "athena:StartQueryExecution",
            "athena:GetQueryExecution",
            "athena:GetQueryResults"
        ],
        "Resource": [
            "arn:aws:athena:${var.aws_region}:${data.aws_caller_identity.current.account_id}:workgroup/*"
        ]
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "policy_attachment_cleaned_to_curated" {
  role       = "${aws_iam_role.role_cleaned_to_curated.name}"
  policy_arn = "${aws_iam_policy.policy_cleaned_to_curated.arn}"
}


