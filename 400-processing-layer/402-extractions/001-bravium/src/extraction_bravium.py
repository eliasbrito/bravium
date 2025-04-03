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

#secret_name = os.environ['SECRET_SQL_ID']
region_name = os.environ['REGION']
raw_bucket_name = os.environ['INGESTION_BUCKET_NAME']
brt = pytz.timezone('America/Sao_Paulo')
DYNAMO_TABLE_NAME_CONFIG_INGESTION = os.environ["DYNAMO_TABLE_NAME_CONFIG_INGESTION"]

# Basic logging configuration
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Get secrets parameters values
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

def incremental_extraction(extract_date, last_date_time, connection_parameters, table_name, column_insert, column_update, raw_bucket_name, source_name, dtini, dtfim,region_name,chunk_size):

    """Função dedicada a implementação da extração incremental dos dados da mssql da Amveb 
    baseado na coluna de data de criação do registro na tabela de origem

    Args:
        extract_date (<class 'datetime.datetime'>): Datetime da data que devem ser extraídos os dados
        connection_parameters (_type_): Dicionário com os parâmetros para conexão com o banco de dados
        table_name (string): Nome da tabela que deve ser extraída
        update_column_name (string): Nome da coluna que possui a informação de data de atualização do registro no banco
        raw_bucket_name (string): URI do S3 e path onde o dado deve ser escrito depois de extraído
        source_name (string): Nome da área de negócio que o dado faz parte no 
        dtype (_type_): Dicionário com mapeamento de coluna e tipagem que deve ser escrita

    Raises:
        e: Exeption é capiturada para log e encerramento da conexão com o banco e é levantada 
        novamente para sinalizar o erro até o stepfunctions

    Returns:
        _type_: Dicionário com informações de sucesso para o ECS e Stepfunctions poderem finalizar com sucesso
    """
    try:
        """
          Esta instrução existe para deixar de forma genéria a execução tanto de Ambev quanto de Bravium. 
          Quando a extração é Ambev e não full a extração deve trazer os dois últimos meses. 
          Já a Bravium precisa trazer desde a última execução (last_inserted_date ou last_updated_date), o que deve ocorrer a cada 30 minutos
        """
        print("entrou na incremental")
        brt = pytz.timezone('America/Sao_Paulo')
        # Condicional para definir start_date
        if source_name == "AMBEV":
            # Data atual
            new_last_date_time = pd.to_datetime(extract_date)
            current_date = pd.to_datetime(datetime.now())

            # Calcular a data 2 meses antes da data atual
            two_months_ago = current_date - pd.DateOffset(months=2)

            # Calcular a diferença em dias entre a última execução e a data atual
            days_diff = (current_date - new_last_date_time).days

            # Calcular a data de início da consulta
            start_date = two_months_ago - pd.Timedelta(days=days_diff)

            # Garantir que start_date seja uma string no formato 'YYYY-MM-DD HH:MM:SS'
            start_date = start_date.strftime('%Y-%m-%d %H:%M:%S')

            # Formatar current_date também para ser usada na query
            current_date_str = current_date.strftime('%Y-%m-%d %H:%M:%S')

        else:
            # Converte o last_date_time (string) para um objeto datetime
            sd = datetime.strptime(last_date_time, '%Y-%m-%d %H:%M:%S')
            
            # Formata como string no formato desejado
            start_date = sd.strftime('%Y-%m-%d %H:%M:%S')

            # Calcular e formatar current_date
            current_date = datetime.now()
            current_date_str = current_date.strftime('%Y-%m-%d %H:%M:%S')

        # queries para tabelas que possuem coluna de inserção de dados
        if (dtini is None or not dtini) and  (dtfim is None or not dtfim):
            # Verificar se column_update existe e montar a query dinamicamente
            if column_update:  # Se column_update tem valor, então pode ser usada na WHERE e ORDER BY
                query = f"""
                    SELECT *,
                           COALESCE(CONVERT(DATETIME, {column_update}), CONVERT(DATETIME, {column_insert})) AS reference_date
                    FROM {table_name}
                    WHERE 
                        (CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME,'{start_date}.000', 120)
                        AND CONVERT(DATETIME, {column_insert}) <= CONVERT(DATETIME, '{current_date_str}.000', 120))
                    OR 
                        (CONVERT(DATETIME, {column_update}) > CONVERT(DATETIME,'{start_date}.000', 120)
                        AND CONVERT(DATETIME, {column_update}) <= CONVERT(DATETIME, '{current_date_str}.000', 120))
                    ORDER BY 
                        reference_date DESC;
                """
            else:
                # Montando a query apenas com a coluna de inserção, caso column_update seja vazio ou None
                query = f"""
                    SELECT *,
                           CONVERT(DATETIME, {column_insert}) AS reference_date
                    FROM {table_name}
                    WHERE 
                        CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME,'{start_date}.000', 120)
                        AND CONVERT(DATETIME, {column_insert}) <= CONVERT(DATETIME, '{current_date_str}.000', 120)
                    ORDER BY reference_date DESC;
                """
        elif (dtini is not None and dtini != "") and  (dtfim is None or not dtfim):
            # Verificar se column_update existe e montar a query dinamicamente
            if column_update:  # Se column_update tem valor, então pode ser usada na WHERE e ORDER BY
                query = f"""
                    SELECT *,
                           COALESCE(CONVERT(DATETIME, {column_update}), CONVERT(DATETIME, {column_insert})) AS reference_date
                    FROM {table_name}
                    WHERE 
                        (CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME,  '{dtini}.000', 120) 
                        AND CONVERT(DATETIME, {column_insert}) <=  CONVERT(DATETIME, '{current_date_str}.000', 120))
                    OR 
                        (CONVERT(DATETIME, {column_update}) > CONVERT(DATETIME, '{dtini}.000', 120) 
                        AND CONVERT(DATETIME, {column_update}) <= CONVERT(DATETIME, '{current_date_str}.000', 120))
                    ORDER BY 
                        reference_date DESC;
                """
            else:
                # Montando a query apenas com a coluna de inserção, caso column_update seja vazio ou None
                query = f"""
                    SELECT *,
                           CONVERT(DATETIME, {column_insert}) AS reference_date
                    FROM {table_name}
                    WHERE 
                        CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME, '{dtini}.000', 120) 
                        AND CONVERT(DATETIME, {column_insert}) <=  CONVERT(DATETIME, '{current_date_str}.000', 120)
                    ORDER BY reference_date DESC;
                """
        elif dtini is not None and dtini != "" and dtfim is not None and dtfim != "":
            # Verificar se column_update existe e montar a query dinamicamente
            if column_update:  # Se column_update tem valor, então pode ser usada na WHERE e ORDER BY
                query = f"""
                    SELECT *,
                           COALESCE(CONVERT(DATETIME, {column_update}), CONVERT(DATETIME, {column_insert})) AS reference_date
                    FROM {table_name}
                    WHERE 
                        (CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME,  '{dtini}.000', 120) 
                        AND CONVERT(DATETIME, {column_insert}) <= CONVERT(DATETIME, '{dtfim}.000', 120))
                    OR 
                        (CONVERT(DATETIME, {column_update}) > CONVERT(DATETIME, '{dtini}.000', 120) 
                        AND CONVERT(DATETIME, {column_update}) <= CONVERT(DATETIME, '{dtfim}.000', 120))
                    ORDER BY 
                        reference_date DESC;
                """
            else:
                # Montando a query apenas com a coluna de inserção, caso column_update seja vazio ou None
                query = f"""
                    SELECT *,
                           CONVERT(DATETIME, {column_insert}) AS reference_date
                    FROM {table_name}
                    WHERE 
                        CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME, '{dtini}.000', 120) 
                        AND CONVERT(DATETIME, {column_insert}) <= CONVERT(DATETIME, '{dtfim}.000', 120)
                    ORDER BY reference_date DESC;
                """

        print(query)

        con = pyodbc.connect(**connection_parameters)

        dtype = func_help.create_dtype_from_mssql(connection_parameters, table_name)
        
        logger.info(f"Iniciando leitura de dados: {table_name} ")
        
        new_last_date_time = pd.Timestamp(last_date_time)
        
        is_empty = True
        
        dfi = wr.sqlserver.read_sql_query(sql = query, con = con, chunksize=500000)
        for df in dfi:
            if not df.empty:
                is_empty = False
                date_max_df = df.iloc[0]['reference_date']
                if date_max_df > new_last_date_time:
                    new_last_date_time = date_max_df
                logger.info(f"Lendo {len(df)} linhas.")
                path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/{date.today().strftime('%Y/%m/%d')}/{uuid.uuid4()}.parquet"
                erro_path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/erro/{date.today().strftime('%Y/%m/%d')}/{uuid.uuid4()}.parquette"
                func_help.write_data_to_s3(df, path, dtype, erro_path)
                #wr.s3.to_parquet(df = df, path = path, index = False)
        
        banco = source_name.lower()
        parts_table = table_name.split('.')
        tabela = parts_table[1]    
        dynamodb_client = boto3.client("dynamodb", region_name=region_name)
        # if source_name == "AMBEV" and (dtini is None or not dtini) and  (dtfim is None or not dtfim):
        #     # Calcular new_last_date_time (2 meses a partir da data corrente)
        #     new_last_date_time = current_date + pd.DateOffset(months=2)
        # elif source_name != "AMBEV" and (dtini is None or not dtini) and  (dtfim is None or not dtfim):
        #     if is_empty == True:
        #         new_last_date_time = datetime.now(brt)
        #         print(f"se NAO AMBEV e dtini e dtfim vazios e df_insert vazio entao dt atualizacao: {new_last_date_time}")
        #         # Updated DynamoDB table
        #         func_help.update_item_dynamodb_processed(
        #             DYNAMO_TABLE_NAME_CONFIG_INGESTION,
        #                 dynamodb_client,
        #                 tabela,
        #                 banco,
        #                 new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'), 
        #                 new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),"incremental"
        #             )
        #     else:
        #         print(f"se NAO AMBEV e dtini e dtfim vazios e df_insert NAO vazio entao dt atualizacao: {new_last_date_time}")
        #         func_help.update_item_dynamodb_processed(
        #             DYNAMO_TABLE_NAME_CONFIG_INGESTION,
        #                 dynamodb_client,
        #                 tabela,
        #                 banco,
        #                 last_date_time.strftime('%Y-%m-%d %H:%M:%S'), 
        #                 new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),"incremental"
        #             )
     

    except Exception as e:
        logger.error("Erro incremental extraction:", e)
        con.close()
        raise e


    result = {
        "status": "success",
        "message": f"Extração da tabela: {table_name} data {extract_date}"
    }

    return result

