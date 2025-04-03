# BIBLIOTECAS PADRÃƒO
from datetime import datetime, timedelta
import logging
from typing import Any, Dict, List, Tuple

# BIBLIOTECAS DE TERCEIROS
import awswrangler as wr
import boto3
import pandas as pd
import pytz
import pyodbc

# BIBLIOTECAS PRÃ“PRIAS
#import functions_database as func_db


# Basic logging configuration
logger = logging.getLogger()
logger.setLevel(logging.INFO)


# def split_data_by_day(
#     df: pd.DataFrame, column_updated: str
# ) -> Dict[datetime.date, pd.DataFrame]:
#     """
#     Split a DataFrame into multiple DataFrames, each containing data for a single day.

#     This function takes a DataFrame and groups its rows by unique dates based on a specified
#     timestamp column, returning a dictionary where each key is a date, and each value is a
#     DataFrame with rows from that date.

#     Args:
#         df (pd.DataFrame): The DataFrame to split, containing a datetime column.
#         column_updated (str): The name of the column with datetime information used for grouping.

#     Returns:
#         Dict[datetime.date, pd.DataFrame]: A dictionary with dates as keys and DataFrames as values,
#                                            each containing rows corresponding to a specific day.
#     """
#     df[column_updated] = pd.to_datetime(df[column_updated], format="ISO8601")
#     grouped = df.groupby(df[column_updated].dt.date)
#     return {date: group for date, group in grouped}


# def s3_save_by_day(
#     df: pd.DataFrame,
#     column_updated: str,
#     bucket_name: str,
#     source: str,
#     table_name: str,
#     load_type: str,
#     date: str = None,
#     dtypes: dict = None,
# ) -> List[str]:
#     """
#     Save a DataFrame to an S3 bucket in Parquet format, with the option to split data by day.

#     This function saves data from a DataFrame to an S3 bucket, organizing the data into folders
#     by date if specified. It supports full or incremental loads, where full loads can be divided
#     by day based on a timestamp column, and incremental or full_period loads can be saved to a
#     specific date directory.

#     Args:
#         df (pd.DataFrame): The DataFrame to save.
#         column_updated (str): The column containing datetime values used for daily grouping.
#         bucket_name (str): The name of the S3 bucket.
#         source (str): Source identifier, used in the S3 path structure.
#         table_name (str): Name of the table, used in the S3 path structure.
#         load_type (str): Type of load.
#         date (str, optional): Date string in 'YYYY-MM-DD' format, used when 'load_type' is "incremental" or "full_period". Defaults to None.
#         dtypes (dict, optional): Dictionary specifying data types for DataFrame columns. Defaults to None.

#     Raises:
#         ValueError: If 'load_type' is not one of "full", "incremental", "full_period" or "full_load".

#     Returns:
#         List[str]: A list of S3 paths where the data was saved.

#     Notes:
#         - For "full" load with a specified 'column_updated', the data will be split by day based on 'column_updated'.
#         - For "incremental" or "full_period" loads, data will be saved under a specific date path.
#         - Logs the operation result, including information on data insertion by day or empty DataFrame.
#     """
#     if not df.empty:
#         if load_type == "full" and column_updated:
#             dfs_by_day = split_data_by_day(df, column_updated)
#             response_path_all = []
#             for date, daily_df in dfs_by_day.items():
#                 path = f"s3://{bucket_name}/{source}/{table_name.replace(".", "_")}/{date.year}/{date.month:02}/{date.day:02}"
#                 response_path = save_to_s3_parquet(
#                     daily_df, path, source, table_name, dtypes=dtypes
#                 )
#                 response_path_all += response_path
#                 logger.info(
#                     "Data inserted into s3 for the table %s and for the day %s",
#                     table_name,
#                     date,
#                 )
#         elif (
#             (load_type == "incremental")
#             or (load_type == "full_period")
#             or (load_type == "full_load")
#         ):
#             path = f"s3://{bucket_name}/{source}/{table_name.replace(".", "_")}/{date.replace("-", "/")}"
#             response_path_all = save_to_s3_parquet(
#                 df, path, source, table_name, dtypes=dtypes
#             )
#             logger.info(
#                 "Data inserted into s3 for the table %s and for the day %s",
#                 table_name,
#                 date,
#             )
#         elif load_type == "full" and not column_updated:
#             path = f"s3://{bucket_name}/{source}/{table_name.replace(".", "_")}"
#             response_path_all = save_to_s3_parquet(
#                 df, path, source, table_name, dtypes=dtypes
#             )
#             logger.info("Data inserted into s3 for the table %s", table_name)
#         else:
#             raise ValueError(
#                 "The 'load_type' parameter must be either 'full', 'incremental', 'full_period' or 'full_load'."
#             )
#         return response_path_all
#     else:
#         logger.info(
#             "Empty dataframe. There was no new data for the table %s",
#             table_name,
#         )
#         return []


