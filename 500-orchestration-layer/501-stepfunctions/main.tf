######################################################################################################################
# DATA INPUT CONFIGURATION
######################################################################################################################
data "aws_caller_identity" "current" {}

data "aws_ssm_parameter" "bravium_raw_to_cleaned_job_name" {
  name            = "/${module.workspace.environment}/bravium-job-raw-to-cleaned/name"
  with_decryption = true
}

data "aws_ssm_parameter" "bravium_raw_to_cleaned_job_arn" {
  name            = "/${module.workspace.environment}/bravium-job-raw-to-cleaned/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "bravium_cleaned_to_curated_job_name" {
  name            = "/${module.workspace.environment}/bravium-job-cleaned-to-curated/name"
  with_decryption = true
}

data "aws_ssm_parameter" "bravium_cleaned_to_curated_job_arn" {
  name            = "/${module.workspace.environment}/bravium-job-cleaned-to-curated/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "ambev_raw_to_cleaned_job_name" {
  name            = "/${module.workspace.environment}/ambev-job-raw-to-cleaned/name"
  with_decryption = true
}

data "aws_ssm_parameter" "ambev_raw_to_cleaned_job_arn" {
  name            = "/${module.workspace.environment}/ambev-job-raw-to-cleaned/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "ambev_cleaned_to_curated_job_name" {
  name            = "/${module.workspace.environment}/ambev-job-cleaned-to-curated/name"
  with_decryption = true
}

data "aws_ssm_parameter" "ambev_cleaned_crawler_name" {
  name            = "/${module.workspace.environment}/cleaned-crawler/name"
  with_decryption = true
}

data "aws_ssm_parameter" "ambev_curated_crawler_name" {
  name            = "/${module.workspace.environment}/curated-crawler/name"
  with_decryption = true
}


