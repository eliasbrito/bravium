# BIBLIOTECAS PADRÃO
import os
import json
import logging
from datetime import date, datetime


# BIBLIOTECAS DE TERCEIROS
import pytz
import boto3
import pyodbc
import pandas as pd
import awswrangler as wr


# BIBLIOTECAS PRÓPRIAS
import functions_helps as func_help

DYNAMO_TABLE_NAME_CONFIG_INGESTION = os.environ["DYNAMO_TABLE_NAME_CONFIG_INGESTION"]

# Configurando o logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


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
        brt = pytz.timezone('America/Sao_Paulo')

        con = pyodbc.connect(**connection_parameters)
        
        # 1. Cria dicionário de tipos SQL Server + mapeamento Athena
        col_types_mssql, mssql_to_athena_dtype = func_help.create_dtype_from_mssql(connection_parameters, table_name)

        query = f"""
            SELECT *
            FROM {table_name} ORDER BY 1;
        """
        logger.info(f"Iniciando leitura de dados: {table_name} ")

        dfi = wr.sqlserver.read_sql_query(sql=query, con=con, chunksize=500000)

        for df in dfi:
            if not df.empty:
                
                # 2. Corrige binários e define schema pyarrow
                df_corrigido, dtype_dict = func_help.prepare_for_athena_parquet(df, col_types_mssql, mssql_to_athena_dtype)

                logger.info(f"Lendo {len(df_corrigido)} linhas.")

                # 3. Define path
                path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/{date.today().strftime('%Y/%m/%d')}"
                erro_path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/erro/{date.today().strftime('%Y/%m/%d')}"

                func_help.write_data_to_s3(df_corrigido, path, dtype_dict, erro_path)

        con.close()
        logger.info(f"Dados da tabela {table_name} lidos ")
        logger.info(f"Dados da tabela {table_name} escritos ")

        banco = source_name.lower()
        parts_table = table_name.split('.')
        tabela = parts_table[1]    
        exec_date_time = datetime.now(brt)
        execution_date_time = exec_date_time.strftime('%Y-%m-%d %H:%M:%S')
        dynamodb_client = boto3.client("dynamodb", region_name=region_name)
        
        if func_help.write_data_to_s3:
           func_help.update_item_dynamodb_processed(
                DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                    dynamodb_client,
                    tabela,
                    banco,
                    execution_date_time, 
                    execution_date_time, # <-- Tabela full é a data de execução para tudo.
                    "full",
                    path
                )
        else:
            func_help.update_item_dynamodb_processed(
                DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                    dynamodb_client,
                    tabela,
                    banco,
                    execution_date_time, 
                    execution_date_time, # <-- Tabela full é a data de execução para tudo.
                    "full",
                    erro_path
                )
                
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

