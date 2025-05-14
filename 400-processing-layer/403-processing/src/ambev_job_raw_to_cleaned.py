# Python imports
import re
import sys
from boto3.dynamodb.conditions import Key
import boto3

# Pyspark imports
from pyspark.sql import SparkSession
from pyspark.context import SparkContext
from pyspark.sql.functions import col, date_format

# Glue imports
from awsglue.context import GlueContext
from awsglue.utils import getResolvedOptions

# Get parameters from Terraform environment variables
args = getResolvedOptions(sys.argv, ['source_bucket_name',
                                     'destination_bucket_name',
                                     'ambev_cleaned_database_name',
                                     'dynamodb_table_name',
                                     'dynamodb_pk_value'
                                     ])

source_bucket_path = f"s3://{args['source_bucket_name']}"
destination_bucket_path = f"s3://{args['destination_bucket_name']}"
cleaned_database_name = args['ambev_cleaned_database_name']
dynamodb_table_name = args['dynamodb_table_name']
dynamodb_pk_value = args['dynamodb_pk_value']


def camel_to_snake(name):
    # Adiciona underscore antes de letras maiúsculas -> exceto no começo
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    # Lida com casos como "PDVMes" -> "PDV_Mes"
    s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
    return s2.lower()

def read_dynamodb_data(cleaned_database_name, dynamodb_table_name, dynamodb_pk_value):
    database = cleaned_database_name.split("_")[0]
    
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    tabela_dynamo = dynamodb.Table(dynamodb_table_name)

    response = tabela_dynamo.query(
        KeyConditionExpression=Key('pk').eq(dynamodb_pk_value) & Key('sk').begins_with(database)
    )
    dados = response['Items']

    # Handle pagination if there are more results
    while 'LastEvaluatedKey' in response:
        response = tabela_dynamo.query(
            KeyConditionExpression=Key('pk').eq(dynamodb_pk_value) & Key('sk').begins_with(database),
            ExclusiveStartKey=response['LastEvaluatedKey']
        )
        dados.extend(response['Items'])

    return dados

def process_table(spark, table_name_on_catalog, source_file_path, destination_bucket_path, cleaned_database_name, date_colum_reference, extraction_type):
    # Set overwrite mode based on extraction type

    print('Table name:', table_name_on_catalog)
    print('Extraction type:', extraction_type)
    print('Date column reference:', date_colum_reference)

    df = spark.read.parquet(source_file_path)

    if extraction_type == "incremental":
        spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")
        
        new_colun_year = f"{date_colum_reference}_year"
        new_colun_month = f"{date_colum_reference}_month"
        new_colun_day = f"{date_colum_reference}_day"

        df = df.withColumn(new_colun_year, date_format(col(date_colum_reference), "yyyy"))
        df = df.withColumn(new_colun_month, date_format(col(date_colum_reference), "yyyyMM"))
        df = df.withColumn(new_colun_day, date_format(col(date_colum_reference), "yyyyMMdd"))

        df = df.repartition(new_colun_year, new_colun_month, new_colun_day)

        df.write.parquet(f"{destination_bucket_path}/{cleaned_database_name}/{table_name_on_catalog}/", 
            mode="overwrite", 
            partitionBy=[new_colun_year, new_colun_month, new_colun_day],
            compression="snappy"
        )

    else:
        spark.conf.set("spark.sql.sources.partitionOverwriteMode", "static")
        spark.conf.set("spark.sql.files.maxPartitionBytes", "134217728")  # 128 MB in bytes

        df.write.parquet(f"{destination_bucket_path}/{cleaned_database_name}/{table_name_on_catalog}/", 
            mode="overwrite", 
            compression="snappy"
        )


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

itens_dynamo = read_dynamodb_data(cleaned_database_name, dynamodb_table_name, dynamodb_pk_value)

for tables_data in itens_dynamo:

    table_name = tables_data.get("table_name")
    source_file_path = tables_data.get("file_path")
    extraction_type = tables_data.get("extraction_type")
    date_colum_reference = tables_data.get("column_updated")
    if date_colum_reference:
        date_colum_reference = date_colum_reference[0]
    else:
        date_colum_reference = None
        
    # Convert table name from camelCase to snake_case
    table_name_on_catalog = camel_to_snake(table_name)

    # Process the table
    process_table(spark, table_name_on_catalog, source_file_path, destination_bucket_path, cleaned_database_name, date_colum_reference, extraction_type)