data "aws_ssm_parameter" "ambev_cleaned_to_curated_job_arn" {
  name            = "/${module.workspace.environment}/ambev-job-cleaned-to-curated/arn"
  with_decryption = true
}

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
    "QueryLanguage": "JSONata",
    "StartAt": "Lambda Invoke",
    "States": {
      "Lambda Invoke": {
        "Arguments": {
          "FunctionName": "${data.aws_ssm_parameter.ingestion_event_lambda_function.value}:$LATEST",
          "Payload": "{% $states.input %}"
        },
        "Next": "Parallel",
        "Output": "{% $states.result.Payload %}",
        "Resource": "arn:aws:states:::lambda:invoke",
        "Retry": [
          {
            "BackoffRate": 2,
            "ErrorEquals": [
              "Lambda.ServiceException",
              "Lambda.AWSLambdaException",
              "Lambda.SdkClientException",
              "Lambda.TooManyRequestsException"
            ],
            "IntervalSeconds": 1,
            "JitterStrategy": "FULL",
            "MaxAttempts": 3
          }
        ],
        "Type": "Task"
      },
      "Parallel": {
        "Branches": [
          {
            "StartAt": "Bravium",
            "States": {
              "Bravium": {
                "ItemProcessor": {
                  "ProcessorConfig": {
                    "Mode": "INLINE"
                  },
                  "StartAt": "Lambda Bravium",
                  "States": {
                    "Lambda Bravium": {
                      "Arguments": {
                        "FunctionName": "${data.aws_ssm_parameter.extraction_bravium_lambda_function.value}:$LATEST",
                        "Payload": "{% $states.input %}"
                      },
                      "Output": "{% $states.result.Payload %}",
                      "Resource": "arn:aws:states:::lambda:invoke",
                      "Retry": [
                        {
                          "BackoffRate": 2,
                          "ErrorEquals": [
                            "Lambda.ServiceException",
                            "Lambda.AWSLambdaException",
                            "Lambda.SdkClientException",
                            "Lambda.TooManyRequestsException"
                          ],
                          "IntervalSeconds": 1,
                          "JitterStrategy": "FULL",
                          "MaxAttempts": 3
                        }
                      ],
                      "Type": "Task",
                      "End": true
                    }
                  }
                },
                "Items": "{% ($states.input.process_lambda) %}",
                "MaxConcurrency": 6,
                "Type": "Map",
                "End": true
              }
            }
          },
          {
            "StartAt": "Ambev ou Bravium",
            "States": {
              "Ambev ou Bravium": {
                "End": true,
                "ItemProcessor": {
                  "ProcessorConfig": {
                    "Mode": "INLINE"
                  },
                  "StartAt": "ECS Load Raw Layer",
                  "States": {
                    "ECS Load Raw Layer": {
                      "Arguments": {
                        "Cluster": "${data.aws_ssm_parameter.ssm_param_ecs_cluster.value}",
                        "LaunchType": "FARGATE",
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
                              "Environment": [
                                {
                                  "Name": "INPUT",
                                  "Value": "{% $string($states.input) %}"
                                },
                                {
                                  "Name": "TASK_TOKEN_ENV_VARIABLE",
                                  "Value": "{% $states.context.Task.Token %}"
                                }
                              ],
                              "Name": "${module.workspace.organization}-ecs-extraction-${module.workspace.environment}"
                            }
                          ]
                        },
                        "TaskDefinition": "${data.aws_ssm_parameter.aws_ecs_task_definition.value}"
                      },
                      "End": true,
                      "Resource": "arn:aws:states:::ecs:runTask.sync",
                      "Type": "Task"
                    }
                  }
                },
                "Items": "{% ($states.input.process_ecs) %}",
                "MaxConcurrency": 4,
                "Type": "Map"
              }
            }
          }
        ],
        "Type": "Parallel",
        "Next": "Glue Jobs Processing"
      },
      "Glue Jobs Processing" : {
        "Type" : "Parallel",
        "End": true,
        "Branches" : [
          {
            "StartAt" : "Ambev Raw to Cleaned",
            "States" : {
              "Ambev Raw to Cleaned" : {
                "Type" : "Task",
                "Resource" : "arn:aws:states:::glue:startJobRun.sync",
                "Arguments" : {
                  "JobName" : "${data.aws_ssm_parameter.ambev_raw_to_cleaned_job_name.value}"
                },
                "Next" : "Start Ambev Cleaned Crawler"
              },
              "Start Ambev Cleaned Crawler" : {
                "Type" : "Task",
                "Arguments" : {
                  "Name" : "${data.aws_ssm_parameter.ambev_cleaned_crawler_name.value}"
                },
                "Resource" : "arn:aws:states:::aws-sdk:glue:startCrawler",
                "Next" : "Get Ambev Cleaned Crawler"
              },
              "Get Ambev Cleaned Crawler" : {
                "Type" : "Task",
                "Arguments" : {
                  "Name" : "${data.aws_ssm_parameter.ambev_cleaned_crawler_name.value}"
                },
                "Resource" : "arn:aws:states:::aws-sdk:glue:getCrawler",
                "Next" : "Choice Ambev Cleaned Crawler Execution"
              },
              "Choice Ambev Cleaned Crawler Execution" : {
                "Type" : "Choice",
                "Choices" : [
                  {
                    "Condition": "{% $Crawler.State = 'READY' %}"
                    "Next" : "Ambev Cleaned to Curated"
                  }
                ],
                "Default" : "Cleaned Waits"
              },
              "Cleaned Waits" : {
                "Type" : "Wait",
                "Seconds" : 30,
                "Next" : "Get Ambev Cleaned Crawler"
              },
              "Ambev Cleaned to Curated" : {
                "Type" : "Task",
                "Resource" : "arn:aws:states:::glue:startJobRun.sync",
                "Arguments" : {
                  "JobName" : "${data.aws_ssm_parameter.ambev_cleaned_to_curated_job_name.value}"
                },
                "Next" : "Start Ambev Curated Crawler"
              },
              "Start Ambev Curated Crawler" : {
                "Type" : "Task",
                "Arguments" : {
                  "Name" : "${data.aws_ssm_parameter.ambev_curated_crawler_name.value}"
                },
                "Resource" : "arn:aws:states:::aws-sdk:glue:startCrawler",
                "Next" : "Get Ambev Curated Crawler"
              },
              "Get Ambev Curated Crawler" : {
                "Type" : "Task",
                "Arguments" : {
                  "Name" : "${data.aws_ssm_parameter.ambev_curated_crawler_name.value}"
                },
                "Resource" : "arn:aws:states:::aws-sdk:glue:getCrawler",
                "Next" : "Choice Ambev Curated Crawler Execution"
              },
              "Choice Ambev Curated Crawler Execution" : {
                "Type" : "Choice",
                "Choices" : [
                  {
                    "Condition": "{% $Crawler.State = 'READY' %}"
                    "Next": "Ambev Parallel Success"
                  }
                ],
                "Default" : "Curated Waits"
              },
              "Curated Waits" : {
                "Type" : "Wait",
                "Seconds" : 30,
                "Next" : "Get Ambev Curated Crawler"
              },
              "Ambev Parallel Success" : {
                "Type" : "Succeed"
              }
            }
          },
          {
            "StartAt" : "Bravium Raw to Cleaned",
            "States" : {
              "Bravium Raw to Cleaned": {
                "Type": "Task",
                "Resource": "arn:aws:states:::glue:startJobRun.sync",
                "Arguments": {
                  "JobName": "${data.aws_ssm_parameter.bravium_raw_to_cleaned_job_name.value}"
                },
                "Next": "Bravium Cleaned to Curated"
              },
              "Bravium Cleaned to Curated": {
                "Type": "Task",
                "Resource": "arn:aws:states:::glue:startJobRun.sync",
                "Arguments": {
                  "JobName": "${data.aws_ssm_parameter.bravium_cleaned_to_curated_job_name.value}"
                },
                "End": true
              }
            }
          },
        ]
      }
    }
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




