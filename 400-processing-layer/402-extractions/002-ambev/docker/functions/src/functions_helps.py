# BIBLIOTECAS PADRÃƒO
from datetime import datetime, timedelta
import logging
from typing import Any, Dict, List, Tuple
import numpy as np

# BIBLIOTECAS DE TERCEIROS
import awswrangler as wr
import boto3
import pandas as pd
import pytz
import pyodbc
import pyarrow as pa
import base64

import awswrangler as wr
import logging
from botocore.exceptions import ClientError

# Configuração do logger
logger = logging.getLogger(__name__)

logger.setLevel(logging.INFO)

def get_time_path():
    brasil_tz = pytz.timezone('America/Sao_Paulo')
    now = datetime.now(brasil_tz)

    # Verifica se o minuto é menor que 30
    if now.minute < 30:
        # Se sim, retorna a hora cheia (HH00)
        formatted_time = now.strftime('%H') + '00'
    else:
        # Se não, retorna a hora com "30" (HH30)
        formatted_time = now.strftime('%H') + '30'

    return formatted_time

def str_to_date(date_str):
    """Função para trasformar uma data string para datetime no formato YYYY-MM-DD

    Args:
        date_str (string): Data no formato string

    Returns:
       <class 'datetime.datetime'>: Data no formato timestamp datetime
    """
    return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S') 

def update_item_dynamodb_processed(
    dynamo_table_name: str,
    dynamodb_client: boto3.client,
    table_name: str,
    database: str,
    execution_date: str,
    extraction_date: str,
    extraction_type: str,
    file_path: str
):
    try:
        fields_to_update = {"last_execution_date": str(execution_date)}
        fields_to_update["last_extraction_date"] = str(extraction_date)
        fields_to_update["file_path"] = str(file_path)
        # Updates the last run date if it is greater than the previous one
        # if current_last_extraction_date <= new_last_extraction_date:
        #     fields_to_update["last_extraction_date"] = str(new_last_extraction_date)
        # If load_type is "full_period" or "full_load", update the load_type field
        if extraction_type in ["full"]:
            fields_to_update["date_start"] = ""
            fields_to_update["date_end"] = ""
        # Dynamic construction of the update expression
        update_expression = "SET "
        expression_attribute_values = {}
        for i, (field, value) in enumerate(fields_to_update.items()):
            update_expression += f"{field} = :{field}"
            if i < len(fields_to_update) - 1:
                update_expression += ", "
            expression_attribute_values[f":{field}"] = {"S": value}
        # DynamoDB update
        print(f"tabela dynamo = {dynamo_table_name}, database = {database}, table_name = {table_name}, update_expressiona = {update_expression}, update_atributes = {expression_attribute_values}")
        dynamodb_client.update_item(
            TableName=dynamo_table_name,
             Key={
            'database': {'S': database},  # Partition key
            'table_name': {'S': table_name}  # Sort key
            },
            UpdateExpression= update_expression, # 'SET last_execution_date = :last_execution_date, last_extraction_date = :last_extraction_date',
            ExpressionAttributeValues = expression_attribute_values,
            # {
            # ':last_execution_date': {'S': last_execution_date},
            # ':last_extraction_date': {'S': last_extraction_date}
            # },
        )
        print(
            f"Updated last extract date on DynamoDB table for source {database} and table {table_name}"
        )
    except Exception as e:
        print(
            f"Error updating item in DynamoDB for database {database} and table {table_name}. Error message: {str(e)}"
        )
        raise Exception(
            f"Error updating item in DynamoDB table: {dynamo_table_name} for item with key {database} and {table_name}"
        ) from e

def get_secret(region_name, secret_name):
    """Função para obter as credenciais do AWS Secrets Manager

    Args:
        region_name (string): Região AWS da qual se deseja obter as credenciais
        secret_name (string): Nome do secret a ser obtido do AWS Secrets Manager

    Raises:
        e: Erro ao obter as credenciais do AWS Secrets Manager

    Returns:
        dict: Valores presentes no secret
    """

    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=region_name
    )

    try:
        get_secret_value_response = client.get_secret_value(
            SecretId=secret_name
        )
    except ClientError as e:
        raise e

    secret = get_secret_value_response['SecretString']

    return secret


    
