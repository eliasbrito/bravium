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

secret_name = "prod/CrefazOn/SqlServer"
region_name = os.environ['REGION']
bucket = os.environ['INGESTION_BUCKET_NAME']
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

# Fato
def query_fact_table(last_date_time, column, table):
    query = f"""
            SELECT *
            FROM {table}
            WHERE CONVERT(DATETIME, {column}) > CONVERT(DATETIME, '{last_date_time}', 120)
            AND {column} <= GETDATE()
            ORDER BY {column} DESC;
        """
    return query

# Dimensão
def query_dimension_table(table):
    query = f"""
            SELECT * FROM {table};
        """
    return query
    

def lambda_handler(event, context):
    
    table_reference = event['tabela'].replace('.', '_')
    
    secret = json.loads(get_secret())
    
    con_string = f"driver=ODBC Driver 18 for SQL Server; server={secret['host']},{secret['port']}; database={secret['dbname']}; uid={secret['username']};pwd={secret['password']};encrypt=no;"
    
    con = pyodbc.connect(con_string)
    
    if table_reference == "log_salvamentoproposta":
        parameter_name = os.environ['PARAMETER_LOG_SALVAMENTOPROPOSTA']
        last_date_time = get_parameter(parameter_name)
        column = 'Datahora'
        query = query_fact_table(last_date_time, column, event['tabela'])
    elif table_reference == "log_entidade":
        parameter_name = os.environ['PARAMETER_LOG_ENTIDADE']
        last_date_time = get_parameter(parameter_name)
        column = 'DataOperacao'
        query = query_fact_table(last_date_time, column, event['tabela'])
    elif table_reference == "dbo_proposta":
        parameter_name = os.environ['PARAMETER_DBO_PROPOSTA']
        last_date_time = get_parameter(parameter_name)
        column = 'UltimaAlteracao'
        query = query_fact_table(last_date_time, column, event['tabela'])
    elif table_reference == "dbo_propostaetapa":
        query = query_dimension_table(event['tabela'])
    elif table_reference == "dbo_propostadecisao":
        query = query_dimension_table(event['tabela'])
    elif table_reference == "dbo_produto":
        query = query_dimension_table(event['tabela'])
    
    df = wr.sqlserver.read_sql_query(sql = query, con = con)
    
    con.close()
    
    path_s3 = f's3://{bucket}/CrefazOn/{table_reference}/{date.today().strftime("%Y/%m/%d")}/{uuid.uuid4()}.parquet'
    if table_reference == "dbo_proposta" or table_reference == "log_entidade" or table_reference == "log_salvamentoproposta":
        if df.empty:
            new_last_date_time = datetime.now(brt)
            put_parameter(parameter_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
            return None
        else:
            new_last_date_time = df.iloc[0][column]
            wr.s3.to_parquet(df = df, path = path_s3, index = False)
            put_parameter(parameter_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
            return path_s3
    else:
        wr.s3.to_parquet(df = df, path = path_s3, index = False)
        return path_s3