# def query_inserted_rows(last_date_time, column_insert, table, dtini, dtfim):
#     if (dtini is None or not dtini) and  (dtfim is None or not dtfim):
#         query = f"""
#             SELECT *
#             FROM {table}
#             WHERE 
#                 CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME, '{last_date_time}', 120) 
#             AND CONVERT(DATETIME, {column_insert}) <= GETDATE()
#             ORDER BY {column_insert} DESC;
#         """
#     elif (dtini is not None and dtini != "") and  (dtfim is None or not dtfim):
#         query = f"""
#             SELECT *
#             FROM {table}
#             WHERE 
#                 CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME, '{dtini}', 120) 
#             AND CONVERT(DATETIME, {column_insert}) <= GETDATE()
#             ORDER BY {column_insert} DESC;
#         """
#     elif dtini is not None and dtini != "" and dtfim is not None and dtfim != "":
#         query = f"""
#             SELECT *
#             FROM {table}
#             WHERE 
#                 CONVERT(DATETIME, {column_insert}) > CONVERT(DATETIME, '{dtini}', 120) 
#             AND CONVERT(DATETIME, {column_insert}) <= CONVERT(DATETIME, '{dtfim}', 120)
#             ORDER BY {column_insert} DESC;
#         """
#     return query

# def query_updated_rows(last_date_time, column_update, table, dtini, dtfim):
#     if (dtini is None or not dtini) and  (dtfim is None or not dtfim):
#         query = f"""
#             SELECT *
#             FROM {table}
#             WHERE 
#                 CONVERT(DATETIME, {column_update}) > CONVERT(DATETIME, '{last_date_time}', 120)
#             AND CONVERT(DATETIME, {column_update}) <= GETDATE()
#             ORDER BY {column_update} DESC;
#         """
#     elif (dtini is not None and dtini != "") and  (dtfim is None or not dtfim):
#         query = f"""
#             SELECT *
#             FROM {table}
#             WHERE 
#                 CONVERT(DATETIME, {column_update}) > CONVERT(DATETIME, '{dtini}', 120)
#             AND CONVERT(DATETIME, {column_update}) <= GETDATE()
#             ORDER BY {column_update} DESC;
#         """
#     elif dtini is not None and dtini != "" and dtfim is not None and dtfim != "":
#         query = f"""
#             SELECT *
#             FROM {table}
#             WHERE 
#                 CONVERT(DATETIME, {column_update}) > CONVERT(DATETIME, '{dtini}', 120)
#             AND CONVERT(DATETIME, {column_update}) <= CONVERT(DATETIME, '{dtfim}', 120)
#             ORDER BY {column_update} DESC;
#         """
#     return query