# def save_to_s3_parquet(
#     df: pd.DataFrame,
#     path: str,
#     source: str,
#     table: str,
#     index: bool = False,
#     dataset: bool = True,
#     mode: str = "overwrite",
#     dtypes: dict = None,
# ) -> list:
#     """
#     Save a Pandas DataFrame to an S3 bucket in Parquet format using AWS Data Wrangler.

#     This function saves the DataFrame to the specified S3 path, with additional options for specifying
#     the dataset format, index handling, writing mode, and custom data types. It logs the success or
#     failure of the save operation with the source and table names for easy tracking.

#     Args:
#         df (pd.DataFrame): The DataFrame to save.
#         path (str): S3 bucket path where the Parquet file will be saved.
#         source (str): Identifier for the data source, used in logging.
#         table (str): Identifier for the table, used in logging.
#         index (bool, optional): Whether to write the DataFrame index to the file. Defaults to False.
#         dataset (bool, optional): If True, writes the data in dataset format, allowing partitioned data.
#                                   Defaults to True.
#         mode (str, optional): Write mode, either "overwrite" or "append". Defaults to "overwrite".
#         dtypes (dict, optional): Dictionary specifying data types for DataFrame columns. Defaults to None.

#     Raises:
#         Exception: If saving the data fails, raises an exception with a detailed error message.

#     Returns:
#         list: List of paths where the data was saved in S3.
#     """
#     try:
#         response = wr.s3.to_parquet(
#             df=df,
#             path=path,
#             index=index,
#             dataset=dataset,
#             mode=mode,
#             dtype=dtypes,
#         )
#         logger.info(
#             "Data saved to bucket successfully for source %s and table %s",
#             source,
#             table,
#         )
#         return response["paths"]
#     except Exception as e:
#         logger.info(
#             "Error saving data to bucket for source %s and table %s. Error message: %s",
#             source,
#             table,
#             str(e),
#         )
#         raise Exception(f"Erro ao salvar dados no S3 em {path}") from e


def update_item_dynamodb_processed(
    dynamo_table_name: str,
    dynamodb_client: boto3.client,
    table_name: str,
    database: str,
    new_last_extraction_date: str,
    current_last_extraction_date: str,
    extraction_type: str
):
    try:
        brazil_tz = pytz.timezone("America/Sao_Paulo")
        last_execution_date = datetime.now(brazil_tz).strftime("%Y-%m-%d %H:%M:%S")
        last_extraction_date = datetime.now(brazil_tz).strftime("%Y-%m-%d %H:%M:%S")
        fields_to_update = {"last_execution_date": str(last_execution_date)}
        # Updates the last run date if it is greater than the previous one
        if current_last_extraction_date <= new_last_extraction_date:
            fields_to_update["last_extraction_date"] = str(new_last_extraction_date)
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

# def assume_role_and_create_client(
#     role_arn: str, session_name: str, client_service: str, region_name: str
# ) -> boto3.client:
#     """
#     Assumes an AWS IAM role and creates a boto3 client for a specified service.

#     This function uses the AWS Security Token Service (STS) to assume a role specified by
#     the provided ARN ('role_arn'). It then retrieves temporary credentials and creates a
#     boto3 client for the desired AWS service.

