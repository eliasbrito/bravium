# Python imports
import re
import sys
import json

# Pyspark imports
from pyspark.sql import SparkSession
from pyspark.context import SparkContext
from pyspark.sql.functions import col, date_format

# Glue imports
from awsglue.context import GlueContext
from awsglue.utils import getResolvedOptions

def camel_to_snake(name):
    # Adiciona underscore antes de letras maiúsculas -> exceto no começo
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    # Lida com casos como "PDVMes" -> "PDV_Mes"
    s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
    return s2.lower()

# Get parameters from Terraform environment variables
args = getResolvedOptions(sys.argv, ['source_bucket_name',
                                     'destination_bucket_name',
                                     'cleaned_database_name'
                                     ])

source_bucket_path = f"s3://{args['source_bucket_name']}"
destination_bucket_path = f"s3://{args['destination_bucket_name']}"
cleaned_database_name = args['cleaned_database_name']

input_step_function = getResolvedOptions(sys.argv, ['input'])
input_data_dict = json.loads(input_step_function['input'])[0]

# Get parameters from stepfunctions
database = input_data_dict.get("database")
table_name = input_data_dict.get("table_name")
source_file_path = input_data_dict.get("file_path")
extraction_type = input_data_dict.get("extraction_type")
pk = input_data_dict.get("pk")[0].get("S")
date_colum_reference = input_data_dict.get("column_updated")[0].get("S")

# Convert table name from camelCase to snake_case
table_name_on_catalog = camel_to_snake(table_name)

# Set up Glue context and Spark session
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

spark = SparkSession.builder \
    .config(f"spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.warehouse", destination_bucket_path) \
    .config(f"spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO") \
    .getOrCreate()

# Set overwrite mode based on extraction type
if extraction_type == "incremental":
    spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")
else:
    spark.conf.set("spark.sql.sources.partitionOverwriteMode", "static")

df = spark.read.parquet(source_file_path)

new_colun_year = f"{date_colum_reference}_year"
new_colun_month = f"{date_colum_reference}_month"
new_colun_day = f"{date_colum_reference}_day"

df = df.withColumn(new_colun_year, date_format(col(date_colum_reference), "yyyy"))
df = df.withColumn(new_colun_month, date_format(col(date_colum_reference), "MM"))
df = df.withColumn(new_colun_day, date_format(col(date_colum_reference), "dd"))

df = df.repartition(new_colun_year, new_colun_month, new_colun_day)

df.write.parquet(f"{destination_bucket_path}/{database}/{table_name_on_catalog}/", 
    mode="overwrite", 
    partitionBy=[new_colun_year, new_colun_month, new_colun_day],
    compression="snappy"
)
