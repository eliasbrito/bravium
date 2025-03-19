import awswrangler as wr
import boto3
from botocore.exceptions import ClientError
import pyodbc
import pandas as pd
import json
from datetime import date
import uuid
import os
from datetime import datetime
import pytz

secret_name = os.environ['SECRET_SQL_ID']
region_name = os.environ['REGION']
bucket = os.environ['INGESTION_BUCKET_NAME']
parameter_dt_insert_name = os.environ['PARAMETER_DATE_INSERT']
parameter_dt_update_name = os.environ['PARAMETER_DATE_UPDATE']
brt = pytz.timezone('America/Sao_Paulo')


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

def put_parameter(parameter_name, parameter_value):
    ssm = boto3.client('ssm', region_name=region_name)

    response = ssm.put_parameter(
        Name=parameter_name,
        Value=parameter_value,
        Type='String',
        Overwrite=True 
    )

def get_parameter(parameter_name):

    ssm = boto3.client('ssm', region_name=region_name)

    response = ssm.get_parameter(
        Name = parameter_name,
        WithDecryption = False
    )
    
    parameter_value = response['Parameter']['Value']
    return parameter_value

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
    
    table_reference = event['owner'] + '.' + event['table_name']
    columns = event["column_updated"]
    column_insert = columns[0]
    column_update = columns[1]
    dtini = event['date_start']
    dtfim = event['date_end']

    print(f"tabela: {table_reference} - colum_insert: {column_insert}")
    
    
    secret = json.loads(get_secret())
    
    con_string = f"driver=ODBC Driver 18 for SQL Server; server={secret['host']},{secret['port']}; database={secret['dbname']}; uid={secret['username']};pwd={secret['password']};encrypt=no;TrustServerCertificate=yes;"
    
    con = pyodbc.connect(con_string)
    
    # Pega o nome dos parâmetros no parameter store
    last_date_time_insert = get_parameter(parameter_dt_insert_name)
    last_date_time_update = get_parameter(parameter_dt_update_name)

    query_inserted = query_inserted_rows(last_date_time_insert, event['coluna_insert'], event['tabela'],event['data_inicio'],event['data_fim'])
    query_updated = query_updated_rows(last_date_time_update, event['coluna_update'], event['tabela'],event['data_inicio'],event['data_fim'])

    df_insert = wr.sqlserver.read_sql_query(sql = query_inserted, con = con)
    df_update = wr.sqlserver.read_sql_query(sql = query_updated, con = con)

    df = pd.concat([df_insert, df_update], ignore_index=True)
    #df = wr.sqlserver.read_sql_query(sql = query, con = con)
    
    con.close()
    
    path_s3 = f's3://{bucket}/Bravium/{table_reference}/{date.today().strftime("%Y/%m/%d")}/{uuid.uuid4()}.parquet'
    
    if (dtini is None or not dtini) and  (dtfim is None or not dtfim):
        if df_insert.empty:
            new_last_date_time = datetime.now(brt)
            put_parameter(parameter_dt_insert_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
        else:
            new_last_date_time = df.iloc[0][column_insert]
            put_parameter(parameter_dt_insert_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
        
        if df_update.empty:
            new_last_date_time = datetime.now(brt)
            put_parameter(parameter_dt_update_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
        else:
            new_last_date_time = df.iloc[0][column_update]
            put_parameter(parameter_dt_update_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
    
    if df.empty:
        return None
    else:
        wr.s3.to_parquet(df = df, path = path_s3, index = False)
        return path_s3
