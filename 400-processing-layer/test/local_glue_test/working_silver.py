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
print(f"Parametros step: {input_data_dict}")

try:
    ecs_items    = input_data_dict[0]['ecs_items']
    lambda_items = input_data_dict[0]['lambda_items']
    extract_date = input_data_dict[0]['extract_date']
    full_load = input_data_dict[0]['full_load']
except:
    ecs_items    = input_data_dict['ecs_items']
    lambda_items = input_data_dict['lambda_items']
    extract_date = input_data_dict['extract_date']
    full_load = input_data_dict['full_load']


print(f"ecs items date: {ecs_items}")
print(f"Lambda items date: {lambda_items}")
print(f"Extract date: {extract_date}")

# Recebendo dados enviados pelo terraform
args = getResolvedOptions(sys.argv, ['destination_bucket_name',
                                     'source_bucket_name',
                                     'source_name',
                                     'owner_name',
                                     'context_name',
                                     'silver_database_name'
                                     ])
print(f"Dados terraform: {args} ------------------")
source_bucket_path = f"s3://{args['source_bucket_name']}"
destination_bucket_path = f"s3://{args['destination_bucket_name']}"
source_name  = args['source_name'].upper()
owner_name   = args['owner_name'].upper()
context_name = args['context_name'].upper()
silver_database_name = args['silver_database_name']

# Instânciado Spark com configuração do iceberg
spark = SparkSession.builder \
    .config(f"spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.warehouse", destination_bucket_path) \
    .config(f"spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog") \
    .config(f"spark.sql.catalog.glue_catalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO") \
.getOrCreate()

spark.conf.set("spark.sql.parquet.datetimeRebaseModeInRead", "CORRECTED")
spark.conf.set("spark.sql.parquet.datetimeRebaseModeInWrite", "CORRECTED")

def get_source_path(source_bucket_path, table_name, day_to_extract, id_column_name, full_load):
    if full_load == True:
        if id_column_name:
            print("**update_column_name = true")
            source_path = f"{source_bucket_path}/{source_name}/{owner_name}/{context_name}/{table_name}/{day_to_extract.year}/{day_to_extract.month}/"
        else:
            source_path = f"{source_bucket_path}/{source_name}/{owner_name}/{context_name}/{table_name}"
    else:
        source_path = f"{source_bucket_path}/{source_name}/{owner_name}/{context_name}/{table_name}/{day_to_extract.year}/{day_to_extract.month}/{day_to_extract.day}"

    return source_path

def dedup_df_by_id_and_date(df, id_column):
    """Função responsável por realizar a deduplicação dos dados de acordo com o id principal e data

    Args:
        df (pyspark.sql.dataframe.DataFrame): Dataframe do qual deve ser deduplicado
        id_column (string): Nome da coluna de identificação principal

    Returns:
        pyspark.sql.dataframe.DataFrame: Dataframe deduplicado
    """

    window_spec = Window.partitionBy('id').orderBy(col(id_column).desc())

    df_with_row_num = df.withColumn("row_number", row_number().over(window_spec))

    deduplicated_df = df_with_row_num.filter(col("row_number") == 1).drop("row_number")

    return deduplicated_df

def upsert_iceberg_table(df, table):
    """Função para inserir novos dados na tabela do iceberg

    Args:
        df (pyspark.sql.dataframe.DataFrame): Dataframe que está chegando da origem
        table (string): Tabela que está sendo tratada
    """
    print('ta no upsert')
    df.createOrReplaceTempView("s")
    print('df linhas')
    print(df)
    spark.sql(f"""
        MERGE INTO glue_catalog.{silver_database_name}.{table} t
        USING s
        ON t.id = s.id
        WHEN MATCHED THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
    """)


def table_processing(source_path, table_name, update_column_name, destination_bucket_path, partition_column_name):
    """Processo principal da camada de processamento para cada tabela

    Deduplicação do dataframe, criação da tabela iceberg e inserção dos dados

    Args:
        df (pyspark.sql.dataframe.DataFrame): Dataframe processado
        table_name (string): Nome da tabela que esta sendo processada
        update_column_name (string): Nome da coluna de identificação principal
        partition_column_name (string): Nome da coluna de particionamento
    """


    try:
        df = spark.read.parquet(source_path)

        if update_column_name:
            df = dedup_df_by_id_and_date(df, update_column_name)
        else:
            df = df.dropDuplicates(["id"])

        schema = get_schema_for_iceberg(df)

        if partition_column_name == 'vehicle_composition_id':
            partition_column_name = "bucket(10, vehicle_composition_id)"

        create_iceberg_table_if_not_exists(spark, silver_database_name, table_name, source_name, owner_name, context_name, schema, destination_bucket_path, partition_column_name)
        print('criou tabela iceberg')

        column_evolution(spark, df, silver_database_name, table_name)
        print('schema evolution')

        upsert_iceberg_table(df, table_name)
        print('fez o upsert')

        print(f"Processamento da tabela {table_name} para o mes {source_path.split('/')[-1]}/{source_path.split('/')[-2]}/{source_path.split('/')[-3]} concluído")

    except Exception as e:
        if 'Path does not exist' in str(e):
            print(f'Caminho não existe em bronze: {source_path}')
        else:
            raise e