def incremental_extraction(execution_date, last_date_time, connection_parameters, table_name, column_insert, column_update, raw_bucket_name, source_name, dtini, dtfim,region_name,chunk_size, extraction_period):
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
        
        brt = pytz.timezone('America/Sao_Paulo')
        new_last_date_time = datetime.strptime(last_date_time, '%Y-%m-%d %H:%M:%S')
        
        # Condicional para definir start_date
        if source_name == "AMBEV":
            # Data atual
            new_last_date_time = pd.to_datetime(execution_date)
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

        con = pyodbc.connect(**connection_parameters)

        # 1. Cria dicionário de tipos SQL Server + mapeamento Athena
        col_types_mssql, mssql_to_athena_dtype = func_help.create_dtype_from_mssql(connection_parameters, table_name)

        logger.info(f"Iniciando leitura de dados: {table_name}")

        exec_date_time = datetime.now(brt)
        execution_date_time = exec_date_time.strftime('%Y-%m-%d %H:%M:%S')

        is_empty = True

        dfi = wr.sqlserver.read_sql_query(sql=query, con=con, chunksize=500000)

        for df in dfi:
            if not df.empty:
                is_empty = False
      
                # 2. Corrige binários e define schema pyarrow
                df_corrigido, dtype_dict = func_help.prepare_for_athena_parquet(df, col_types_mssql, mssql_to_athena_dtype)

                # 3. Pega a data mais recente
                date_max_df = df_corrigido.iloc[0]['reference_date']
                if date_max_df > new_last_date_time:
                    new_last_date_time = date_max_df

                logger.info(f"Lendo {len(df_corrigido)} linhas.")

                # 4. Define path
                time_path = func_help.get_time_path()
                if extraction_period in ["24:00", "1D"]:
                    path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/{date.today().strftime('%Y/%m/%d')}"
                    erro_path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/erro/{date.today().strftime('%Y/%m/%d')}"
                else:
                    path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/{date.today().strftime('%Y/%m/%d')}/{time_path}"
                    erro_path = f"s3://{raw_bucket_name}/{source_name}/{table_name}/erro/{date.today().strftime('%Y/%m/%d')}/{time_path}"

                func_help.write_data_to_s3(df_corrigido, path, dtype_dict, erro_path)

        banco = source_name.lower()
        parts_table = table_name.split('.')
        tabela = parts_table[1]    
        dynamodb_client = boto3.client("dynamodb", region_name=region_name)

        new_last_date_time = new_last_date_time.strftime('%Y-%m-%d %H:%M:%S')

        print(f"formatando new_last_date_time {new_last_date_time} e execution_date_time {execution_date_time}") 

        if func_help.write_data_to_s3:
            func_help.update_item_dynamodb_processed(
                DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                    dynamodb_client,
                    tabela,
                    banco,
                    execution_date_time, 
                    new_last_date_time,
                    "incremental",
                    path
                )
        else:
            func_help.update_item_dynamodb_processed(
                DYNAMO_TABLE_NAME_CONFIG_INGESTION,
                    dynamodb_client,
                    tabela,
                    banco,
                    execution_date_time, 
                    new_last_date_time,
                    "incremental",
                    erro_path
                )

        # if source_name == "AMBEV" and (dtini is None or not dtini) and  (dtfim is None or not dtfim):
        #     # Calcular new_last_date_time (2 meses a partir da data corrente)
        #     new_last_date_time = current_date + pd.DateOffset(months=2)
        #     print(f"se NAO AMBEV e dtini e dtfim vazios e df NAO vazio entao dt atualizacao: {new_last_date_time}")
        #     func_help.update_item_dynamodb_processed(
        #         DYNAMO_TABLE_NAME_CONFIG_INGESTION,
        #             dynamodb_client,
        #             tabela,
        #             banco,
        #             execution_date_time, 
        #             new_last_date_time,
        #             "incremental",
        #             path
        #         )
        # elif source_name != "AMBEV" and (dtini is None or not dtini) and  (dtfim is None or not dtfim):
        #     if is_empty == True:
        #         new_last_date_time = datetime.now(brt)
        #         print(f"se NAO AMBEV e dtini e dtfim vazios e df vazio entao dt atualizacao: {new_last_date_time}")
        #         func_help.update_item_dynamodb_processed(
        #             DYNAMO_TABLE_NAME_CONFIG_INGESTION,
        #                 dynamodb_client,
        #                 tabela,
        #                 banco,
        #                 execution_date_time, 
        #                 new_last_date_time,
        #                 "incremental",
        #                 path
        #             )
        #     else:
        #         print(f"se NAO AMBEV e dtini e dtfim vazios e df NAO vazio entao dt atualizacao: {new_last_date_time}")
        #         func_help.update_item_dynamodb_processed(
        #             DYNAMO_TABLE_NAME_CONFIG_INGESTION,
        #                 dynamodb_client,
        #                 tabela,
        #                 banco,
        #                 execution_date_time, 
        #                 new_last_date_time,
        #                 "incremental",
        #                 path
        #             )
     

    except Exception as e:
        logger.error("Erro incremental extraction:", e)
        con.close()
        raise e


    result = {
        "status": "success",
        "message": f"Extração da tabela: {table_name} data {execution_date}"
    }

    return result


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
        extraction_period = input_step['extraction_period']

        print(f"secrets = {secret_name}, source= {source_name}, table_name = {table_name}, input_execution_date = {input_execution_date}, column_insert={column_insert}, column_update={column_update}, dtini={dtini}, dtfim={dtfim}, last_datetime = {last_date_time}, extraction_type = {extraction_type}")
        
        secret = func_help.get_secret(region, secret_name)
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
            result = incremental_extraction(input_execution_date,last_date_time,connection_parameters,table_name,column_insert, column_update,raw_bucket_name,source_name,dtini, dtfim, region_name,chunk_size, extraction_period)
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

