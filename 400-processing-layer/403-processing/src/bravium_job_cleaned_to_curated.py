from pyspark.context import SparkContext
from pyspark.sql import SparkSession
#
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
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

def camel_to_snake(name):
    # Adiciona underscore antes de letras maiúsculas -> exceto no começo
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    # Lida com casos como "PDVMes" -> "PDV_Mes"
    s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
    return s2.lower()

####################### funcoes redshift #####################################
def get_redshift_create_table_statement(
    glue_client: boto3.client,
    database_name: str,
    table_name: str,
    schema_redshift: str,
    unique_key: list,
    sort_key: str,
) -> str:
    """
    Generates a Redshift CREATE TABLE SQL statement based on the Glue Catalog table schema.

    Args:
        glue_client (boto3): The Boto3 Glue client used to retrieve the Glue Catalog table schema.
        database_name (str): The name of the Glue database containing the table.
        table_name (str): The name of the table in the Glue database.
        schema_redshift (str): The Redshift schema where the table will be created.
        unique_key (list): A list of column names to be used as the primary key (optional).
        sort_key (str): The column to be used as the sort key in Redshift.

    Returns:
        str: The generated Redshift CREATE TABLE SQL statement.
    """
    print("entrou na funcao get_redshift_create_table_statement")
    if glue_client:
        print("tem glue client")
    else:
        print("NAO tem glue client")
    response = glue_client.get_table(DatabaseName=database_name, Name=table_name)
    columns = response["Table"]["StorageDescriptor"]["Columns"]
    type_mapping = {
        "boolean": "BOOLEAN",
        "tinyint": "SMALLINT",
        "smallint": "SMALLINT",
        "int": "INTEGER",
        "bigint": "BIGINT",
        "float": "REAL",
        "double": "DOUBLE PRECISION",
        "decimal": "DECIMAL",
        "string": "VARCHAR(65535)",
        "char": "CHAR",
        "varchar": "VARCHAR(65535)",
        "binary": "VARBYTE",
        "date": "DATE",
        "timestamp": "TIMESTAMP",
        "array": "SUPER",
        "map": "SUPER",
        "struct": "SUPER",
    }
    column_definitions = []
    for column in columns:
        col_name = column["Name"]
        col_type = column["Type"].lower()
        redshift_type = type_mapping.get(col_type, "VARCHAR(65535)")
        column_definitions.append(f"{col_name} {redshift_type}")
    primary_key_clause = ""
    if unique_key:
        primary_key_columns = ", ".join([f"{col}" for col in unique_key])
        primary_key_clause = f",  PRIMARY KEY ({primary_key_columns})"
    column_definitions_sql = ",  ".join(column_definitions) + primary_key_clause
    create_table_sql = f"""
    CREATE TABLE IF NOT EXISTS {schema_redshift}.{table_name} ({column_definitions_sql}, redshift_timestamp TIMESTAMP) DISTSTYLE AUTO SORTKEY ({sort_key})
    """
    print("============================COMANDO DE CREATE TABLE==============================")
    print(create_table_sql.strip())
    return create_table_sql.strip()


