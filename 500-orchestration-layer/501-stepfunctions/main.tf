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

data "aws_ssm_parameter" "ambev_cleaned_crawler_arn" {
  name            = "/${module.workspace.environment}/cleaned-crawler/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "ambev_curated_crawler_arn" {
  name            = "/${module.workspace.environment}/curated-crawler/arn"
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

data "aws_ssm_parameter" "ssm_param_ecs_readshift_load_ambev_cluster" {
  name      =  "/${module.workspace.environment}/ecs-redshift-load-ambev/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "aws_ecs_task_definition" {
  name      = "/${module.workspace.environment}/${var.ecs_cluster_name}-task-definition/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "aws_ecs_readshift_load_ambev_task_definition" {
  name      = "/${module.workspace.environment}/ecs-redshift-load-ambev-task-definition/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "task_security_group" {  
  name            = "/${module.workspace.environment}/ecs-full-load-sg/id"
  with_decryption = true
}

data "aws_ssm_parameter" "redshift_vpc_sg" {
  name            = "/${module.workspace.environment}/redshift-sg/id"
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

data "aws_ssm_parameter" "aws_ecs_task_redshift_load_ambev_execution_role_arn" {  
  name            = "/${module.workspace.environment}/ecs-redshift-load-ambev-execution-task-definition-role/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "aws_ecs_task_redshift_load_ambev_definition_role_arn" {  
  name            = "/${module.workspace.environment}/ecs-redshift-load-ambev-task-task-definition-role/arn"
  with_decryption = true
}

data "aws_ssm_parameter" "analytics_bravium_lambda_function_parameter_arn" {
  name      = "/${module.workspace.environment}/lambda-function-analytics-bravium/arn"
}


data "aws_ssm_parameter" "analytics_ambev_lambda_function_parameter_arn" {
  name      = "/${module.workspace.environment}/lambda-function-analytics-ambev/arn"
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
            "Glue Jobs Processing": {
              "Branches": [
                {
                  "StartAt": "Choice",
                  "States": {
                    "Choice": {
                      "Type": "Choice",
                      "Choices": [
                        {
                          "Next": "Ambev Raw to Cleaned",
                          "Condition": "{% ($states.input.ambev_processing) = (true) %}"
                        }
                      ],
                      "Default": "Ambev Parallel Success"
                    },
                    "Ambev Cleaned to Curated": {
                      "Arguments": {
                        "JobName": "${data.aws_ssm_parameter.ambev_cleaned_to_curated_job_name.value}"
                      },
                      "Next": "Start Ambev Curated Crawler",
                      "Resource": "arn:aws:states:::glue:startJobRun.sync",
                      "Type": "Task"
                    },
                    "Ambev Parallel Success": {
                      "Type": "Succeed"
                    },
                    "Ambev Raw to Cleaned": {
                      "Arguments": {
                        "JobName": "${data.aws_ssm_parameter.ambev_raw_to_cleaned_job_name.value}"
                      },
                      "Next": "Start Ambev Cleaned Crawler",
                      "Resource": "arn:aws:states:::glue:startJobRun.sync",
                      "Type": "Task"
                    },
                    "Choice Ambev Cleaned Crawler Execution": {
                      "Choices": [
                        {
                          "Condition": "{% ($states.input.Crawler.State) = (\"READY\") %}",
                          "Next": "Ambev Cleaned to Curated"
                        }
                      ],
                      "Default": "Cleaned Waits",
                      "Type": "Choice"
                    },
                    "Choice Ambev Curated Crawler Execution": {
                      "Choices": [
                        {
                          "Condition": "{% ($states.input.Crawler.State) = (\"READY\") %}",
                          "Next": "Load Ambev Redshift"
                        }
                      ],
                      "Default": "Curated Waits",
                      "Type": "Choice"
                    },
                    "Cleaned Waits": {
                      "Next": "Get Ambev Cleaned Crawler",
                      "Seconds": 30,
                      "Type": "Wait"
                    },
                    "Curated Waits": {
                      "Next": "Get Ambev Curated Crawler",
                      "Seconds": 30,
                      "Type": "Wait"
                    },
                    "Get Ambev Cleaned Crawler": {
                      "Arguments": {
                        "Name": "${data.aws_ssm_parameter.ambev_cleaned_crawler_name.value}"
                      },
                      "Next": "Choice Ambev Cleaned Crawler Execution",
                      "Resource": "arn:aws:states:::aws-sdk:glue:getCrawler",
                      "Type": "Task"
                    },
                    "Get Ambev Curated Crawler": {
                      "Arguments": {
                        "Name": "${data.aws_ssm_parameter.ambev_curated_crawler_name.value}"
                      },
                      "Next": "Choice Ambev Curated Crawler Execution",
                      "Resource": "arn:aws:states:::aws-sdk:glue:getCrawler",
                      "Type": "Task"
                    },
                    "Load Ambev Redshift": {
                      "Arguments": {
                        "Cluster": "${data.aws_ssm_parameter.ssm_param_ecs_readshift_load_ambev_cluster.value}",
                        "LaunchType": "FARGATE",
                        "NetworkConfiguration": {
                          "AwsvpcConfiguration": {
                            "AssignPublicIp": "ENABLED",
                            "SecurityGroups": [
                              "${data.aws_ssm_parameter.redshift_vpc_sg.value}"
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
                              "Name": "${module.workspace.organization}-ecs-redshift-load-ambev-${module.workspace.environment}"
                            }
                          ]
                        },
                        "TaskDefinition": "${data.aws_ssm_parameter.aws_ecs_readshift_load_ambev_task_definition.value}"
                      },
                      "Resource": "arn:aws:states:::ecs:runTask.sync",
                      "Next": "Ambev Parallel Success",
                      "Type": "Task"
                    },
                    "Start Ambev Cleaned Crawler": {
                      "Arguments": {
                        "Name": "${data.aws_ssm_parameter.ambev_cleaned_crawler_name.value}"
                      },
                      "Next": "Get Ambev Cleaned Crawler",
                      "Resource": "arn:aws:states:::aws-sdk:glue:startCrawler",
                      "Type": "Task"
                    },
                    "Start Ambev Curated Crawler": {
                      "Arguments": {
                        "Name": "${data.aws_ssm_parameter.ambev_curated_crawler_name.value}"
                      },
                      "Next": "Get Ambev Curated Crawler",
                      "Resource": "arn:aws:states:::aws-sdk:glue:startCrawler",
                      "Type": "Task"
                    }
                  }
                },
                {
                  "StartAt": "Bravium Raw to Cleaned",
                  "States": {
                    "Bravium Cleaned to Curated": {
                      "Arguments": {
                        "JobName": "${data.aws_ssm_parameter.bravium_cleaned_to_curated_job_name.value}"
                      },
                      "Next": "Load Bravium Redshift",
                      "Resource": "arn:aws:states:::glue:startJobRun.sync",
                      "Type": "Task"
                    },
                    "Bravium Raw to Cleaned": {
                      "Arguments": {
                        "JobName": "${data.aws_ssm_parameter.bravium_raw_to_cleaned_job_name.value}"
                      },
                      "Next": "Bravium Cleaned to Curated",
                      "Resource": "arn:aws:states:::glue:startJobRun.sync",
                      "Type": "Task"
                    },
                    "Load Bravium Redshift": {
                      "Arguments": {
                        "FunctionName": "${data.aws_ssm_parameter.analytics_bravium_lambda_function_parameter_arn.value}:$LATEST",
                        "Payload": "{% $states.input %}"
                      },
                      "End": true,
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
                    }
                  }
                }
              ],
              "End": true,
              "Type": "Parallel",
              "Output": "{% $states.input %}",
              "Arguments": "{% $states.input %}"
            },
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
                      "End": true,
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
                            "End": true,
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
                          }
                        }
                      },
                      "Items": "{% ($states.input.process_lambda) %}",
                      "MaxConcurrency": 6,
                      "Type": "Map"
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
              "Next": "Glue Jobs Processing",
              "Type": "Parallel",
              "Output": "{% $states.input %}"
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




