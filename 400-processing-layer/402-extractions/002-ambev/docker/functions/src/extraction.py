# BIBLIOTECAS PADRÃO
import os
import json
from datetime import date
import uuid
from datetime import datetime

# BIBLIOTECAS DE TERCEIROS
import boto3
import pyodbc
import logging
import pandas as pd
import awswrangler as wr
from botocore.exceptions import ClientError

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

def str_to_date(date_str):
    """Função para trasformar uma data string para datetime no formato YYYY-MM-DD

    Args:
        date_str (string): Data no formato string

    Returns:
        <class 'datetime.datetime'>: Data no formato timestamp datetime
    """
    return datetime.strptime(date_str, '%Y-%m-%d')

# Acho que vou remover essa função
def read_data_from_mssql(con, query):
    """Função para leitura de dados do banco de dados postgres com awswrangler 
    e pandas para casos de erros na tentativa de leitura de alguns tipos de dados

    Args:
        con (_type_): conexão com o banco de dados feito com pg8000
        query (string): Query no formato string para leitura de dados do banco

    Returns:
        _type_: Data frame com os dados lidos do banco de dados
    """
    try:
        df = wr.sqlserver.read_sql_query(sql = query, con = con)
    except Exception as e:
        logger.warning("Erro leitura wrangler tentando ler com pandas:", e)
        df = pd.read_sql(query, con=con)

    return df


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

        df = df.astype(str)
        wr.s3.to_parquet(
            df=df,
            path=erro_path,
            mode='append',
            dataset=True
        )


def full_load_extraction(connection_parameters, table_name, raw_bucket_name, source_name):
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

        query = f"""
            SELECT *
            FROM {table_name} ORDER BY 1;
        """
        logger.info(f"Iniciando leitura de dados: {table_name} ")

        dfi = wr.sqlserver.read_sql_query(sql = query, con = con, chunksize=60000)
        for df in dfi:
            logger.info(f"Lendo {len(df)} linhas.")
            path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/{date.today().strftime('%Y/%m/%d')}/{uuid.uuid4()}.parquet"
            erro_path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/erro/{date.today().strftime('%Y/%m/%d')}/{uuid.uuid4()}.parquette"
            wr.s3.to_parquet(df = df, path = path, index = False)

        con.close()
        logger.info(f"Dados da tabela {table_name} lidos ")
        logger.info(f"Dados da tabela {table_name} escritos ")
                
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

