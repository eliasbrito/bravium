from pyspark.context import SparkContext
from pyspark.sql import SparkSession
from awsglue.context import GlueContext
from iceberg_functions import get_schema_for_iceberg
import boto3
from datetime import datetime
import pandas as pd
import pytz

sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

destination_bucket_path = "s3://bravium-dl-curated-us-east-1-532931296774-dev"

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

def create_iceberg_table_if_not_exists(database, table, iceberg_schema, destination_bucket_path, partition_column_name=None):
    """Função para criar tabela iceberg caso não exista no glue data catalog

    Args:
        table (string): Nome da tabela
        iceber_schema (string): String com o esquema da tabela no formato exigido pelo iceberg
        destination_bucket_path (string): Caminho de destino para o bucket correto
        partition_column_name (string): Nome da coluna de particionamento
    """
    print(f"Criando Tabela {table}")

    _partition_text = ""
    if partition_column_name:
        _partition_text = f"""PARTITIONED BY ({partition_column_name})"""
    spark.sql(f"""
            CREATE TABLE IF NOT EXISTS glue_catalog.{database}.{table} (
            {iceberg_schema}
            ) USING iceberg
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
# Lê os itens da tabela Dynamo
itens_dynamo = ler_todos_os_itens(tabela_dynamo)
import json

# Processa cada item
for item in itens_dynamo:
    # Aqui assumimos que o caminho completo já está disponível no item em uma chave chamada "s3_path"
    #caminho_s3 = item['file_path']  # exemplo: s3a://bravium-dl-raw-us-east-1-532931296774-dev/DBPRW/dbo.tbOrder/2025/04/04/1900
    #caminho_s3 = caminho_s3.replace('s3:', 's3a:')
    primary_keys = item.get("pk", [])

    print(f"Primary keys para a tabela {item.get('table_name')}: {primary_keys}")

    database = item['database']+"_gold_test"
    database_silver = item['database']+"_silver_test"
    database_check = item['database'].upper()
    table = item['table_name'].lower()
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
                    FROM glue_catalog.{database_silver}.{table}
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
                    FROM glue_catalog.{database_silver}.{table}
                    WHERE 
                        {column_insert} > TIMESTAMP('{dtini}')
                            AND {column_insert} <= TIMESTAMP('{dtfim}')
                    
                """
            df = spark.sql(query)
            df.show(5)  # ou faz o que quiser com o dataframe aqui
            iceberg_schema = get_schema_for_iceberg(df)
            spark.sql(f"CREATE DATABASE IF NOT EXISTS glue_catalog.{database}")
            create_iceberg_table_if_not_exists(database, table, iceberg_schema, destination_bucket_path)
            upsert_data(df, database=database, table=table, primary_keys=primary_keys)
    except Exception as e:
        print(f"Erro : {e}")