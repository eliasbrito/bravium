# BIBLIOTECAS PADRÃO
import json
import logging
import os

# BIBLIOTECAS DE TERCEIROS
import boto3
import psycopg2
# BIBLIOTECAS PRÓPRIAS
import functions as func

from datetime import datetime, timedelta

# Basic logging configuration
logger = logging.getLogger()
logger.setLevel(logging.INFO)

#

DYNAMO_TABLE_NAME_CONFIG_INGESTION = os.environ["DYNAMO_TABLE_NAME_CONFIG_INGESTION"]
SCHEMA_EXTERNAL = os.environ["SCHEMA_EXTERNAL"]
SCHEMA_TARGET = os.environ["SCHEMA_TARGET"]
GLUE_DATABASE = os.environ["GLUE_DATABASE"]
IAM_ROLE = os.environ["IAM_ROLE"]
REGION_NAME = os.environ["REGION"]
REDSHIFT_SECRET_ARN = os.environ["REDSHIFT_SECRET_ARN"]
REDSHIFT_HOST = os.environ["REDSHIFT_HOST"]
CURATED_BUCKET_NAME = os.environ["CURATED_BUCKET_NAME"]



def camel_to_snake(name):
    result = []
    prev_char = ''
    for i, char in enumerate(name):
        # Se é maiúscula
        if char.isupper():
            # Se não for o primeiro caractere e:
            # 1. O anterior for minúsculo (ex: oM)
            # 2. Ou o anterior for maiúsculo e o próximo for minúsculo (ex: PVMes)
            if i > 0 and (
                prev_char.islower() or 
                (prev_char.isupper() and i + 1 < len(name) and name[i + 1].islower())
            ):
                result.append('_')
            result.append(char.lower())
        else:
            result.append(char)
        prev_char = char
    return ''.join(result)


def get_redshift_connection(dbname, user, password, host, port):
    
    return psycopg2.connect(
        dbname=dbname,
        user=user,
        password=password,
        host=host,
        port=port
    )

