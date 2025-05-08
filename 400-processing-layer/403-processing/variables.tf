###########################################################
# VARIABLES
###########################################################
variable "aws_region" {
  default = "us-east-1"
}

variable "name_raw_to_cleaned" {
  description = "Job name"
  type        = string
  default     = "bravium-raw-to-cleaned"
}

variable "name_cleaned_to_curated" {
  description = "Job name"
  type        = string
  default     = "bravium-cleaned-to-curated"
}

variable "number_of_workers_raw_to_cleaned" {
  type        = number
  description = "The number of workers of a defined `worker_type` that are allocated when a job runs."
  default     = 2
}

variable "number_of_workers_cleaned_to_curated" {
  type        = number
  description = "The number of workers of a defined `worker_type` that are allocated when a job runs."
  default     = 2
}

variable "script_location_s3_raw_to_cleaned" {
  description = "Script location in S3"
  type        = string
  default     = "/glue_job/job_raw_to_cleaned/"
}

variable "script_location_s3_cleaned_to_curated" {
  description = "Script location in S3"
  type        = string
  default     = "/glue_job/job_cleaned_to_curated/"
}

variable "script_file_name_raw_to_cleaned" {
  description = "Script file name raw to cleaned"
  type        = string
  default     = "bravium_job_raw_to_cleaned.py"
}

variable "script_file_name_cleaned_to_curated" {
  description = "Script file name cleaned to curated"
  type        = string
  default     = "bravium_job_cleaned_to_curated.py"
}

variable "arguments_raw_to_cleaned" {
  description = "The map of default arguments for the job"
  type        = map(string)
  default     = {
    job_language        = "python"
    job_bookmark_option = "disabled"
    enable_job_insights = "false"
  }
}

variable "arguments_cleaned_to_curated" {
  description = "The map of default arguments for the job"
  type        = map(string)
  default     = {
    job_language        = "python"
    job_bookmark_option = "enabled"
    enable_job_insights = "false"
  }
}

variable "glue_version_cleaned_to_curated"{
  type        = string
  description = "The version of Glue to use."
  default     = "4.0"
}

variable "glue_version_raw_to_cleaned"{
  type        = string
  description = "The version of Glue to use."
  default     = "4.0"
}

variable "worker_type_cleaned_to_curated"{  
  type        = string
  description = "The type of predefined worker that is allocated when a job runs. Accepts a value of `Standard`, `G.1X`, or `G.2X`."
  default     = "G.1X"
}

variable "worker_type_raw_to_cleaned"{  
  type        = string
  description = "The type of predefined worker that is allocated when a job runs. Accepts a value of `Standard`, `G.1X`, or `G.2X`."
  default     = "G.1X"
}

variable "description_cleaned_to_curated" {
  description = "Description of the job"
  default     = "Glue job responsible for processing bucket data from cleaned to curated"
}

variable "description_raw_to_cleaned" {
  description = "Description of the job"
  default     = "Glue job responsible for processing bucket data from raw to cleaned"
}

variable "max_retries_cleaned_to_curated" {
  description = "The maximum number of times to retry this job if it fails"
  default     = 0
}

variable "max_retries_raw_to_cleaned" {
  description = "The maximum number of times to retry this job if it fails"
  default     = 0
}

variable "timeout_cleaned_to_curated" {
  description = "The job timeout in minutes"
  default     = 1440
}

variable "timeout_raw_to_cleaned" {
  description = "The job timeout in minutes"
  default     = 1440
}

variable "max_concurrent_cleaned_to_curated" {
  description = "The maximum number of concurrent runs allowed for a job"
  default     = 1
}

variable "max_concurrent_raw_to_cleaned" {
  description = "The maximum number of concurrent runs allowed for a job"
  default     = 1
}

# variable "extra_py_files_raw_to_cleaned" {
#   description = "The Amazon S3 paths for additional module with the functions used"
#   default     = ["src/functions/bravium_job_raw_to_cleaned.py"]
# }

# variable "extra_py_files_cleaned_to_curated" {
#   description = "The Amazon S3 paths for additional module with the functions used"
#   default     = ["src/functions/bravium_job_cleaned_to_curated.py"]
# }

variable "parameter_iceberg_cleaned_to_curated" {
  description = "Job parameter iceberg"
  default     = "iceberg"
}

variable "parameter_conf_cleaned_to_curated" {
  description = "Job parameter conf"
  default     = "spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions --conf spark.sql.catalog.glue_catalog=org.apache.iceberg.spark.SparkCatalog --conf spark.sql.catalog.glue_catalog.warehouse=s3://"
}


##################################################################################################
# AMBEV GLUE JOB VARIABLES
##################################################################################################

variable "name_ambev_raw_to_cleaned" {
  description = "Job name"
  type        = string
  default     = "ambev-raw-to-cleaned"
}

variable "name_ambev_cleaned_to_curated" {
  description = "Job name"
  type        = string
  default     = "ambev-cleaned-to-curated"
}

variable "number_of_workers_ambev_raw_to_cleaned" {
  type        = number
  description = "The number of workers of a defined `worker_type` that are allocated when a job runs."
  default     = 5
}

variable "number_of_workers_ambev_cleaned_to_curated" {
  type        = number
  description = "The number of workers of a defined `worker_type` that are allocated when a job runs."
  default     = 5
}