#     Args:
#         role_arn (str): The Amazon Resource Name (ARN) of the role to assume.
#         session_name (str): An identifier for the assumed session.
#         client_service (str): The AWS service for which the boto3 client is to be created
#             (e.g., "cognito", "dynamodb").
#         region_name (str): The AWS region for the client.

#     Returns:
#         boto3.client: A boto3 client configured with the temporary credentials obtained
#             from assuming the role.
#     """
#     sts_client = boto3.client("sts", region_name=region_name)
#     assumed_role = sts_client.assume_role(
#         RoleArn=role_arn, RoleSessionName=session_name
#     )
#     credentials = assumed_role["Credentials"]
#     client = boto3.client(
#         client_service,
#         aws_access_key_id=credentials["AccessKeyId"],
#         aws_secret_access_key=credentials["SecretAccessKey"],
#         aws_session_token=credentials["SessionToken"],
#         region_name=region_name
#     )
#     return client


# def process_dates(
#     event: Dict[str, Any], con: boto3.client = None
# ) -> Tuple[pd.DatetimeIndex, str]:
#     """
#     Processes dates based on the extraction type specified in the event.

#     This function calculates a range of dates ('pd.DatetimeIndex') based on the information provided
#     in the input event and the extraction type. It supports full period extractions, incremental extractions,
#     and full loads for PostgreSQL databases.

#     Args:
#         event (Dict[str, Any]): Dictionary containing the event parameters.
#         con (Optional[boto3.client], optional): Optional database connection.
#             Required for PostgreSQL queries during full loads. Defaults to None.

#     Returns:
#         Tuple[pd.DatetimeIndex, str]:
#             - 'dates' (pd.DatetimeIndex): Calculated date range.
#             - 'date_end' (str): Calculated or extracted end date.
#     Raises:
#         ValueError: If input event does not match the accepted pattern for the extraction process.
#     """
#     date_start = event["date_start"]
#     date_end = event["date_end"]
#     extraction_type = event["extraction_type"]
#     reference = event["reference"]
#     if date_start != "" and date_end != "" and extraction_type == "full_period":
#         date_start = datetime.strptime(date_start, "%Y-%m-%d")
#         date_end = datetime.strptime(date_end, "%Y-%m-%d")
#         dates = pd.date_range(start=date_start, end=date_end, freq="D")
#     elif extraction_type == "incremental":
#         # Date of last execution until D-1
#         date_end = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
#         last_extraction_date = event["last_extraction_date"]
#         date_start = datetime.strptime(last_extraction_date, "%Y-%m-%d") + timedelta(
#             days=1
#         )
#         if date_start == date_end:
#             dates = pd.DatetimeIndex([])
#         else:
#             dates = pd.date_range(start=date_start, end=date_end, freq="D")
#     # Process just for postegresql database
#     elif extraction_type == "full_load" and reference == "postgresql":
#         query_date = func_db.generate_query(
#             event["table_name"], extraction_type, event["column_updated"]
#         )
#         df_date = func_db.connection_query_postgresql(con, query_date)
#         date_end = str(df_date["max_timestamp"].iloc[0].date())
#         date_start = str(df_date["min_timestamp"].iloc[0].date())
#         dates = pd.date_range(start=date_start, end=date_end, freq="D")
#     else:
#         logger.info(
#             "Input event does not match the accepted pattern for the extraction process. Event: %s",
#             event,
#         )
#         raise ValueError(
#             f"Input event does not match the accepted pattern for the extraction process. Event: {event}"
#         )
#     return dates, date_end

import pyodbc
import pandas as pd
import awswrangler as wr
import logging

# Configuração do logger
logger = logging.getLogger(__name__)

import pyodbc
import pandas as pd
import awswrangler as wr
import logging

# Configuração do logger
logger = logging.getLogger(__name__)


