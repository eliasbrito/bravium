#######################################################################################################################
# CLEANED CRAWLER ROLE/POLICY
#######################################################################################################################
resource "aws_iam_role" "ambev_cleaned_crawler_role" {
  name = "${module.workspace.organization}-ambev-cleaned-crawler-role-${module.workspace.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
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

resource "aws_iam_policy" "ambev_cleaned_crawler_policy" {
  name        = "${module.workspace.organization}-ambev-cleaned-crawler-policy-${module.workspace.environment}"
  path        = "/"
  description = "The ${module.workspace.organization} cleaned crawler policy."
  policy      = <<EOT
{
    "Version": "2012-10-17",
    "Statement": [
      {
        "Sid": "",
        "Action": [
          "s3:GetObject",
          "s3:ListBucket",
          "s3:PutObject"
        ],
        "Effect": "Allow",
        "Resource": [
            "${data.aws_ssm_parameter.cleaned_bucket_arn.value}",
            "${data.aws_ssm_parameter.cleaned_bucket_arn.value}/*"
        ]
      },
      {
        "Effect": "Allow",
        "Action": [
            "glue:*",
            "s3:GetBucketLocation",
            "s3:ListBucket",
            "s3:ListAllMyBuckets",
            "s3:GetBucketAcl",
            "iam:ListRolePolicies",
            "iam:GetRole",
            "iam:GetRolePolicy",
            "cloudwatch:PutMetricData"
        ],
        "Resource": [
            "*"
        ]
    },
    {
        "Effect": "Allow",
        "Action": [
            "logs:CreateLogGroup",
            "logs:CreateLogStream",
            "logs:PutLogEvents"
        ],
        "Resource": [
            "arn:aws:logs:*:*:/aws-glue/*"
        ]
    }
  ]
}
EOT
}

resource "aws_iam_role_policy_attachment" "cleaned_crawler_policy_attachment" {
  role       = aws_iam_role.ambev_cleaned_crawler_role.name
  policy_arn = aws_iam_policy.ambev_cleaned_crawler_policy.arn
}


#######################################################################################################################
# CURATED CRAWLER ROLE/POLICY
#######################################################################################################################
resource "aws_iam_role" "ambev_curated_crawler_role" {
  name = "${module.workspace.organization}-ambev-curated-crawler-role-${module.workspace.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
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

resource "aws_iam_policy" "ambev_curated_crawler_policy" {
  name        = "${module.workspace.organization}-ambev-curated-crawler-policy-${module.workspace.environment}"
  path        = "/"
  description = "The ${module.workspace.organization} curated crawler policy."
  policy      = <<EOT
{
    "Version": "2012-10-17",
    "Statement": [
      {
        "Sid": "",
        "Action": [
          "s3:GetObject",
          "s3:ListBucket",
          "s3:PutObject"
        ],
        "Effect": "Allow",
        "Resource": [
            "${data.aws_ssm_parameter.curated_bucket_arn.value}",
            "${data.aws_ssm_parameter.curated_bucket_arn.value}/*"
        ]
      },
      {
        "Effect": "Allow",
        "Action": [
            "glue:*",
            "s3:GetBucketLocation",
            "s3:ListBucket",
            "s3:ListAllMyBuckets",
            "s3:GetBucketAcl",
            "iam:ListRolePolicies",
            "iam:GetRole",
            "iam:GetRolePolicy",
            "cloudwatch:PutMetricData"
        ],
        "Resource": [
            "*"
        ]
    },
    {
        "Effect": "Allow",
        "Action": [
            "logs:CreateLogGroup",
            "logs:CreateLogStream",
            "logs:PutLogEvents"
        ],
        "Resource": [
            "arn:aws:logs:*:*:/aws-glue/*"
        ]
    }
  ]
}
EOT
}

resource "aws_iam_role_policy_attachment" "curated_crawler_policy_attachment" {
  role       = aws_iam_role.ambev_curated_crawler_role.name
  policy_arn = aws_iam_policy.ambev_curated_crawler_policy.arn
}
