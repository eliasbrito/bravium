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

#secret_name = "prod/Crivo/SqlServer"
#region_name = os.environ['REGION']
#bucket = os.environ['INGESTION_BUCKET_NAME']
#parameter_name = os.environ['PARAMETER_DBO_OPERACAO']
#brt = pytz.timezone('America/Sao_Paulo')

# def get_secret():    
    
#     session = boto3.session.Session()
#     client = session.client(
#         service_name='secretsmanager',
#         region_name=region_name
#     )

#     try:
#         get_secret_value_response = client.get_secret_value(
#             SecretId=secret_name
#         )
#     except ClientError as e:
#         raise e

#     secret = get_secret_value_response['SecretString']    
#     return secret

# def put_parameter(parameter_name, parameter_value):
#     ssm = boto3.client('ssm', region_name=region_name)

#     ssm.put_parameter(
#         Name=parameter_name,
#         Value=parameter_value,
#         Type='String',
#         Overwrite=True 
#     )

# def get_parameter(parameter_name):

#     ssm = boto3.client('ssm', region_name=region_name)

#     response = ssm.get_parameter(
#         Name = parameter_name,
#         WithDecryption = False
#     )
    
#     parameter_value = response['Parameter']['Value']
#     return parameter_value

#last_date_time = get_parameter(parameter_name)
# query_dbo_operacao = f"""
#         SELECT *
#         FROM dbo.Operacao
#         WHERE CONVERT(DATETIME, DATAOPERACAO) > CONVERT(DATETIME, '{last_date_time}', 120)
#         AND DATAOPERACAO <= DATEADD(HOUR, -3, GETDATE())
#         ORDER BY DATAOPERACAO DESC;
#     """

def lambda_handler(event, context):

    conn_params = {
        "host": "dwsrv01.database.windows.net",  
        "port": 1433,  
        "database": "ambevdw",  
        "user": "usr_BR1230007",  
        "password": "gOEW19WvJOJ14JMI",  
        "driver": "ODBC Driver 18 for SQL Server"  
    }

    try:
        with pyodbc.connect(**conn_params) as con:
            df = wr.sqlserver.read_sql_query(
                sql="SELECT top 10 * FROM sellout_cube.dpdv_unificada",
                con=con
            )

            print(df)
    except Exception as e:
        # Em caso de erro, retornar a exceção
        print(e)
        return {"statusCode": 500, "body": f"Erro: {str(e)}"}


    # table_reference = event['tabela'].replace('.', '_')
    # new_last_date_time = pd.Timestamp(last_date_time)
    # print(new_last_date_time)

    # secret = json.loads(get_secret())
    
    # con_string = f"driver=ODBC Driver 18 for SQL Server; server={secret['host']},{secret['port']}; database={secret['dbname']}; uid={secret['username']};pwd={secret['password']};encrypt=no;"
    
    # con = pyodbc.connect(con_string)

    # query_name = f'query_{table_reference}'
                
    # dfs = wr.sqlserver.read_sql_query(sql = globals()[query_name],con=con,chunksize=5000)
    # path_s3 = f's3://{bucket}/Crivo/{table_reference}/{date.today().strftime("%Y/%m/%d")}/{uuid.uuid4()}.parquet'
    
    # for df in dfs:
    #     date_max_df = df.iloc[0]['DATAOPERACAO']
    #     print(date_max_df)
    #     if date_max_df > new_last_date_time:
    #         new_last_date_time = date_max_df
    #     wr.s3.to_parquet(df = df, path = path_s3, index = False)
    
    # con.close()
        
    # if str(new_last_date_time) == str(last_date_time):
    #     new_last_date_time = datetime.now(brt)
    #     print(new_last_date_time)
    #     put_parameter(parameter_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
    #     return None
    # else:
    #     put_parameter(parameter_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
    #     return f's3://{bucket}/Crivo/{table_reference}/{date.today().strftime("%Y/%m/%d")}/'