# BIBLIOTECAS PADRÃO
import os
import json
from datetime import date
import uuid
from datetime import datetime
import pytz


# BIBLIOTECAS DE TERCEIROS
import boto3
import pyodbc
import logging
import pandas as pd
import awswrangler as wr
from botocore.exceptions import ClientError

# BIBLIOTECAS PRÓPRIAS
import functions_helps as func_help

DYNAMO_TABLE_NAME_CONFIG_INGESTION = os.environ["DYNAMO_TABLE_NAME_CONFIG_INGESTION"]

# Configurando o logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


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

# def str_to_date(date_str):
#     """Função para trasformar uma data string para datetime no formato YYYY-MM-DD

#     Args:
#         date_str (string): Data no formato string

#     Returns:
#         <class 'datetime.datetime'>: Data no formato timestamp datetime
#     """
#     return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')




def full_load_extraction(connection_parameters, table_name, raw_bucket_name, source_name, region_name,  chunk_size):
    """Função dedicada a implementação da extração completa de dados históricos das tabelas do banco de dados
    mssql que são carregadas sempre na totalidade. Não há para essas tabelas campo de controle incremental.

    Args:
        connection_parameters (_type_): Dicionário com os parâmetros para conexão com o banco de dados
        table_name (string): Nome da tabela que deve ser extraída
        raw_bucket_name (string): URI do S3 e path onde o dado deve ser escrito depois de extraído
        source_name (string): Nome da área de negócio que o dado faz parte na Bravium
        dtype (_type_): Dicionário com mapeamento de coluna e tipagem que deve ser escrita

    Raises:
        e: Exeption é capiturada para log e encerramento da conexão com o banco e é levantada 
        novamente para sinalizar o erro até o stepfunctions

    Returns:
        _type_: Dicionário com informações de sucesso para o ECS e Stepfunctions poderem finalizar com sucesso
    """

    try:
        con = pyodbc.connect(**connection_parameters)

        dtype = func_help.create_dtype_from_mssql(connection_parameters, table_name)
        
        query = f"""
            SELECT *
            FROM {table_name} ORDER BY 1;
        """
        logger.info(f"Iniciando leitura de dados: {table_name} ")

        dfi = wr.sqlserver.read_sql_query(sql = query, con = con, chunksize=500000)
        for df in dfi:
            logger.info(f"Lendo {len(df)} linhas.")
            path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/{date.today().strftime('%Y/%m/%d')}/{uuid.uuid4()}.parquet"
            erro_path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/erro/{date.today().strftime('%Y/%m/%d')}/{uuid.uuid4()}.parquette"
            func_help.write_data_to_s3(df, path, dtype, erro_path)
            #wr.s3.to_parquet(df = df, path = path, index = False)

        con.close()
        logger.info(f"Dados da tabela {table_name} lidos ")
        logger.info(f"Dados da tabela {table_name} escritos ")

        banco = source_name.lower()
        parts_table = table_name.split('.')
        tabela = parts_table[1]    
        dynamodb_client = boto3.client("dynamodb", region_name=region_name)
        # func_help.update_item_dynamodb_processed(
        #     DYNAMO_TABLE_NAME_CONFIG_INGESTION,
        #         dynamodb_client,
        #         tabela,
        #         banco,
        #         pd.to_datetime(datetime.now()).strftime('%Y-%m-%d %H:%M:%S'), 
        #         pd.to_datetime(datetime.now()).strftime('%Y-%m-%d %H:%M:%S'),
        #         "full"
        #     )
                
    except Exception as e:
        logger.error("Erro full load extraction:", e)
        con.close()
        raise e


    result = {
        "status": "success",
        "message": f"Extração da tabela: {table_name} "
    }

    logger.info(result)

    return result

def incremental_extraction(extract_date, last_date_time, connection_parameters, table_name, column_insert, column_update, raw_bucket_name, source_name, dtini, dtfim,region_name,chunk_size):

#def incremental_extraction(extract_date, connection_parameters, table_name, column, raw_bucket_name, source_name, dtype, dtini, dtfim):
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
        
         # cria o dicionário dtype com os tipos de dados da tabela no banco para padronização do data lake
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
        if source_name == "AMBEV" and (dtini is None or not dtini) and  (dtfim is None or not dtfim):
            # Calcular new_last_date_time (2 meses a partir da data corrente)
            new_last_date_time = current_date + pd.DateOffset(months=2)
        elif source_name != "AMBEV" and (dtini is None or not dtini) and  (dtfim is None or not dtfim):
            if is_empty == True:
                new_last_date_time = datetime.now(brt)
                print(f"se NAO AMBEV e dtini e dtfim vazios e df_insert vazio entao dt atualizacao: {new_last_date_time}")
                # Updated DynamoDB table
                # func_help.update_item_dynamodb_processed(
                #     DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                #         dynamodb_client,
                #         tabela,
                #         banco,
                #         new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'), 
                #         new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),"incremental","no"
                #     )
            else:
                print(f"se NAO AMBEV e dtini e dtfim vazios e df_insert NAO vazio entao dt atualizacao: {new_last_date_time}")
                # func_help.update_item_dynamodb_processed(
                #     DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                #         dynamodb_client,
                #         tabela,
                #         banco,
                #         last_date_time.strftime('%Y-%m-%d %H:%M:%S'), 
                #         new_last_date_time.strftime('%Y-%m-%d %H:%M:%S'),"incremental","no"
                #     )
     

    except Exception as e:
        logger.error("Erro incremental extraction:", e)
        con.close()
        raise e


    result = {
        "status": "success",
        "message": f"Extração da tabela: {table_name} data {extract_date}"
    }

    return result