def lambda_handler(event, context):
    secret = func.get_secret(REGION_NAME, REDSHIFT_SECRET_ARN)
    secret = json.loads(secret)
    user_redshift = secret['username']
    password_redshift = secret['password']
    database_name = secret['database_name']
    port = secret['port']

    conn = get_redshift_connection(database_name, user_redshift, password_redshift, REDSHIFT_HOST, port)
    cursor = conn.cursor()

    dynamodb_client = boto3.client("dynamodb", region_name=REGION_NAME)
    
    # Scan all table
    items = func.scan_dynamodb_table(
        dynamodb_client, DYNAMO_TABLE_NAME_CONFIG_INGESTION
    )

    try:
        # Garante que o external schema está vinculado ao Glue
        sql_cmd_external = f"""
            CREATE EXTERNAL SCHEMA IF NOT EXISTS {SCHEMA_EXTERNAL}
            FROM DATA CATALOG
            DATABASE '{GLUE_DATABASE}'
            REGION '{REGION_NAME}'
            IAM_ROLE '{IAM_ROLE}'
            CREATE EXTERNAL DATABASE IF NOT EXISTS;
        """
        print(sql_cmd_external)
        cursor.execute(sql_cmd_external)
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Erro ao criar schema externo: {e}")
        cursor.close()
        conn.close()
        return

    

    for item in items:
        table_name = camel_to_snake(item['table_name'])
        print(f"Processando tabela: {table_name}")

        columns = item.get("column_updated", [])
        column_insert = columns[0].get('S') if len(columns) > 0 else None
        column_update = columns[1].get('S') if len(columns) > 1 else None
        db_name = item.get("database", "").upper()
        dtini = item.get("date_start")
        dtfim = item.get("date_end")
        extraction_type = item.get("extraction_type").upper()

        if db_name != "AMBEV":
            continue

        external_table = f"{SCHEMA_EXTERNAL}.{table_name}"
        target_table = f"{SCHEMA_TARGET}.{table_name}"
        
        if extraction_type == "FULL":     
            # Cria a tabela de destino (estrutura apenas)
            try:
                sql_cmd = f"""DROP TABLE IF EXISTS {target_table};"""
                cursor.execute(sql_cmd)
                conn.commit()
                sql_cmd = f"""
                        CREATE TABLE {target_table} AS 
                        SELECT * FROM {external_table} WHERE 1=0;
                """
                cursor.execute(sql_cmd)
                conn.commit()
                sql_cmd = f"""
                            COPY {target_table}
                            FROM 's3://{CURATED_BUCKET_NAME}/{GLUE_DATABASE}/{table_name}/'
                            IAM_ROLE '{IAM_ROLE}'
                            FORMAT AS PARQUET;
                """
                print(sql_cmd)
                cursor.execute(sql_cmd)
                conn.commit()
            except Exception as e:
                conn.rollback()
                if 'already exists' in str(e).lower():
                    print(f"Tabela já existe: {target_table}")
                else:
                    print(f"Erro ao criar tabela {target_table}: {e}")
                    continue
        else:
            #Criando a tabela
            try:
                sql_cmd = f"""
                        CREATE TABLE {target_table} AS 
                        SELECT * FROM {external_table} WHERE 1=0;
                """
                cursor.execute(sql_cmd)
                conn.commit()
            except Exception as e:
                conn.rollback()
                if 'already exists' in str(e).lower():
                    print(f"Tabela já existe: {target_table}")
                else:
                    print(f"Erro ao criar tabela {target_table}: {e}")
                    continue
            #remove colunas de particionamento
            try:
                sql_cmd = f"""
                                ALTER TABLE {target_table} DROP COLUMN {column_insert}_year;
                                ALTER TABLE {target_table} DROP COLUMN {column_insert}_month;
                                ALTER TABLE {target_table} DROP COLUMN {column_insert}_day;
                            """
                print(sql_cmd)
                cursor.execute(sql_cmd)
                conn.commit()
                    
            except Exception as e:
                conn.rollback()
                print(f"Erro ao remover colunas de partição da tabela {target_table}: {e}")
                continue
            # Deleta registros
            try:
                if column_update:
                    delete_query = f"""
                        DELETE FROM {target_table}
                        WHERE ({column_insert}::timestamp >= '{dtini}'
                        AND {column_insert}::timestamp <= '{dtfim}')
                        OR ({column_update}::timestamp >= '{dtini}'
                        AND {column_update}::timestamp <= '{dtfim}');
                    """
                else:
                    delete_query = f"""
                        DELETE FROM {target_table}
                        WHERE {column_insert}::timestamp >= '{dtini}'
                        AND {column_insert}::timestamp <= '{dtfim}';
                    """
                print(delete_query)
                cursor.execute(delete_query)
                conn.commit()
            except Exception as e:
                conn.rollback()
                print(f"Erro ao deletar da tabela {target_table}: {e}")
                continue
            # Insere registros da tabela externa
            try:
                insert_query = f"""
                            COPY {target_table}
                            FROM 's3://{CURATED_BUCKET_NAME}/{GLUE_DATABASE}/{table_name}/'
                            IAM_ROLE '{IAM_ROLE}'
                            FORMAT AS PARQUET;
                """
                # if column_update:
                #     insert_query = f"""
                #         INSERT INTO {target_table}
                #         SELECT * FROM {external_table}
                #         WHERE ({column_insert}::timestamp >= '{dtini}'
                #         AND {column_insert}::timestamp <= '{dtfim}')
                #         OR ({column_update}::timestamp >= '{dtini}'
                #         AND {column_update}::timestamp <= '{dtfim}');
                #     """
                # else:
                #     insert_query = f"""
                #         INSERT INTO {target_table}
                #         SELECT * FROM {external_table}
                #         WHERE {column_insert}::timestamp >= '{dtini}'
                #         AND {column_insert}::timestamp <= '{dtfim}';
                #     """
                # print(insert_query)
                cursor.execute(insert_query)
                conn.commit()
            except Exception as e:
                conn.rollback()
                print(f"Erro ao inserir na tabela {target_table}: {e}")
                continue
     
    # Fechando conexão e cursor após todas as operações
    cursor.close()
    conn.close()