# def create_dtype_from_mssql(connection_parameters, table_name):

#     logger.info(f"Tipagem de dados. Info: {table_name}")

#     try:
#         con = pyodbc.connect(**connection_parameters)
#         # Dividindo o nome da tabela (esquema e nome da tabela)
#         schema, table = table_name.split('.')

#         # Consulta para obter os tipos de dados das colunas
#         query_schema = f"""
#             SELECT COLUMN_NAME, DATA_TYPE
#             FROM INFORMATION_SCHEMA.COLUMNS
#             WHERE TABLE_NAME = '{table}'
#             AND TABLE_SCHEMA = '{schema}'
#             UNION
#             SELECT 'reference_date' AS COLUMN_NAME, 'datetime' as DATA_TYPE
#             ;
#         """

#         mssql_to_athena_dtype = {
#             # Tipos Numéricos
#             'smallint': 'smallint',              # Inteiro pequeno (2 bytes)
#             'integer': 'int',                    # Inteiro (4 bytes)
#             'int': 'int',
#             'bigint': 'bigint',                  # Inteiro grande (8 bytes)
#             'real': 'float',                     # Ponto flutuante de precisão simples
#             'double precision': 'float',        # Ponto flutuante de precisão dupla
#             'numeric': 'float',                # Números decimais com precisão arbitrária
#             'decimal': 'float',                # Decimais
#             'array': 'array',                    # array

#             # Tipos de Texto
#             'character varying': 'string',       # Varchar
#             'varchar': 'string',                 # Varchar
#             'nvarchar': 'string',                 # Varchar
#             'text': 'string',                    # Texto
#             'character': 'char',                 # Char fixo

#             # Tipos de Data/Hora
#             'date': 'date',                      # Data (sem hora)
#             'time': 'time',                      # Hora (sem data)
#             'timestamp': 'timestamp',            # Data e hora (sem fuso horário)
#             'datetime': 'timestamp',
#             'datetime2': 'timestamp',
#             'timestamp without time zone': 'timestamp',  # Data e hora sem fuso horário
#             'timestamp with time zone': 'timestamp with time zone',  # Data e hora com fuso horário
#             'interval': 'interval',              # Intervalo de tempo (não suportado diretamente, pode ser string)

#             # Tipos Booleanos
#             'boolean': 'boolean',                # Booleano

#             # Tipos de Dados Binários
#             'bytea': 'binary',                   # Dados binários (armazenados como binário)
#             'varbinary': 'string',

#             # Tipos de Dados JSON
#             'json': 'string',                      # JSON
#             'jsonb': 'string',                     # JSON binário (compatível com JSON em Athena)

#             # Tipos Geométricos (convertidos para strings)
#             'point': 'string',                   # Ponto (representado como string ou JSON)
#             'polygon': 'string',                 # Polígono (representado como string ou JSON)
#             'line': 'string',                    # Linha (representada como string ou JSON)
#             'circle': 'string',                  # Círculo (representado como string ou JSON)

#             # Tipos UUID
#             'uuid': 'string',                    # UUID (armazenado como string)

#             # Tipos Especiais
#             'money': 'float',                  # Dinheiro (armazenado como decimal)
#             'bit': 'string', 
#             'uniqueidentifier': 'string'
#         }


#         df_schema = wr.sqlserver.read_sql_query(query_schema, con=con)

#         con.close()

    # except Exception as e:
    #     logger.error(f"Erro incremental extraction: {e}")
    #     con.close()
    #     raise e

    # df_dict = df_schema.to_dict(orient='records')

    # logger.info(f"Schema original. Info: {df_dict}")

    # # Criar o dicionário dtype a partir do schema do banco de dados
    # dtype = {row['COLUMN_NAME']: mssql_to_athena_dtype.get(row['DATA_TYPE'], 'string') for index, row in df_schema.iterrows()}

    # # Exibir o dtype detectado para verificação
    # logger.info(f"Schema pos tipagem. Info: {dtype}")

    # return dtype

# --------------------------------------------
# 1. Função que mapeia tipos e corrige binários
# --------------------------------------------

        

