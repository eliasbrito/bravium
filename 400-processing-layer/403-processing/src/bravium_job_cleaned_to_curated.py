from pyspark.context import SparkContext
from pyspark.sql import SparkSession
#
# Pyspark imports
from pyspark.sql import SparkSession
from pyspark.context import SparkContext
from pyspark.sql.functions import col, date_format
#from iceberg_functions import get_schema_for_iceberg
from awsglue.dynamicframe import DynamicFrame
from typing import Tuple
#
from awsglue.utils import getResolvedOptions
from awsglue.context import GlueContext
import boto3
from datetime import datetime
import pandas as pd
import sys
import re
import json


args = getResolvedOptions(sys.argv, ['source_bucket_name',
                                     'destination_bucket_name',
                                     'region_name',
                                     'dynamo_table_name',
                                     'cleaned_database',
                                     'curated_database'
                                     ])

source_bucket_name = f"s3://{args['source_bucket_name']}"
destination_bucket_path = f"s3://{args['destination_bucket_name']}"
region = args['region_name']
dynamo_table_name = args['dynamo_table_name']
cleaned_database = args['cleaned_database']
curated_database = args['curated_database']

sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

spark = SparkSession.builder \
    .config(f"spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.warehouse", destination_bucket_path) \
    .config(f"spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO") \
    .getOrCreate()
    
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
tabela_dynamo = dynamodb.Table('bravium-dl-config-ingestion-tables-dev')

# Função para varrer todos os itens da tabela (paginando se necessário)
def ler_todos_os_itens(tabela_dynamo):
    response = tabela_dynamo.scan()
    dados = response['Items']

    while 'LastEvaluatedKey' in response:
        response = tabela_dynamo.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        dados.extend(response['Items'])

    return dados

def get_schema_for_iceberg(df):
    """Função dedicada a criar o esquema para tabela iceberg a partir do esquema do dataframe spark

    Args:
        df (pyspark.sql.dataframe.DataFrame): Dataframe do qual deve ser extraído o esquema

    Returns:
        string: string com o esquema do dataframe no formato necessário para tabela iceberg
    """
    iceberg_schema = ", ".join([f"{field.name} {field.dataType.simpleString().upper()}" for field in df.schema])

    return iceberg_schema

def column_evolution(spark, source_df, database, table):
    """Função para verificar se existem novas colunas na tabela e adicionam à tabela do iceberg

    Args:
        source_df (pyspark.sql.dataframe.DataFrame): Dataframe que está chegando da origem
        table (string): tabela que está sendo tratada
    """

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
        new_columns = []

        for column in diff:
            for item in source:
                if column == item.split(" ")[0]:
                    new_columns.append(f"{column} {item.split(' ')[1]}")


        columns_add = ", ".join(new_columns)

        query = f'ALTER TABLE glue_catalog.{database}.{table} ADD COLUMNS ({columns_add})'

        spark.sql(query)

def create_iceberg_table_if_not_exists(database, table, iceberg_schema, destination_bucket_path, partition_columns=None):
    """
    Função para criar tabela Iceberg particionada por múltiplas colunas no Glue Data Catalog.

    Args:
        database (str): Nome do banco de dados no Glue.
        table (str): Nome da tabela.
        iceberg_schema (str): String com o esquema da tabela no formato exigido pelo Iceberg.
        destination_bucket_path (str): Caminho de destino no bucket.
        partition_columns (list[str], opcional): Lista com nomes das colunas para particionamento.
    """
    print(f"Criando Tabela {table}")

    _partition_text = ""
    if partition_columns:
        partition_columns_str = ", ".join(partition_columns)
        _partition_text = f"PARTITIONED BY ({partition_columns_str})"
    print(f"partition_text {_partition_text}")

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
    
    join_conditions = ", ".join([f"{key}" for key in primary_keys])

    spark.sql(f"""
        DELETE FROM glue_catalog.{database}.{table}
        WHERE ({join_conditions}) IN (
            SELECT {join_conditions} FROM s
            )
    """)
    
    spark.sql(f"""
        INSERT INTO glue_catalog.{database}.{table}
        SELECT *
        FROM s
    """)


