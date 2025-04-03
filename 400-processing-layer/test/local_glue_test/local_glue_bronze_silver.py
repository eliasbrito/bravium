# Python imports
import sys
import json
import time
from datetime import datetime
from datetime import timedelta

# Pyspark imports
from pyspark.context import SparkContext
from pyspark.sql import SparkSession
from pyspark.sql.window import Window
from pyspark.sql.functions import split, col, row_number

# Glue imports
from awsglue.context import GlueContext
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions

inicio = time.time()

# Configurando SparkContext
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

input_step_function = getResolvedOptions(sys.argv, ['input'])
input_data_dict = json.loads(input_step_function['input'])

lambda_items = input_data_dict['lambda_items']
extract_date = input_data_dict['extract_date']

# print(f"Lambda items: {lambda_items}")
# print(f"Extract date: {extract_date}")

args = getResolvedOptions(sys.argv, ['destination_bucket_name',
                                     'source_bucket_name',
                                     'source_name',
                                     'owner_name',
                                     'context_name',
                                     'silver_database_name'
                                     ])

source_bucket_path = f"s3://{args['source_bucket_name']}"
destination_bucket_path = f"s3://{args['destination_bucket_name']}"
source_name  = args['source_name'].upper()
owner_name   = args['owner_name'].upper()
context_name = args['context_name'].upper()
silver_database_name = args['silver_database_name']

spark = SparkSession.builder \
    .config(f"spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.warehouse", destination_bucket_path) \
    .config(f"spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO") \
    .getOrCreate()


def get_source_path_with_date(source_bucket_path, table_name, extract_date):
    """Função para formatar a data de entrada e criar o path de
    origem para leitura dos dados a serem processados da camada anterior.

    Caso extract_date esteja vazio, ele pega a data atual, caso contrário
    formata a data com D-1.

    Args:
        source_bucket_path (string): Caminho do bucket de origem
        table_name (string): Nome da tabela que está sendo tratada
        extract_date (string): Data a ser extraida

    Returns:
        _type_: _description_
    """
    if extract_date:
        last_day = datetime.strptime(extract_date, "%Y-%m-%d")
    else:
        date = datetime.now()
        last_day = date - timedelta(days=1)

    source_path = f"{source_bucket_path}/{source_name}/{owner_name}/{context_name}/{table_name}/{last_day.year}/{last_day.month}/{last_day.day}"

    return source_path


def get_schema_for_iceberg(df):
    """Função dedicada a criar o esquema para tabela iceberg a partir do esquema do dataframe spark

    Args:
        df (pyspark.sql.dataframe.DataFrame): Dataframe do qual deve ser extraído o esquema

    Returns:
        string: string com o esquema do dataframe no formato necessário para tabela iceberg
    """
    iceberg_schema = ", ".join([f"{field.name} {field.dataType.simpleString().upper()}" for field in df.schema])

    return iceberg_schema


def dedup_df_by_id_and_date(df, id_column):
    """Função responsável por realizar a deduplicação dos dados de acordo com o id principal e data

    Args:
        df (pyspark.sql.dataframe.DataFrame): Dataframe do qual deve ser deduplicado
        id_column (string): Nome da coluna de identificação principal

    Returns:
        pyspark.sql.dataframe.DataFrame: Dataframe deduplicado
    """

    window_spec = Window.partitionBy('id').orderBy(col("updated_at").desc())

    df_with_row_num = df.withColumn("row_number", row_number().over(window_spec))

    deduplicated_df = df_with_row_num.filter(col("row_number") == 1).drop("row_number")

    return deduplicated_df


def create_iceberg_table_if_not_exists(table, iceber_schema, destination_bucket_path, partition_column_name):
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
            CREATE TABLE IF NOT EXISTS glue_catalog.{silver_database_name}.{table} (
            {iceber_schema}
            ) USING iceberg
            {_partition_text}
            LOCATION '{destination_bucket_path}/{source_name}/{owner_name}/{context_name}/{table}/'
        """)
    

def upsert_iceberg_table(df, table, partition_column_name):
    """Função para inserir novos dados na tabela do iceberg

    Args:
        df (pyspark.sql.dataframe.DataFrame): Dataframe que está chegando da origem
        table (string): Tabela que está sendo tratada
    """
    print(f"Adicionando dados Tabela {table}")

    if partition_column_name:
        df = df.repartition(partition_column_name)
    df.createOrReplaceTempView("s")
    # spark.sql(f"""
    #     MERGE INTO glue_catalog.{silver_database_name}.{table} t
    #     USING s
    #     ON t.id = s.id
    #     WHEN MATCHED THEN UPDATE SET *
    #     WHEN NOT MATCHED THEN INSERT *
    # """)

    # spark.sql(f"""
    #     INSERT INTO glue_catalog.{silver_database_name}.{table}
    #     SELECT s.*
    #     FROM s
    #     LEFT JOIN glue_catalog.{silver_database_name}.{table} t
    #     ON s.id = t.id
    #     WHERE t.id IS NULL
    # """)

    spark.sql(f"""
        DELETE FROM glue_catalog.{silver_database_name}.{table}
        WHERE id IN (SELECT id FROM s)
    """)

    # Inserir novos registros
    spark.sql(f"""
        INSERT INTO glue_catalog.{silver_database_name}.{table}
        SELECT *
        FROM s
    """)


def table_processing(df, table_name, id_column_name, destination_bucket_path, partition_column_name):
    """Processo principal da camada de processamento para cada tabela

    Deduplicação do dataframe, criação da tabela iceberg e inserção dos dados

    Args:
        df (pyspark.sql.dataframe.DataFrame): Dataframe processado
        table_name (string): Nome da tabela que esta sendo processada
        id_column_name (string): Nome da coluna de identificação principal
        partition_column_name (string): Nome da coluna de particionamento
    """

    df = dedup_df_by_id_and_date(df, id_column_name)

    if(table_name == "vehicle_brands"):
        df = df.withColumn("name", split(col("name"), "/").getItem(0))

    schema = get_schema_for_iceberg(df)

    create_iceberg_table_if_not_exists(table_name, schema, destination_bucket_path, partition_column_name)

    upsert_iceberg_table(df, table_name, partition_column_name)


def main_process(source_bucket_path, destination_bucket_path, lambda_items, extract_date):
    """Processamento principal orquestrando o processo para cada tabela

    Args:
        source_bucket_path (string): Caminho do bucket de origem para leitura de dados
        destination_bucket_path (string): Caminho do bucket de destino para escrita de dados
        lambda_items (dict): Dicionario com as informações das tabelas como nome e coluna de identificação principal
        extract_date (string): Data de processamento do dado que foi extraido na camada anterior
    """
    for item_dic in lambda_items:

        table_name = item_dic['name']
        id_column_name = item_dic['id_column_name']
        partition_column_name = item_dic.get('partition_column_name')

        source_path = get_source_path_with_date(source_bucket_path, table_name, extract_date)

        df = spark.read.parquet(source_path)

        table_processing(df, table_name, id_column_name, destination_bucket_path, partition_column_name)



main_process(source_bucket_path, destination_bucket_path, lambda_items, extract_date)

fim = time.time()
print(fim - inicio)