def prepare_for_athena_parquet(df: pd.DataFrame, col_types_mssql: dict, mssql_to_athena_dtype: dict):
    """
    Corrige colunas binárias (varbinary), aplica os mapeamentos de tipos MSSQL → Athena
    e retorna o DataFrame tratado + dicionário de tipos para uso no AWS Wrangler (dtype).
    """
    df_corrigido = df.copy()
    dtype_dict = {}

    for col in df_corrigido.columns:
        mssql_type = col_types_mssql.get(col, 'varchar').lower()  # fallback em 'varchar'
        athena_type = mssql_to_athena_dtype.get(mssql_type, 'string')  # fallback em 'string'

        # Corrige colunas binárias
        if mssql_type == 'varbinary':
            df_corrigido[col] = df_corrigido[col].apply(
                lambda x: base64.b64encode(x).decode('utf-8') if isinstance(x, (bytes, bytearray)) else x
            )

        dtype_dict[col] = athena_type

    return df_corrigido, dtype_dict



# --------------------------------------------
# 2. Função que extrai os tipos da tabela
# --------------------------------------------

def create_dtype_from_mssql(connection_parameters, table_name):
    logger.info(f"Tipagem de dados. Info: {table_name}")
    con = pyodbc.connect(**connection_parameters)
    schema, table = table_name.split('.')

    query_schema = f"""
        SELECT COLUMN_NAME, DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME = '{table}'
        AND TABLE_SCHEMA = '{schema}'
        UNION
        SELECT 'reference_date' AS COLUMN_NAME, 'datetime' as DATA_TYPE;
    """

    mssql_to_athena_dtype = {
        'smallint': 'smallint',
        'integer': 'int',
        'int': 'int',
        'bigint': 'bigint',
        'real': 'float',
        'double precision': 'float',
        'numeric': 'float',
        'decimal': 'float',
        'array': 'array',
        'character varying': 'string',
        'varchar': 'string',
        'nvarchar': 'string',
        'text': 'string',
        'character': 'char',
        'date': 'date',
        'time': 'time',
        'timestamp': 'timestamp',
        'datetime': 'timestamp',
        'datetime2': 'timestamp',
        'timestamp without time zone': 'timestamp',
        'timestamp with time zone': 'timestamp with time zone',
        'interval': 'interval',
        'boolean': 'boolean',
        'bytea': 'binary',
        'varbinary': 'binary',
        'json': 'string',
        'jsonb': 'string',
        'point': 'string',
        'polygon': 'string',
        'line': 'string',
        'circle': 'string',
        'uuid': 'string',
        'money': 'float',
        'bit': 'string',
        'uniqueidentifier': 'string'
    }

    df_schema = wr.sqlserver.read_sql_query(query_schema, con=con)
    con.close()

    tipos_mssql = dict(zip(df_schema['COLUMN_NAME'], df_schema['DATA_TYPE']))
    return tipos_mssql, mssql_to_athena_dtype


# --------------------------------------------
# 3. Função final para exportar
# --------------------------------------------


def write_data_to_s3(df, path, dtype, erro_path=None):
    print(f"dentro da função de escrita no s3 {path}")
    """Função para escrita de dados no s3 forçando a tipagem de dados de acordo
    com a fonte de dados mssql

    Args:
        df (_type_): Data frame com os dados processados para serem escritos no s3
        path (string): URI do s3 com caminho onde devem ser escritos os dados
        dtype (_type_): Dicionário com mapeamento de coluna e tipagem que deve ser escrita
    """
    # new_path = f"{path}/{uuid.uuid4()}.parquet"
    # new_erro_path = f"{erro_path}/{uuid.uuid4()}.parquet"
    if df.empty:
        logger.info(f"Dataframe vazio, nenhuma escrita realizada para path: {path}")
        return

    try:
        wr.s3.to_parquet(
            df=df,
            path=path,
            dataset=True,
            schema_evolution=True,
            compression='snappy',
            use_threads=True,
            dtype=dtype  # <- 100% compatível agora
        )

    except Exception as e:
        logger.error(f"Erro ao salvar com dtype fornecido. Tentando com dtype convertido para string. Erro: {e}")
 
        df = df.astype(str)
        wr.s3.to_parquet(
            df=df,
            path=erro_path,
            dataset=True,
            mode='append'
        )

