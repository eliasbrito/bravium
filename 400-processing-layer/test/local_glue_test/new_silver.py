# Python imports
import sys
import json
import os
from datetime import datetime
from datetime import timedelta
from dateutil.relativedelta import relativedelta

# Pyspark imports
from pyspark.context import SparkContext
from pyspark.sql import SparkSession
from pyspark.sql.window import Window
from pyspark.sql.functions import col, row_number

# Glue imports
from awsglue.context import GlueContext
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions

# AWS Common functions imports
from iceberg_functions import get_schema_for_iceberg
from iceberg_functions import column_evolution
from iceberg_functions import create_iceberg_table_if_not_exists


# Configurando SparkContext
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

# Recebendo dados enviados pelo stepfunctions
input_step_function = getResolvedOptions(sys.argv, ['input'])
input_data_dict = json.loads(input_step_function['input'])

try:
    ECS_ITEMS = input_data_dict[0]['ecs_items']
    LAMBDA_ITEMS = input_data_dict[0]['lambda_items']
    EXTRACT_DATE = input_data_dict[0]['extract_date']
    FULL_LOAD = input_data_dict[0]['full_load']
except:
    ECS_ITEMS = input_data_dict['ecs_items']
    LAMBDA_ITEMS = input_data_dict['lambda_items']
    EXTRACT_DATE = input_data_dict['extract_date']
    FULL_LOAD = input_data_dict['full_load']


# Recebendo dados enviados pelo terraform como variáveis de ambiente
args = getResolvedOptions(sys.argv, ['destination_bucket_name',
                                     'source_bucket_name',
                                     'source_name',
                                     'owner_name',
                                     'context_name',
                                     'silver_database_name'
                                     ])

SOURCE_BUCKET_PATH = f"s3://{args['source_bucket_name']}"
DESTINATION_BUCKET_PATH = f"s3://{args['destination_bucket_name']}"
SOURCE_NAME = args['source_name'].upper()
OWNER_NAME = args['owner_name'].upper()
CONTEXT_NAME = args['context_name'].upper()
SILVER_DATABASE_NAME = args['silver_database_name']

# Instânciado Spark com configuração do iceberg
spark = SparkSession.builder \
    .config(f"spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.warehouse", DESTINATION_BUCKET_PATH) \
    .config(f"spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO") \
.getOrCreate()

spark.conf.set("spark.sql.parquet.datetimeRebaseModeInRead", "CORRECTED")
spark.conf.set("spark.sql.parquet.datetimeRebaseModeInWrite", "CORRECTED")

def get_source_path(full_load, source_bucket_path, table_name, extract_datetime, owner_path, update_column_name=None):
    if full_load == True:
        if update_column_name:
            base_path = f"{source_bucket_path}/{owner_path}/{table_name}/{extract_datetime.year}/"
            paths = [f"{source_bucket_path}/{owner_path}/{table_name}/{extract_datetime.year}/*"]

            return base_path, paths
        else:
            source_path = f"{source_bucket_path}/{owner_path}/{table_name}"
    else:
        source_path = f"{source_bucket_path}/{owner_path}/{table_name}/{extract_datetime.year}/{extract_datetime.month}/{extract_datetime.day}"

    return source_path

def full_load_processing(table_name, update_column_name, source_bucket_path, extract_datetime, owner_path, full_load=True):

    today_year = datetime.now().year

    while extract_datetime.year <= today_year:

        base_path, paths = get_source_path(full_load, source_bucket_path, table_name, extract_datetime, owner_path, update_column_name)

        print(f"Source Path: {base_path} e {paths}")

        df=spark.read.option("basePath",base_path).parquet(*paths)

        df.show(2)

        extract_datetime = extract_datetime + relativedelta(years=1)

def full_load_without_incremental(table_name, source_bucket_path, extract_datetime, owner_path, full_load=True):

    source_path = get_source_path(full_load, source_bucket_path, table_name, extract_datetime, owner_path)

    print(f"Source Path: {source_path}")

    df = spark.read.parquet(source_path)

    df.show(2)

def table_processing(table_data):

    table_name = table_data.get('name')
    update_column_name = table_data.get('update_column_name')
    partition_column_name = table_data.get('partition_column_name')
    id_column_name = table_data.get('id_column_name')
    source_bucket_path = table_data.get('source_bucket_path')
    destination_bucket_path = table_data.get('destination_bucket_path')
    extract_datetime = table_data.get('extract_datetime')
    full_load = table_data.get('full_load')
    owner_path = table_data.get('owner_path')
    silver_database_name = table_data.get('silver_database_name')

    print(f"Table: {table_name}")

    if full_load and update_column_name:
        full_load_processing(table_name, update_column_name, source_bucket_path, extract_datetime, owner_path)
    elif full_load and not update_column_name:
        full_load_without_incremental(table_name, source_bucket_path, extract_datetime, owner_path)
        
        

def main_process(source_bucket_path, destination_bucket_path, tables_items, extract_date, full_load, owner_path, silver_database_name):
    """Processamento principal orquestrando o processo para cada tabela

    Args:
        source_bucket_path (string): Caminho do bucket de origem para leitura de dados
        destination_bucket_path (string): Caminho do bucket de destino para escrita de dados
        tables_items (dict): Dicionario com as informações das tabelas como nome e coluna de identificação principal
        extract_date (string): Data de processamento do dado que foi extraido na camada anterior
    """

    LAST_DAY = datetime.now() - timedelta(days=1)
    EXTRACT_DATETIME = datetime.strptime(extract_date, '%Y-%m-%d')

    tables_with_params = [
        {
            **table,
            "source_bucket_path": source_bucket_path,
            "destination_bucket_path": destination_bucket_path,
            "extract_datetime": EXTRACT_DATETIME,
            "full_load": full_load,
            "owner_path": owner_path,
            "silver_database_name": silver_database_name,
        }
        for table in tables_items
    ] 

    tables_rdd = spark.sparkContext.parallelize(tables_with_params)

    tables_rdd.foreach(table_processing)

TABLES_ITEMS = LAMBDA_ITEMS + ECS_ITEMS
OWNER_PATH = f"{SOURCE_NAME}/{OWNER_NAME}/{CONTEXT_NAME}"
main_process(SOURCE_BUCKET_PATH, DESTINATION_BUCKET_PATH, TABLES_ITEMS, EXTRACT_DATE, FULL_LOAD, OWNER_PATH, SILVER_DATABASE_NAME)
