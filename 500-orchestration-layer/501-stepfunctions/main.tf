######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
data "aws_caller_identity" "current" {}

# data "aws_ssm_parameter" "raw_to_cleaned_job_name" {
#   name            = "/${module.workspace.environment}/job-raw-to-cleaned/name"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "raw_to_cleaned_job_arn" {
#   name            = "/${module.workspace.environment}/job-raw-to-cleaned/arn"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "cleaned_to_curated_job_name" {
#   name            = "/${module.workspace.environment}/job-cleaned-to-curated/name"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "cleaned_to_curated_job_arn" {
#   name            = "/${module.workspace.environment}/job-cleaned-to-curated/arn"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "stepfunction_error_catch_topic" {
#   name            = "/${module.workspace.environment}/stepfunction-error-catch-topic/arn"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "cleaned_crawler_name" {  
#   name            = "/${module.workspace.environment}/cleaned-crawler/name"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "cleaned_crawler_arn" {  
#   name            = "/${module.workspace.environment}/cleaned-crawler/arn"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "curated_crawler_name" {  
#   name            = "/${module.workspace.environment}/curated-crawler/name"
#   with_decryption = true
# }

# data "aws_ssm_parameter" "curated_crawler_arn" {  
#   name            = "/${module.workspace.environment}/curated-crawler/arn"
#   with_decryption = true
# }

data "aws_ssm_parameter" "ssm_param_support_bucket"{
  name = "/${module.workspace.environment}/support-bucket/name"
} 

data "aws_ssm_parameter" "ingestion_event_lambda_function" {
  name            = "/${module.workspace.environment}/lambda-function-ingestion-event/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "extraction_bravium_lambda_function" {
  name            = "/${module.workspace.environment}/lambda-function-extraction-bravium/arn"
  with_decryption = true
 }

# data "aws_ssm_parameter" "curated_database_name" {
#   name            = "/${module.workspace.environment}/curated-database/name"
#   with_decryption = true
# }

data "aws_ssm_parameter" "ssm_param_ecs_cluster" {
  name      =  "/${module.workspace.environment}/${var.ecs_cluster_name}/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "aws_ecs_task_definition" {
  name      = "/${module.workspace.environment}/${var.ecs_cluster_name}-task-definition/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "task_security_group" {  
  name            = "/${module.workspace.environment}/ecs-full-load-sg/id"
  with_decryption = true
}

data "aws_ssm_parameter" "private_subnets" {
  count           = 2
  name            = "/${module.workspace.environment}/private-subnet-${count.index}/id"
  with_decryption = true
}
data "aws_ssm_parameter" "aws_task_definition_role_name" {  
  name            ="/${module.workspace.environment}/${var.ecs_cluster_name}-execution-task-definition-role/name"
  with_decryption = true
}

data "aws_ssm_parameter" "aws_ecs_task_definition_execution_role_arn" {  
  name            = "/${module.workspace.environment}/${var.ecs_cluster_name}-execution-task-definition-role/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "aws_ecs_task_definition_task_role_arn" {  
  name            = "/${module.workspace.environment}/${var.ecs_cluster_name}-task-task-definition-role/arn"
  with_decryption = true
}

