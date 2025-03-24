# BIBLIOTECAS PADRÃO
from datetime import date, datetime
import json
import uuid
import os
import pytz
import logging

# BIBLIOTECAS DE TERCEIROS
import awswrangler as wr
import pyodbc
import pandas as pd
import boto3
from botocore.exceptions import ClientError

# BIBLIOTECAS PRÓPRIAS
import functions_helps as func_help

secret_name = os.environ['SECRET_SQL_ID']
region_name = os.environ['REGION']
bucket = os.environ['INGESTION_BUCKET_NAME']
brt = pytz.timezone('America/Sao_Paulo')
DYNAMO_TABLE_NAME_CONFIG_INGESTION = os.environ["DYNAMO_TABLE_NAME_CONFIG_INGESTION"]

# Basic logging configuration
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Get secrets parameters values
def get_secret():    
    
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

def query_inserted_rows(last_date_time, column_insert, table, dtini, dtfim):
    if (dtini is None or not dtini) and  (dtfim is None or not dtfim):
        query = f"""
            SELECT *
            FROM {table}
            WHERE 
                CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME, '{last_date_time}', 120) 
            AND CONVERT(DATETIME, {column_insert}) <= GETDATE()
            ORDER BY {column_insert} DESC;
        """
    elif (dtini is not None and dtini != "") and  (dtfim is None or not dtfim):
        query = f"""
            SELECT *
            FROM {table}
            WHERE 
                CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME, '{dtini}', 120) 
            AND CONVERT(DATETIME, {column_insert}) <= GETDATE()
            ORDER BY {column_insert} DESC;
        """
    elif dtini is not None and dtini != "" and dtfim is not None and dtfim != "":
        query = f"""
            SELECT *
            FROM {table}
            WHERE 
                CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME, '{dtini}', 120) 
            AND CONVERT(DATETIME, {column_insert}) <= CONVERT(DATETIME, '{dtfim}', 120)
            ORDER BY {column_insert} DESC;
        """
    return query

def query_updated_rows(last_date_time, column_update, table, dtini, dtfim):
    if (dtini is None or not dtini) and  (dtfim is None or not dtfim):
        query = f"""
            SELECT *
            FROM {table}
            WHERE 
                CONVERT(DATETIME, {column_update}) > CONVERT(DATETIME, '{last_date_time}', 120)
            AND CONVERT(DATETIME, {column_update}) <= GETDATE()
            ORDER BY {column_update} DESC;
        """
    elif (dtini is not None and dtini != "") and  (dtfim is None or not dtfim):
        query = f"""
            SELECT *
            FROM {table}
            WHERE 
                CONVERT(DATETIME, {column_update}) > CONVERT(DATETIME, '{dtfim}', 120)
            AND CONVERT(DATETIME, {column_update}) <= GETDATE()
            ORDER BY {column_update} DESC;
        """
    elif dtini is not None and dtini != "" and dtfim is not None and dtfim != "":
        query = f"""
            SELECT *
            FROM {table}
            WHERE 
                CONVERT(DATETIME, {column_update}) > CONVERT(DATETIME, '{dtini}', 120)
            AND CONVERT(DATETIME, {column_update}) <= CONVERT(DATETIME, '{dtfim}', 120)
            ORDER BY {column_update} DESC;
        """
    return query

def lambda_handler(event, context):
    # Load variables values from dynamo / step functions
    database = event['database']
    table = event['table_name']
    owner = event['owner']
    table_reference = owner + '.' + table
    columns = event["column_updated"]
    column_insert = columns[0]
    column_update = columns[1]
    dtini = event['date_start']
    dtfim = event['date_end']
    last_date_time_insert = event['last_extraction_date_insert']
    last_date_time_update = event['last_extraction_date_update'] 

    # get secrets
    secret = json.loads(get_secret())
    
    con_string = f"driver=ODBC Driver 18 for SQL Server; server={secret['host']},{secret['port']}; database={secret['dbname']}; uid={secret['username']};pwd={secret['password']};encrypt=no;TrustServerCertificate=yes;"
    
    con = pyodbc.connect(con_string)
    
    query_inserted = query_inserted_rows(last_date_time_insert,column_insert, table_reference,dtini,dtfim)
    print(f"query_insert: {query_inserted}")
    query_updated = query_updated_rows(last_date_time_update, column_update, table_reference,dtini,dtfim)
    print(f"query updated: {query_updated}")

    df_insert = wr.sqlserver.read_sql_query(sql = query_inserted, con = con)
    df_update = wr.sqlserver.read_sql_query(sql = query_updated, con = con)

    print(df_update.head(50))

    df = pd.concat([df_insert, df_update], ignore_index=True)
    
    con.close()
    
    path_s3 = f's3://{bucket}/Bravium/{table_reference}/{date.today().strftime("%Y/%m/%d")}/{uuid.uuid4()}.parquet'
    
    dynamodb_client = boto3.client("dynamodb", region_name=region_name)
  
    if (dtini is None or not dtini) and  (dtfim is None or not dtfim):
        if df_insert.empty:
            new_last_date_time = datetime.now(brt)
            print(f"se dtini e dtfim vazios e df_insert vazio entao dt atualizacao: {new_last_date_time}")
            # Updated DynamoDB table
            func_help.update_item_dynamodb_processed(
                DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                    dynamodb_client,
                    table,
                    database,
                    new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),
                    "I"
                )
            #put_parameter(parameter_dt_insert_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
        else:
            new_last_date_time = df_insert.iloc[0][column_insert]
            print(f"se dtini e dtfim vazios e df_insert NAO vazio entao dt atualizacao: {new_last_date_time}")
            func_help.update_item_dynamodb_processed(
                DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                    dynamodb_client,
                    table,
                    database,
                    new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),
                    "I"
                )
            #put_parameter(parameter_dt_insert_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
        
        if df_update.empty:
            new_last_date_time = datetime.now(brt)
            print(f"se dtini e dtfim vazios e df_update vazio entao dt atualizacao: {new_last_date_time}")
            func_help.update_item_dynamodb_processed(
                DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                    dynamodb_client,
                    table,
                    database,
                    new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),
                    "U"
                )
            #put_parameter(parameter_dt_update_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
        else:
            new_last_date_time = df_update.iloc[0][column_update]
            print(f"se dtini e dtfim vazios e df_update NAO vazio entao dt atualizacao: {new_last_date_time}")
            func_help.update_item_dynamodb_processed(
                DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                    dynamodb_client,
                    table,
                    database,
                    new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),
                    "U"
                )            
            #put_parameter(parameter_dt_update_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
    
    if df.empty:
        return None
    else:
        wr.s3.to_parquet(df = df, path = path_s3, index = False)
        return path_s3