def create_dtype_from_mssql(connection_parameters, table_name):

    logger.info(f"Tipagem de dados. Info: {table_name}")

    con = pyodbc.connect(**connection_parameters)
    try:
        parts = table_name.split('.')

        # A primeira parte é o esquema (sch) e a segunda é a tabela (tbl)
        sch = parts[0]  
        tbl = parts[1]  

        query_schema = f"""
            SELECT COLUMN_NAME, DATA_TYPE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_NAME = '{tbl}'
            AND TABLE_SCHEMA = '{sch}';
                        """

        mssql_to_athena_dtype = {
            # Tipos Numéricos
            'smallint': 'smallint',              # Inteiro pequeno (2 bytes)
            'int': 'int',                    # Inteiro (4 bytes)
            'bigint': 'bigint',                  # Inteiro grande (8 bytes)
            'real': 'real',                     # Ponto flutuante de precisão simples
            'float': 'float',        # Ponto flutuante de precisão dupla
            'numeric': 'decimal',                # Números decimais com precisão arbitrária
            'decimal': 'decimal',                # Decimais
    
            # Tipos de Texto
            'nvarchar': 'string',       # Varchar
            'varchar': 'string',                 # Varchar
            'text': 'string',                    # Texto
            'char': 'char',                 # Char fixo

            # Tipos de Data/Hora
            #'date': 'date',                      # Data (sem hora)
            'date': 'timestamp', #coloquei esse mapeamento, pois date estava dando erro. Tenho que testar com esse tipo para ver se para o erro
            'time': 'time',                      # Hora (sem data)
            'datetime': 'timestamp',            # Data e hora (precisão de milissegundos)
            'smalldatetime': 'timestamp',  # Data e hora com precisão de minutos (sem frações de segundo)
            'datetime2': 'timestamp' ,  # Data e hora com precisão ajustável
            'int96': 'timestamp',
    
            # Tipos Booleanos
            'bit': 'boolean',                # Booleano

            # Tipos de Dados JSON
            'json': 'string',                      # JSON
        }

        df_schema = wr.sqlserver.read_sql_query(sql = query_schema, con = con)
  
        con.close()
  
    except Exception as e:
        logger.error("Erro creating dtype:", e)
        con.close()
        raise e

    df_dict = df_schema.to_dict(orient='records')

    logger.info(f"Schema original. Info: {df_dict}")

    # Criar o dicionário dtype a partir do schema do banco de dados
    dtype = {row['COLUMN_NAME']: mssql_to_athena_dtype.get(row['DATA_TYPE'], 'string') for index, row in df_schema.iterrows()}

    # Exibir o dtype detectado para verificação
    logger.info(f"Schema pos tipagem. Info: {dtype}")
 
    return dtype

def main():
    
    region_name = os.environ['REGION']
    DYNAMO_TABLE_NAME_CONFIG_INGESTION = os.environ["DYNAMO_TABLE_NAME_CONFIG_INGESTION"]
    task_token = os.environ.get('TASK_TOKEN_ENV_VARIABLE')    
    region = os.environ['REGION']
    raw_bucket_name = os.environ['RAW_BUCKET_NAME']
    


    try:
        step_functions = boto3.client('stepfunctions')
        input_step = json.loads(os.environ.get('INPUT'))
        
        secret_name =  input_step['secrets_value_name'] # os.environ['SECRET_NAME']
        source_name = input_step['database'].upper() #os.environ['SOURCE_NAME'].upper()

        table_name = input_step['owner'] + "." + input_step['table_name'] 
        input_execution_date = input_step['last_execution_date']
        columns = input_step["column_updated"]
        column_insert = None
        column_update = None
        if len(columns) > 0:
            column_insert = columns[0]
        if len(columns) > 1:
            column_update = columns[1]
        dtini = input_step['date_start']
        dtfim = input_step['date_end']
        last_date_time = input_step['last_extraction_date']
        extraction_type = input_step['extraction_type']
        chunk_size =  input_step['chunk_size']

        print(f"secrets = {secret_name}, source= {source_name}, table_name = {table_name}, input_execution_date = {input_execution_date}, column_insert={column_insert}, column_update={column_update}, dtini={dtini}, dtfim={dtfim}, last_datetime = {last_date_time}, extraction_type = {extraction_type}")
        
        secret = get_secret(region, secret_name)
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

        if not input_execution_date:
            input_execution_date = datetime.now() 

        print(f"=================== {input_execution_date} ===================")
        print(f"=================== {type(input_execution_date)} ===================")
        #result = incremental_extraction(input_extract_date, connection_parameters, table_name, column, raw_bucket_name, source_name, dtype, dtini, dtfim)
        if extraction_type == "incremental":
            result = incremental_extraction(input_execution_date,last_date_time,connection_parameters,table_name,column_insert, column_update,raw_bucket_name,source_name,dtini, dtfim, region_name,chunk_size)
        else:
            result = full_load_extraction(connection_parameters,table_name,raw_bucket_name,source_name,region_name, chunk_size)
       
        result = {
            "status": "success",
            "message": f"Extração completa da tabela: {table_name}" #{table_name}
        }

        # Retorna o resultado de sucesso para o stepfunctions
        step_functions.send_task_success(
            taskToken = task_token,
            output =json.dumps(result)
        )

    except Exception as e:
        print(e)
        logger.error("Error job execution:", e)

        # Retorna o resultado de falha para o stepfunctions
        step_functions.send_task_failure(
            taskToken=task_token,
            error="Error",
            cause=str(e)
        )


if __name__ == "__main__":
    main()