def main_process(source_bucket_path, destination_bucket_path, tables_list, extract_date, input_type):
    """Processamento principal orquestrando o processo para cada tabela

    Args:
        source_bucket_path (string): Caminho do bucket de origem para leitura de dados
        destination_bucket_path (string): Caminho do bucket de destino para escrita de dados
        tables_list (dict): Dicionario com as informações das tabelas como nome e coluna de identificação principal
        extract_date (string): Data de processamento do dado que foi extraido na camada anterior
    """

    date = datetime.now()
    last_day = date - timedelta(days=1)

    for item_dic in tables_list:

        table_name = item_dic['name']
        update_column_name = item_dic['update_column_name']
        if 'partition_column_name' in item_dic:
            partition_column_name = item_dic['partition_column_name']
        else:
            partition_column_name = ''

        if 'id_column_name' in item_dic:
            id_column_name = item_dic['id_column_name']
        else:
            id_column_name = False

        # if 'full_load' in item_dic:
        #     full_load = item_dic['full_load']

        if extract_date:
            day_to_extract = datetime.strptime(extract_date, "%Y-%m-%d")
            if full_load == True:
                #EXTRACT DAY VERDADEIRO E FULL_LOAD VERDADEIRO
                if input_type == 'lambda_items' and update_column_name == '':
                    print("**lambda_items + update_column_name = ''")
                    source_path = get_source_path(source_bucket_path, table_name, day_to_extract, update_column_name, full_load)
                    print(source_path)
                    table_processing(source_path, table_name, update_column_name, destination_bucket_path, partition_column_name)
                else:
                    while day_to_extract < last_day:
                        # Calcula o último dia do mês atual (primeiro dia do mês seguinte menos 1)
                        next_month_date = (day_to_extract.replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)

                        # Se o último dia do mês atual ultrapassa o último dia do intervalo, ajusta para `last_day`
                        if next_month_date > last_day:
                            next_month_date = last_day

                        print(f"Processando de {day_to_extract} até {next_month_date}")

                        # Chama a função para processar o mês inteiro
                        source_path = get_source_path(source_bucket_path, table_name, day_to_extract, id_column_name, full_load)
                        print(source_path)

                        # Ajuste para que o processamento seja feito considerando o intervalo de um mês
                        table_processing(source_path, table_name, id_column_name, destination_bucket_path, partition_column_name)
                        
                        # Avança para o próximo mês
                        day_to_extract = (day_to_extract.replace(day=1) + timedelta(days=32)).replace(day=1)
            else:
                #EXTRACT DAY VERDADEIRO + FULL_LOAD FALSO
                source_path = get_source_path(source_bucket_path, table_name, day_to_extract, update_column_name, full_load)
                print("**not extract_date")
                print(source_path)
                table_processing(source_path, table_name, update_column_name, destination_bucket_path, partition_column_name)
        else:#EXTRACT DAY FALSO E FULL LOAD FALSO   E     EXTRACT DAY FALSO E FULL LOAD VERDADEIRO
            source_path = get_source_path(source_bucket_path, table_name, last_day, update_column_name, full_load)
            print("**not extract_date")
            print(source_path)
            table_processing(source_path, table_name, update_column_name, destination_bucket_path, partition_column_name)

if(len(lambda_items)):
    print(f"****Exec main Lambda:{lambda_items} - {extract_date} - {source_bucket_path} - {destination_bucket_path} - ********")
    main_process(source_bucket_path, destination_bucket_path, lambda_items, extract_date, 'lambda_items')

if(len(ecs_items)):
    print(f"****Exec main ECS:{ecs_items} - {extract_date} - {source_bucket_path} - {destination_bucket_path} - ********")
    main_process(source_bucket_path, destination_bucket_path, ecs_items, extract_date, 'ecs_items')