def connection_options_redshift(
    df: DataFrame,
    glue_context: GlueContext,
    process: str,
    schema_redshift: str,
    table: str,
    unique_key: list[str],
    s3_path_support: str,
    redshift_connection_name: str,
    create_table: str,
) -> Tuple[DynamicFrame, dict]:
    """
    Configures connection options and prepares a dynamic frame for data loading into Redshift.
    This function generates the necessary connection options and a dynamic frame based on the provided DataFrame.
    The connection options are tailored for different types of operations (e.g., incremental, full load, etc.)

    Args:
        df (DataFrame): The Spark DataFrame containing the data to be written to Redshift.
        glue_context (GlueContext): The GlueContext instance used to create the dynamic frame.
        process (str): The type of data processing (e.g., "incremental", "full", "full_load").
        schema_redshift (str): The schema in Redshift where the table is located.
        table (str): The name of the Redshift table where the data will be loaded.
        unique_key (list[str]): A list of column names that represent the unique key for the table.
        s3_path_support (str): The S3 path for temporary storage used by Redshift.
        redshift_connection_name (str): The name of the Redshift connection in the Glue Data Catalog.
        create_table (str): The SQL string to create the table in Redshift if it does not already exist.
    """
    df = df.withColumn("redshift_timestamp", F.current_timestamp())
    dynamic_frame = DynamicFrame.fromDF(df, glue_context, "dynamic_frame")
    if process == "incremental" or process == "full_load" or process == "full_period":
        columns = dynamic_frame.schema().fields 
        column_names = [col.name for col in columns]
        update_set = ", ".join([f"{col} = {table}_temp.{col}" for col in column_names])
        insert_values = ", ".join([f"{table}_temp.{col}" for col in column_names])
        insert = ", ".join([f"{col}" for col in column_names])
        on_condition = " AND ".join(
            [
                f"{schema_redshift}.{table}.{key} = {schema_redshift}.{table}_temp.{key}"
                for key in unique_key
            ]
        )
        connection_options = {
            "postactions": f"""
                BEGIN;
                MERGE INTO {schema_redshift}.{table} 
                USING {schema_redshift}.{table}_temp 
                ON {on_condition}
                WHEN MATCHED THEN UPDATE SET {update_set} 
                WHEN NOT MATCHED THEN INSERT ({insert}) VALUES ({insert_values});
                DROP TABLE {schema_redshift}.{table}_temp;
                END;
            """,
            "redshiftTmpDir": f"{s3_path_support}/redshift_temp/",
            "useConnectionProperties": "true",
            "dbtable": f"{schema_redshift}.{table}_temp",
            "connectionName": redshift_connection_name,
            "preactions": f"""
                {create_table};
                DROP TABLE IF EXISTS {schema_redshift}.{table}_temp;
                CREATE TABLE {schema_redshift}.{table}_temp AS SELECT * FROM {schema_redshift}.{table} WHERE 1=2;
            """,
        }
    if process == "full":
        connection_options = {
            "postactions": f"""
                TRUNCATE TABLE {schema_redshift}.{table};
                INSERT INTO {schema_redshift}.{table} SELECT * FROM {schema_redshift}.{table}_temp;
                DROP TABLE {schema_redshift}.{table}_temp;
            """,
            "redshiftTmpDir": f"{s3_path_support}/redshift_temp/",
            "useConnectionProperties": "true",
            "dbtable": f"{schema_redshift}.{table}_temp",
            "connectionName": redshift_connection_name,
            "preactions": f"""
                {create_table};
                DROP TABLE IF EXISTS {schema_redshift}.{table}_temp;
                CREATE TABLE {schema_redshift}.{table}_temp AS SELECT * FROM {schema_redshift}.{table} WHERE 1=2;
            """,
        }
    return dynamic_frame, connection_options

def perform_redshift_operation(
    glue_context: GlueContext,
    df: DataFrame,
    schema_redshift: str,
    table: str,
    unique_key: list,
    s3_path_support: str,
    redshift_connection_name: str,
    create_table: str,
    process: str,
):
    """
    Executes operations to load data into a Redshift table using AWS Glue.

    Args:
        glue_context (GlueContext): The AWS GlueContext instance used for the operation.
        df (DataFrame): The Spark DataFrame containing the data to be loaded into Redshift.
        schema_redshift (str): The schema name in Redshift.
        table (str): The name of the Redshift table where the data will be written.
        unique_key (list): A list of column names representing the unique key for the table.
        s3_path_support (str): The S3 path for intermediate storage of data before loading into Redshift.
        redshift_connection_name (str): The name of the connection to Redshift in the AWS Glue Data Catalog.
        create_table (str): SQL string to create the table in Redshift if it does not already exist.
        process (str): process type.
    """
    dynamic_frame, connection_options = connection_options_redshift(
        df,
        glue_context,
        process,
        schema_redshift,
        table,
        unique_key,
        s3_path_support,
        redshift_connection_name,
        create_table,
    )

    try:
        # Redshift operation
        glue_context.write_dynamic_frame.from_options(
            frame=dynamic_frame,
            connection_type="redshift",
            connection_options=connection_options,
            transformation_ctx=f"AmazonRedshift_{table}",
        )
    except Exception as e:
        print(f"Erro AQUI: {e}")

##############################################################################

# Lê os itens da tabela Dynamo
itens_dynamo = ler_todos_os_itens(tabela_dynamo)

#
# Glue client
glue_client = boto3.client("glue", region_name='us-east-1')
print(glue_client)
REDSHIFT_SCHEMA_NAME = 'bravium-dl-schema'
S3_PATH_SUPPORT = 's3://bravium-dl-support-us-east-1-532931296774-dev'
REDSHIFT_CONNECTION_NAME = 'bravium-dl-redshift-cluster-connection-dev'
#unique_key = source["unique_key"]
#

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
            df = spark.sql(query)
            df.show(5)  
            iceberg_schema = get_schema_for_iceberg(df)
            spark.sql(f"CREATE DATABASE IF NOT EXISTS glue_catalog.{curated_database}")
            create_iceberg_table_if_not_exists(curated_database, table, iceberg_schema, destination_bucket_path)
            upsert_data(df, database=curated_database, table=table, primary_keys=primary_keys)
            
            

            create_table = get_redshift_create_table_statement(
                    glue_client,
                    curated_database,
                    table,
                    'public',
                    primary_keys,
                    column_insert,
                 )
            perform_redshift_operation(
                glueContext,
                df,
                'public', #REDSHIFT_SCHEMA_NAME,
                table,
                primary_keys,
                S3_PATH_SUPPORT,
                REDSHIFT_CONNECTION_NAME,
                create_table,
                "incremental",
            )
    except Exception as e:
        print(f"Erro : {e}")