def camel_to_snake(name):
    # Adiciona underscore antes de letras maiúsculas -> exceto no começo
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    # Lida com casos como "PDVMes" -> "PDV_Mes"
    s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
    return s2.lower()

def process_table(spark, table_name_on_catalog, destination_bucket_path, curated_database_name, date_colum_reference, extraction_type, query, primary_keys):
    # Set overwrite mode based on extraction type

    print('Table name:', table_name_on_catalog)
    print('Extraction type:', extraction_type)
    print('Date column reference:', date_colum_reference)

    df = spark.sql(query)


    spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")
        
    new_colun_year = f"{date_colum_reference}_year"
    new_colun_month = f"{date_colum_reference}_month"
    new_colun_day = f"{date_colum_reference}_day"
    partition_columns = [new_colun_year, new_colun_month, new_colun_day]

    df = df.withColumn(new_colun_year, date_format(col(date_colum_reference), "yyyy"))
    df = df.withColumn(new_colun_month, date_format(col(date_colum_reference), "yyyyMM"))
    df = df.withColumn(new_colun_day, date_format(col(date_colum_reference), "yyyyMMdd"))

    df = df.repartition(new_colun_year, new_colun_month, new_colun_day)
        
    iceberg_schema = get_schema_for_iceberg(df)
    spark.sql(f"CREATE DATABASE IF NOT EXISTS glue_catalog.{curated_database_name}")
       
    create_iceberg_table_if_not_exists(curated_database_name, table_name_on_catalog, iceberg_schema, destination_bucket_path,partition_columns=partition_columns)
    column_evolution(spark, df, curated_database_name, table_name_on_catalog)
    upsert_data(df, database=curated_database_name, table=table_name_on_catalog, primary_keys=primary_keys)

# Lê os itens da tabela Dynamo
itens_dynamo = ler_todos_os_itens(tabela_dynamo)

# Glue client
glue_client = boto3.client("glue", region_name='us-east-1')

# Processa cada item
for item in itens_dynamo:
 
    primary_keys = item.get("pk", [])

    print(f"Primary keys para a tabela {item.get('table_name')}: {primary_keys}")

    database_check = item['database'].upper()
    table = camel_to_snake(item['table_name'])
    extraction_type = item['extraction_type']
    dtini = item['date_start']
    dtfim = item['date_end']
    last_date_time = item['last_extraction_date']
    extraction_type = item['extraction_type']
    columns = item["column_updated"]
    column_insert = None
    column_update = None
    if len(columns) > 0:
        column_insert = columns[0]
    if len(columns) > 1:
        column_update = columns[1]
    dtini = item["date_start"]
    dtfim = item["date_end"]
    
    try:
        if database_check != "AMBEV":
            #dataini, datafim = calculate_load_period(dtini, dtfim, last_date_time, database_check)

            if column_update:  # Se column_update tem valor, então pode ser usada na WHERE e ORDER BY
                query = f"""
                    SELECT *
                    FROM glue_catalog.{cleaned_database}.{table}
                    WHERE 
                        (
                            {column_insert} > TIMESTAMP('{dtini}')
                            AND {column_insert} <= TIMESTAMP('{dtfim}')
                        )
                        OR 
                        (
                            {column_update} > TIMESTAMP('{dtini}')
                            AND {column_update} <= TIMESTAMP('{dtfim}')
                        )
                   

                """
            else:
                # Montando a query apenas com a coluna de inserção, caso column_update seja vazio ou None
                query = f"""
                    SELECT *
                    FROM glue_catalog.{cleaned_database}.{table}
                    WHERE 
                        {column_insert} > TIMESTAMP('{dtini}')
                            AND {column_insert} <= TIMESTAMP('{dtfim}')
                    
                """
            process_table(spark, table, destination_bucket_path, curated_database, column_insert, extraction_type, query, primary_keys=primary_keys)

 
            
            
    except Exception as e:
        print(f"Erro : {e}")