variable "script_location_s3_ambev_raw_to_cleaned" {
  description = "Script location in S3"
  type        = string
  default     = "/glue_job/job_ambev_raw_to_cleaned/"
}

variable "script_location_s3_ambev_cleaned_to_curated" {
  description = "Script location in S3"
  type        = string
  default     = "/glue_job/job_ambev_cleaned_to_curated/"
}

variable "script_file_name_ambev_raw_to_cleaned" {
  description = "Script file name raw to cleaned"
  type        = string
  default     = "ambev_job_raw_to_cleaned.py"
}

variable "script_file_name_ambev_cleaned_to_curated" {
  description = "Script file name cleaned to curated"
  type        = string
  default     = "ambev_job_cleaned_to_curated.py"
}

variable "arguments_ambev_raw_to_cleaned" {
  description = "The map of default arguments for the job"
  type        = map(string)
  default     = {
    job_language        = "python"
    job_bookmark_option = "disabled"
    enable_job_insights = "false"
  }
}

variable "arguments_ambev_cleaned_to_curated" {
  description = "The map of default arguments for the job"
  type        = map(string)
  default     = {
    job_language        = "python"
    job_bookmark_option = "enabled"
    enable_job_insights = "false"
  }
}

variable "glue_version_ambev_cleaned_to_curated"{
  type        = string
  description = "The version of Glue to use."
  default     = "4.0"
}

variable "glue_version_ambev_raw_to_cleaned"{
  type        = string
  description = "The version of Glue to use."
  default     = "4.0"
}

variable "worker_type_ambev_cleaned_to_curated"{  
  type        = string
  description = "The type of predefined worker that is allocated when a job runs. Accepts a value of `Standard`, `G.1X`, or `G.2X`."
  default     = "G.1X"
}

variable "worker_type_ambev_raw_to_cleaned"{  
  type        = string
  description = "The type of predefined worker that is allocated when a job runs. Accepts a value of `Standard`, `G.1X`, or `G.2X`."
  default     = "G.1X"
}

variable "description_ambev_cleaned_to_curated" {
  description = "Description of the job"
  default     = "Glue job responsible for processing bucket data from cleaned to curated"
}

variable "description_ambev_raw_to_cleaned" {
  description = "Description of the job"
  default     = "Glue job responsible for processing bucket data from raw to cleaned"
}

variable "max_retries_ambev_cleaned_to_curated" {
  description = "The maximum number of times to retry this job if it fails"
  default     = 0
}

variable "max_retries_ambev_raw_to_cleaned" {
  description = "The maximum number of times to retry this job if it fails"
  default     = 0
}

variable "timeout_ambev_cleaned_to_curated" {
  description = "The job timeout in minutes"
  default     = 120
}

variable "timeout_ambev_raw_to_cleaned" {
  description = "The job timeout in minutes"
  default     = 120
}

variable "max_concurrent_ambev_cleaned_to_curated" {
  description = "The maximum number of concurrent runs allowed for a job"
  default     = 1
}

variable "max_concurrent_ambev_raw_to_cleaned" {
  description = "The maximum number of concurrent runs allowed for a job"
  default     = 1
}

variable "extra_py_files_ambev_raw_to_cleaned" {
  description = "The Amazon S3 paths for additional module with the functions used"
  default     = ["src/functions/functions_ambev_raw_to_cleaned.py"]
}

variable "extra_py_files_ambev_cleaned_to_curated" {
  description = "The Amazon S3 paths for additional module with the functions used"
  default     = ["src/functions/functions_ambev_cleaned_to_curated.py"]
}

variable "parameter_iceberg_ambev_cleaned_to_curated" {
  description = "Job parameter iceberg"
  default     = "iceberg"
}

variable "parameter_conf_ambev_cleaned_to_curated" {
  description = "Job parameter conf"
  default     = "spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions --conf spark.sql.catalog.glue_catalog=org.apache.iceberg.spark.SparkCatalog --conf spark.sql.catalog.glue_catalog.warehouse=s3://"

}
variable "role_glue_job_arn" {
  description = "Glue job role arn"
  default     = ""
}


variable "support_bucket_name" {
  description = "Support bucket name"
  default     = ""
}

variable "source_bucket_name" {
  description = "Source bucket name"
  default     = ""
}

variable "destination_bucket_name" {
  description = "Destination bucket name"
  default     = ""
}

variable dynamodb_table_name {
  description = "Table name"
  type        = string
  default     = "config-ingestion-tables"
}

variable dynamodb_pk_value {
  description = "PK value"
  type        = string
  default     = "parameters#dl"
}

##################################################################################################
# AMBEV CRAWLER VARIABLES
##################################################################################################
variable "cleaned_crawler_targets" {
  description = "Buckets target paths"
  type        = any
  default     = [
    "dimpdv/",
    "dpdv_unificada/",
    "fato_pdv_mes/",
    "ft_promax_nota_fiscal/",
  ]
}

variable "curated_crawler_targets" {
  description = "Buckets target paths"
  type        = any
  default     = [
    "dimpdv/",
    "dpdv_unificada/",
    "fato_pdv_mes/",
    "ft_promax_nota_fiscal/",
  ]
}