def create_dtype_from_mssql(connection_parameters, table_name):

    logger.info(f"Tipagem de dados. Info: {table_name}")

    try:
        con = pyodbc.connect(**connection_parameters)
        # Dividindo o nome da tabela (esquema e nome da tabela)
        schema, table = table_name.split('.')

        # Consulta para obter os tipos de dados das colunas
        query_schema = f"""
            SELECT COLUMN_NAME, DATA_TYPE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_NAME = '{table}'
            AND TABLE_SCHEMA = '{schema}'
            UNION
            SELECT 'reference_date' AS COLUMN_NAME, 'datetime' as DATA_TYPE
            ;
        """

        mssql_to_athena_dtype = {
            # Tipos Numéricos
            'smallint': 'smallint',              # Inteiro pequeno (2 bytes)
            'integer': 'int',                    # Inteiro (4 bytes)
            'bigint': 'bigint',                  # Inteiro grande (8 bytes)
            'real': 'float',                     # Ponto flutuante de precisão simples
            'double precision': 'double',        # Ponto flutuante de precisão dupla
            'numeric': 'decimal',                # Números decimais com precisão arbitrária
            'decimal': 'decimal',                # Decimais
            'array': 'array',                    # array

            # Tipos de Texto
            'character varying': 'string',       # Varchar
            'varchar': 'string',                 # Varchar
            'text': 'string',                    # Texto
            'character': 'char',                 # Char fixo

            # Tipos de Data/Hora
            'date': 'date',                      # Data (sem hora)
            'time': 'time',                      # Hora (sem data)
            'timestamp': 'timestamp',            # Data e hora (sem fuso horário)
            'timestamp without time zone': 'timestamp',  # Data e hora sem fuso horário
            'timestamp with time zone': 'timestamp with time zone',  # Data e hora com fuso horário
            'interval': 'interval',              # Intervalo de tempo (não suportado diretamente, pode ser string)

            # Tipos Booleanos
            'boolean': 'boolean',                # Booleano

            # Tipos de Dados Binários
            'bytea': 'binary',                   # Dados binários (armazenados como binário)

            # Tipos de Dados JSON
            'json': 'string',                      # JSON
            'jsonb': 'string',                     # JSON binário (compatível com JSON em Athena)

            # Tipos Geométricos (convertidos para strings)
            'point': 'string',                   # Ponto (representado como string ou JSON)
            'polygon': 'string',                 # Polígono (representado como string ou JSON)
            'line': 'string',                    # Linha (representada como string ou JSON)
            'circle': 'string',                  # Círculo (representado como string ou JSON)

            # Tipos UUID
            'uuid': 'string',                    # UUID (armazenado como string)

            # Tipos Especiais
            'money': 'decimal',                  # Dinheiro (armazenado como decimal)
        }


        df_schema = wr.sqlserver.read_sql_query(query_schema, con=con)

        con.close()

    except Exception as e:
        logger.error(f"Erro incremental extraction: {e}")
        con.close()
        raise e

    df_dict = df_schema.to_dict(orient='records')

    logger.info(f"Schema original. Info: {df_dict}")

    # Criar o dicionário dtype a partir do schema do banco de dados
    dtype = {row['COLUMN_NAME']: mssql_to_athena_dtype.get(row['DATA_TYPE'], 'string') for index, row in df_schema.iterrows()}

    # Exibir o dtype detectado para verificação
    logger.info(f"Schema pos tipagem. Info: {dtype}")

    return dtype


def write_data_to_s3(df, path, dtype, erro_path=None):
    """Função para escrita de dados no s3 forçando a tipagem de dados de acordo
    com a fonte de dados mssql

    Args:
        df (_type_): Data frame com os dados processados para serem escritos no s3
        path (string): URI do s3 com caminho onde devem ser escritos os dados
        dtype (_type_): Dicionário com mapeamento de coluna e tipagem que deve ser escrita
    """
    if df.empty:
        logger.info(f"Dataframe vazio, nenhuma escrita realizada para path: {path}")
        return

    try:
        wr.s3.to_parquet(
            df=df,
            path=path,
            mode='append',
            dataset=True,
            dtype=dtype
        )

    except Exception as e:
        logger.error(f"Erro ao salvar com dtype fornecido. Tentando com dtype convertido para string. Erro: {e}")
#        wr.s3.to_parquet(df = df, path = erro_path, index = False)
        df = df.astype(str)
        wr.s3.to_parquet(
            df=df,
            path=erro_path,
            mode='append',
            dataset=True
        )