def incremental_extraction(extract_date, connection_parameters, table_name, column, raw_bucket_name, source_name, dtini, dtfim):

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
        #instruções abaixo são para garantir que se algum dia não seja executado, ele acrescente estes dias além dos 2 meses padrão de busca
        # Data atual
        last_date_time = pd.to_datetime(extract_date)
        current_date = pd.to_datetime(datetime.now())

        # Calcular a data 2 meses antes da data atual
        two_months_ago = current_date - pd.DateOffset(months=2)

        # Calcular a diferença em dias entre a última execução e a data atual
        days_diff = (current_date - last_date_time).days

        # Calcular a data de início da consulta
        start_date = two_months_ago - pd.Timedelta(days=days_diff)


        if (dtini is None or not dtini) and  (dtfim is None or not dtfim):
                query = f"""
                    SELECT *
                    FROM {table_name}
                    WHERE 
                        CONVERT(DATETIME, {column}) > CONVERT(DATETIME,  '{start_date.strftime('%Y-%m-%d %H:%M:%S')}.000', 120) 
                    AND CONVERT(DATETIME, {column}) <= CONVERT(DATETIME, '{current_date.strftime('%Y-%m-%d %H:%M:%S')}.000', 120) 
                    ORDER BY {column} DESC;
                """
        elif (dtini is not None and dtini != "") and  (dtfim is None or not dtfim):
                query = f"""
                    SELECT *
                    FROM {table_name}
                    WHERE 
                        CONVERT(DATETIME, {column}) > CONVERT(DATETIME, '{dtini}', 120) 
                    AND CONVERT(DATETIME, {column}) <= GETDATE()
                    ORDER BY {column} DESC;
                """
        elif dtini is not None and dtini != "" and dtfim is not None and dtfim != "":
                query = f"""
                    SELECT *
                    FROM {table_name}
                    WHERE 
                        CONVERT(DATETIME, {column}) > CONVERT(DATETIME, '{dtini}', 120) 
                    AND CONVERT(DATETIME, {column}) <= CONVERT(DATETIME, '{dtfim}', 120)
                    ORDER BY {column} DESC;
                """
        print(query)
     
        con = pyodbc.connect(**connection_parameters)
        logger.info(f"Iniciando leitura de dados: {table_name} ")

        dfi = wr.sqlserver.read_sql_query(sql = query, con = con, chunksize=60000)
        for df in dfi:
            logger.info(f"Lendo {len(df)} linhas.")
            path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/{date.today().strftime('%Y/%m/%d')}/{uuid.uuid4()}.parquet"
            erro_path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/erro/{date.today().strftime('%Y/%m/%d')}/{uuid.uuid4()}.parquette"
            #write_data_to_s3(df, path, dtype, erro_path)
            wr.s3.to_parquet(df = df, path = path, index = False)
        
        logger.info(f"Dados lidos data: {extract_date.year}/{extract_date.month}/{extract_date.day}")

        logger.info(f"Dados escritos data: {extract_date.year}/{extract_date.month}/{extract_date.day}")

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
    # Load variables values from dynamo / step functions
    # database = event['database']
    # table = event['table_name']
    # owner = event['owner']
    # table_reference = owner + '.' + table
    # columns = event["column_updated"]
    # column_insert = columns[0]
    # #column_update = columns[1]

    # last_date_time_insert = event['last_extraction_date_insert']
    # last_date_time_update = event['last_extraction_date_update'] 
    
    try:
        step_functions = boto3.client('stepfunctions')
        print(step_functions)
        teste = os.environ.get('INPUT')
        print(f"nosso teste {teste}")

        input_step = json.loads(os.environ.get('INPUT'))
  
        task_token = os.environ.get('TASK_TOKEN_ENV_VARIABLE')
        print(task_token)
        region = os.environ['REGION']
        secret_name = os.environ['SECRET_NAME']
        raw_bucket_name = os.environ['RAW_BUCKET_NAME']
        source_name = os.environ['SOURCE_NAME'].upper()


        
        table_name = input_step['owner'] + "." + input_step['table_name'] #"selfservice.FatoPDVMes" # input_step['table_info']['name']
        input_extract_date = pd.to_datetime(datetime.now()) #"2025-03-18" #input_step['extract_date']
        column = input_step['column_updated'][0] # "insert_date" #input_step['table_info']['update_column_name']
        dtini = input_step['date_start']
        dtfim = input_step['date_end']
        extraction_type = input_step['extraction_type']
        #full_load = "" # input_step['full_load']

        # if type(full_load) != bool:
        #     if full_load == "true" or full_load == "True":
        #         full_load = True
        #     else:
        #         full_load = False

        secret = get_secret(region, secret_name)
        secret = json.loads(secret)

        connection_parameters = {
            "host": secret['host'],
            "database": secret['dbname'],
            "user": secret['username'],
            "password": secret['password'],
            "port": secret['port'],
            "driver": "ODBC Driver 18 for SQL Server"  
        }

        # cria o dicionário dtype com os tipos de dados da tabela no banco para padronização do data lake
        dtype = create_dtype_from_mssql(connection_parameters, table_name)

        # Passa a data de extracao para o time datetime
        # if input_extract_date:
        #     input_extract_date = str_to_date(input_extract_date) 

        # Carga completa desde a data definida ou se não for definida, desde 2013-04-10 como definido junto ao 
        # if full_load:
        #     result = full_load_extraction(connection_parameters,table_name, raw_bucket_name, source_name,dtype)

        # # Carga incremental pois existe uma coluna de data que consegue informar os registros que sofreram alterações no banco
        #elif column != '':

        if not input_extract_date:
            input_extract_date = datetime.now() 

        print(f"=================== {input_extract_date} ===================")
        print(f"=================== {type(input_extract_date)} ===================")
        #result = incremental_extraction(input_extract_date, connection_parameters, table_name, column, raw_bucket_name, source_name, dtype, dtini, dtfim)
        if extraction_type == "incremental":
            result = incremental_extraction(input_extract_date, connection_parameters, table_name, column, raw_bucket_name, source_name, dtini, dtfim)
        else:
            result = full_load_extraction(connection_parameters,table_name,raw_bucket_name,source_name)
        # # Carga completa pois ou a tabela é muito pequena ou não possui coluna de data para extração incremental
        # else:
        #     result = full_load_without_date_extraction(connection_parameters, table_name, raw_bucket_name, source_name, owner_name, context_name, dtype)

        result = {
            "status": "success",
            "message": f"Extração completa da tabela: {table_name}" #{table_name}
        }

        # Retorna o resultado de sucesso para o stepfunctions
        # step_functions.send_task_success(
        #     taskToken = task_token,
        #     output =json.dumps(result)
        # )

    except Exception as e:
        print(e)
        logger.error("Error job execution:", e)

        # Retorna o resultado de falha para o stepfunctions
        # step_functions.send_task_failure(
        #     taskToken=task_token,
        #     error="Error",
        #     cause=str(e)
        # )


if __name__ == "__main__":
    main()