######################################################################################################################
# RESOURCE CONFIGURATION
######################################################################################################################
resource "aws_sfn_state_machine" "state_machine" {
  name     = "${module.workspace.organization}-workflow-datalake-${module.workspace.environment}"
  role_arn = aws_iam_role.iam_role_for_step_function.arn
  type     = "STANDARD"

  logging_configuration {
    include_execution_data = false
    level                  = "OFF"
  }

  tracing_configuration {
    enabled = false
  }

  definition = jsonencode(
    {
    "Comment": "A description of my state machine",
    "StartAt": "Lambda Invoke",
    "States": {
      "Lambda Invoke": {
        "Type": "Task",
        "Resource": "arn:aws:states:::lambda:invoke",
        "Output": "{% $states.result.Payload %}",
        "Arguments": {
          "FunctionName": "${data.aws_ssm_parameter.ingestion_event_lambda_function.value}:$LATEST",
          "Payload": "{% $states.input %}"
        },
        "Retry": [
          {
            "ErrorEquals": [
              "Lambda.ServiceException",
              "Lambda.AWSLambdaException",
              "Lambda.SdkClientException",
              "Lambda.TooManyRequestsException"
            ],
            "IntervalSeconds": 1,
            "MaxAttempts": 3,
            "BackoffRate": 2,
            "JitterStrategy": "FULL"
          }
        ],
        "Next": "Parallel (1)"
      },
      "Parallel (1)": {
        "Type": "Parallel",
        "Branches": [
          {
            "StartAt": "Map",
            "States": {
              "Map": {
                "Type": "Map",
                "ItemProcessor": {
                  "ProcessorConfig": {
                    "Mode": "INLINE"
                  },
                  "StartAt": "Lambda Bravium",
                  "States": {
                    "Lambda Bravium": {
                      "Type": "Task",
                      "Resource": "arn:aws:states:::lambda:invoke",
                      "Output": "{% $states.result.Payload %}",
                      "Arguments": {
                        "FunctionName": "${data.aws_ssm_parameter.extraction_bravium_lambda_function.value}:$LATEST",
                        "Payload": "{% $states.input %}"
                      },
                      "Retry": [
                        {
                          "ErrorEquals": [
                            "Lambda.ServiceException",
                            "Lambda.AWSLambdaException",
                            "Lambda.SdkClientException",
                            "Lambda.TooManyRequestsException"
                          ],
                          "IntervalSeconds": 1,
                          "MaxAttempts": 3,
                          "BackoffRate": 2,
                          "JitterStrategy": "FULL"
                        }
                      ],
                      "End": true
                    }
                  }
                },
                "End": true,
                "Items": "{% ($states.input.process_lambda) %}",
                "MaxConcurrency": 6
              }
            }
          },
          {
            "StartAt": "Ambev ou Bravium",
            "States": {
              "Ambev ou Bravium": {
                "Type": "Map",
                "ItemProcessor": {
                  "ProcessorConfig": {
                    "Mode": "INLINE"
                  },
                  "StartAt": "ECS RunTask",
                  "States": {
                    "ECS RunTask": {
                      "Type": "Task",
                      "Resource": "arn:aws:states:::ecs:runTask.sync",
                      "Arguments": {
                        "LaunchType": "FARGATE",
                        "Cluster": "${data.aws_ssm_parameter.ssm_param_ecs_cluster.value}",
                        "TaskDefinition": "${data.aws_ssm_parameter.aws_ecs_task_definition.value}",
                        "NetworkConfiguration": {
                          "AwsvpcConfiguration": {
                            "AssignPublicIp": "ENABLED",
                            "SecurityGroups": [
                              "${var.security_group_sql_conn}"
                            ],
                            "Subnets": [
                              for idx in range(0, 2) : data.aws_ssm_parameter.private_subnets[idx].value
                            ]
                          }
                        },
                        "Overrides": {
                          "ContainerOverrides": [
                            {
                              "Name": "${module.workspace.organization}-ecs-extraction-${module.workspace.environment}",
                              "Environment": [
                                {
                                  "Name": "INPUT",
                                  "Value": "{% $string($states.input) %}"
                                },
                                {
                                  "Name": "TASK_TOKEN_ENV_VARIABLE",
                                  "Value": "{% $states.context.Task.Token %}"
                                }
                              ]
                            }
                          ]
                        }
                      },
                      "End": true
                    }
                  }
                },
                "Items": "{% ($states.input.process_ecs) %}",
                "End": true,
                "MaxConcurrency": 4
              }
            }
          }
        ],
        "End": true
      }
    },
    "QueryLanguage": "JSONata"
  }
  )
}

######################################################################################################################
# PARAMETER STORE OUTPUTS
######################################################################################################################
resource "aws_ssm_parameter" "state_machine" {
  name      = "/${module.workspace.environment}/step-function/arn"
  value     = "${aws_sfn_state_machine.state_machine.arn}"
  type      = "String"
}