def lambda_handler(event, context):
    # Load variables values from dynamo / step functions
    secret_name =  event['secrets_value_name'] # os.environ['SECRET_NAME']
    source_name = event['database'].upper() #os.environ['SOURCE_NAME'].upper()

    input_execution_date = event['last_execution_date']
    table_name = event['owner'] + "." + event['table_name'] 
    #database = event['database']
    table = event['table_name']
    owner = event['owner']
    table_reference = owner + '.' + table
    columns = event["column_updated"]
    if len(columns) > 0:
        column_insert = columns[0]
    if len(columns) > 1:
        column_update = columns[1]
    dtini = event['date_start']
    dtfim = event['date_end']
    print(f"dtini={dtini}, dtfim={dtfim}")
    last_date_time = event['last_extraction_date']
    extraction_type = event['extraction_type']
    chunk_size =  event['chunk_size']
    try:
        # get secrets
        secret = get_secret(region_name, secret_name)
        secret = json.loads(secret)
        
        connection_parameters = {
            "host": secret['host'],
            "database": secret['dbname'],
            "user": secret['username'],
            "password": secret['password'],
            "port": secret['port'],
            "driver": "ODBC Driver 18 for SQL Server",
            "encrypt": "no",
            "TrustServerCertificate":"yes"  
        }


   # con_string = f"driver=ODBC Driver 18 for SQL Server; server={secret['host']},{secret['port']}; database={secret['dbname']}; uid={secret['username']};pwd={secret['password']};encrypt=no;TrustServerCertificate=yes;"
    
   # con = pyodbc.connect(con_string)
    
    # query_inserted = query_inserted_rows(last_date_time_insert,column_insert, table_reference,dtini,dtfim)
    # print(f"query_insert: {query_inserted}")
    # query_updated = query_updated_rows(last_date_time_update, column_update, table_reference,dtini,dtfim)
    # print(f"query updated: {query_updated}")

    #df_insert = wr.sqlserver.read_sql_query(sql = query_inserted, con = con)
    #df_update = wr.sqlserver.read_sql_query(sql = query_updated, con = con)

    #print(df_update.head(50))

    #df = pd.concat([df_insert, df_update], ignore_index=True)
    
    #con.close()
    
   #path_s3 = f's3://{bucket}/Bravium/{table_reference}/{date.today().strftime("%Y/%m/%d")}/{uuid.uuid4()}.parquet'
    
    # dynamodb_client = boto3.client("dynamodb", region_name=region_name)
  
    # if (dtini is None or not dtini) and  (dtfim is None or not dtfim):
    #     if df_insert.empty:
    #         new_last_date_time = datetime.now(brt)
    #         print(f"se dtini e dtfim vazios e df_insert vazio entao dt atualizacao: {new_last_date_time}")
    #         # Updated DynamoDB table
    #         func_help.update_item_dynamodb_processed(
    #             DYNAMO_TABLE_NAME_CONFIG_INGESTION,
    #                 dynamodb_client,
    #                 table,
    #                 database,
    #                 new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),
    #                 "I"
    #             )
    #         #put_parameter(parameter_dt_insert_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
    #     else:
    #         new_last_date_time = df_insert.iloc[0][column_insert]
    #         print(f"se dtini e dtfim vazios e df_insert NAO vazio entao dt atualizacao: {new_last_date_time}")
    #         func_help.update_item_dynamodb_processed(
    #             DYNAMO_TABLE_NAME_CONFIG_INGESTION,
    #                 dynamodb_client,
    #                 table,
    #                 database,
    #                 new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),
    #                 "I"
    #             )
    #         #put_parameter(parameter_dt_insert_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
        
    #     if df_update.empty:
    #         new_last_date_time = datetime.now(brt)
    #         print(f"se dtini e dtfim vazios e df_update vazio entao dt atualizacao: {new_last_date_time}")
    #         func_help.update_item_dynamodb_processed(
    #             DYNAMO_TABLE_NAME_CONFIG_INGESTION,
    #                 dynamodb_client,
    #                 table,
    #                 database,
    #                 new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),
    #                 "U"
    #             )
    #         #put_parameter(parameter_dt_update_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
    #     else:
    #         new_last_date_time = df_update.iloc[0][column_update]
    #         print(f"se dtini e dtfim vazios e df_update NAO vazio entao dt atualizacao: {new_last_date_time}")
    #         func_help.update_item_dynamodb_processed(
    #             DYNAMO_TABLE_NAME_CONFIG_INGESTION,
    #                 dynamodb_client,
    #                 table,
    #                 database,
    #                 new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),
    #                 "U"
    #             )            
    #         #put_parameter(parameter_dt_update_name, new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'))
    
    # if df.empty:
    #     return None
    # else:
    #     wr.s3.to_parquet(df = df, path = path_s3, index = False)
    #     return path_s3
    #result = incremental_extraction(input_extract_date, connection_parameters, table_name, column, raw_bucket_name, source_name, dtype, dtini, dtfim)
        if not input_execution_date:
            input_execution_date = datetime.now() 
    
        if extraction_type == "incremental":
            result = incremental_extraction(input_execution_date,last_date_time,connection_parameters,table_name,column_insert, column_update,raw_bucket_name,source_name,dtini, dtfim, region_name,chunk_size)
        
        result = {
            "status": "success",
            "message": f"Extração completa da tabela: {table_name}" #{table_name}
        }

    except Exception as e:
        print(e)
        logger.error("Error job execution:", e)

