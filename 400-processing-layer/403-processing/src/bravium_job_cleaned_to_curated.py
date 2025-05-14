# Pyspark imports
from pyspark.sql import SparkSession
from pyspark.context import SparkContext
from pyspark.sql.functions import col, date_format
from awsglue.dynamicframe import DynamicFrame
from typing import Tuple
from awsglue.utils import getResolvedOptions
from awsglue.context import GlueContext
from boto3.dynamodb.conditions import Key
import boto3
from datetime import datetime
import pandas as pd
import sys
import re

# Argumentos do job
args = getResolvedOptions(sys.argv, [
    'source_bucket_name',
    'destination_bucket_name',
    'region_name',
    'dynamo_table_name',
    'cleaned_database',
    'curated_database',
    'dynamodb_pk_value'
])

source_bucket_name = f"s3://{args['source_bucket_name']}"
destination_bucket_path = f"s3://{args['destination_bucket_name']}"
region = args['region_name']
dynamo_table_name = args['dynamo_table_name']
cleaned_database = args['cleaned_database']
curated_database = args['curated_database']
dynamo_pk_value = args['dynamodb_pk_value']

# Spark e Glue contexts
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

spark = SparkSession.builder \
    .config("spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog") \
    .config("spark.sql.catalog.glue_catalog.warehouse", destination_bucket_path) \
    .config("spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog") \
    .config("spark.sql.catalog.glue_catalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO") \
    .getOrCreate()

def read_dynamodb_data(dynamodb_table_name, dynamodb_pk_value):
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    tabela_dynamo = dynamodb.Table(dynamodb_table_name)

    response = tabela_dynamo.query(
        KeyConditionExpression=Key('pk').eq(dynamodb_pk_value) & Key('sk').begins_with('dbprw')
    )
    return response['Items']

def get_schema_for_iceberg(df):
    return ", ".join([f"{field.name} {field.dataType.simpleString().upper()}" for field in df.schema])

def column_evolution(spark, source_df, database, table):
    dest_df = spark.sql(f"SELECT * FROM glue_catalog.{database}.{table} limit 1")
    source_schema = get_schema_for_iceberg(source_df)
    dest_schema = get_schema_for_iceberg(dest_df)

    source = source_schema.split(", ")
    dest = dest_schema.split(", ")

    source_list = [item.split(" ")[0] for item in source]
    dest_list = [item.split(" ")[0] for item in dest]

    diff = list(set(source_list) - set(dest_list))
    print('Colunas novas: ', diff)

    if diff:
        new_columns = [item for item in source if item.split(" ")[0] in diff]
        columns_add = ", ".join(new_columns)
        query = f'ALTER TABLE glue_catalog.{database}.{table} ADD COLUMNS ({columns_add})'
        spark.sql(query)

def create_iceberg_table_if_not_exists(database, table, iceberg_schema, destination_bucket_path, partition_columns=None):
    print(f"Criando Tabela {table}")
    _partition_text = f"PARTITIONED BY ({', '.join(partition_columns)})" if partition_columns else ""
    spark.sql(f"""
        CREATE TABLE IF NOT EXISTS glue_catalog.{database}.{table} (
            {iceberg_schema}
        )
        USING iceberg
        {_partition_text}
        LOCATION '{destination_bucket_path}/{table}/'
    """)

def upsert_data(df, database, table, primary_keys):
    df.createOrReplaceTempView("s")
    join_conditions = ", ".join(primary_keys)

    spark.sql(f"""
        DELETE FROM glue_catalog.{database}.{table}
        WHERE ({join_conditions}) IN (
            SELECT {join_conditions} FROM s
        )
    """)
    
    spark.sql(f"""
        INSERT INTO glue_catalog.{database}.{table}
        SELECT * FROM s
    """)

def camel_to_snake(name):
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
    return s2.lower()

def process_table(spark, table_name_on_catalog, destination_bucket_path, curated_database_name, date_colum_reference, extraction_type, query, primary_keys):
    print('Table name:', table_name_on_catalog)
    print('Extraction type:', extraction_type)
    print('Date column reference:', date_colum_reference)

    df = spark.sql(query)
    spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")

    y_col, m_col, d_col = f"{date_colum_reference}_year", f"{date_colum_reference}_month", f"{date_colum_reference}_day"
    df = df.withColumn(y_col, date_format(col(date_colum_reference), "yyyy")) \
           .withColumn(m_col, date_format(col(date_colum_reference), "yyyyMM")) \
           .withColumn(d_col, date_format(col(date_colum_reference), "yyyyMMdd")) \
           .repartition(y_col, m_col, d_col)

    iceberg_schema = get_schema_for_iceberg(df)
    spark.sql(f"CREATE DATABASE IF NOT EXISTS glue_catalog.{curated_database_name}")

    create_iceberg_table_if_not_exists(curated_database_name, table_name_on_catalog, iceberg_schema, destination_bucket_path, partition_columns=[y_col, m_col, d_col])
    column_evolution(spark, df, curated_database_name, table_name_on_catalog)
    upsert_data(df, database=curated_database_name, table=table_name_on_catalog, primary_keys=primary_keys)

# Lê os itens da tabela Dynamo
itens_dynamo = read_dynamodb_data(dynamo_table_name, dynamo_pk_value)

# Processa cada item
for item in itens_dynamo:
    try:
        primary_keys = item.get("pk_datasource", [])
        print(f"Primary keys para a tabela {item.get('table_name')}: {primary_keys}")

        table = camel_to_snake(item['table_name'])
        extraction_type = item['extraction_type']
        dtini = item['date_start']
        dtfim = item['date_end']
        columns = item["column_updated"]
        column_insert = columns[0] if len(columns) > 0 else None
        column_update = columns[1] if len(columns) > 1 else None

        if column_update:
            query = f"""
                SELECT *
                FROM glue_catalog.{cleaned_database}.{table}
                WHERE (
                    {column_insert} > TIMESTAMP('{dtini}') AND {column_insert} <= TIMESTAMP('{dtfim}')
                ) OR (
                    {column_update} > TIMESTAMP('{dtini}') AND {column_update} <= TIMESTAMP('{dtfim}')
                )
            """
        else:
            query = f"""
                SELECT *
                FROM glue_catalog.{cleaned_database}.{table}
                WHERE {column_insert} > TIMESTAMP('{dtini}') AND {column_insert} <= TIMESTAMP('{dtfim}')
            """
        
        process_table(spark, table, destination_bucket_path, curated_database, column_insert, extraction_type, query, primary_keys=primary_keys)

    except Exception as e:
        print(f"Erro ao processar item {item.get('table_name')}: {e}")
