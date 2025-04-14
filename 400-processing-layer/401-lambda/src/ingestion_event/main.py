# BIBLIOTECAS PADRÃO
import logging
import os
# A layer do wrangler foi colocada aqui apenas para termos a biblioteca pytz
import pytz

# BIBLIOTECAS DE TERCEIROS
import boto3

# BIBLIOTECAS PRÓPRIAS
import functions as func

from datetime import datetime, timedelta

# Basic logging configuration
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Global variables
REGION_NAME = os.environ["REGION"]
DYNAMO_TABLE_NAME_CONFIG_INGESTION = os.environ["DYNAMO_TABLE_NAME_CONFIG_INGESTION"]

brt = pytz.timezone('America/Sao_Paulo')

def lambda_handler(event, context):
    # DynamoDB client
    dynamodb_client = boto3.client("dynamodb", region_name=REGION_NAME)
    
    # Listas para armazenar os itens filtrados
    ecs_items = []
    glue_items = []
    glue_iceberg_items = []
    lambda_items = []

    # Scan all table
    items = func.scan_dynamodb_table(
        dynamodb_client, DYNAMO_TABLE_NAME_CONFIG_INGESTION
    )
    
    # Processamento dos itens
    for item in items:
        last_execution_date = item.get("last_execution_date")
        extraction_period = item.get("extraction_period")
        force_run = item.get("force_run")
        
        print(f"last_execution_date  {last_execution_date}, extraction_period {extraction_period}, force_run {force_run}")
        
        if isinstance(item["column_updated"], list):
            item["column_updated"] = [
                col.get("S")
                for col in item["column_updated"]
                if isinstance(col, dict) and "S" in col
            ]
        
        # Verifica se o force_run é 'S', se sim, processa todos os itens independentemente
        if force_run == "S":
            glue_items.append(item) if item["process_service"] == "glue" else None
            glue_iceberg_items.append(item) if item["process_service"] == "glue_iceberg" else None
            lambda_items.append(item) if item["process_service"] == "lambda" else None
            ecs_items.append(item) if item["process_service"] == "ecs" else None
        else:
            # Calcula o intervalo entre a data atual e a última execução
            last_exec_time = datetime.strptime(last_execution_date, "%Y-%m-%d %H:%M:%S")
            now = datetime.now(brt)
            last_exec_time = brt.localize(last_exec_time)  # Localiza a data de última execução no fuso horário de Brasília
            time_diff = now - last_exec_time
            
            print(f"now {now}, last_exec_time {last_exec_time}, diff {time_diff}")
                
            # Converte o extraction_period para timedelta
            period = func.convert_to_timedelta(extraction_period)
            print("Current time (now):", now)
            print("Last execution time:", last_exec_time)

            print(f"timediff {time_diff}, period {period}")    
            
            # Só adiciona os itens nas listas se a condição de tempo for atendida
            if time_diff >= period:
                if item["process_service"] == "glue":
                    glue_items.append(item)
                elif item["process_service"] == "glue_iceberg":
                    glue_iceberg_items.append(item)
                elif item["process_service"] == "lambda":
                    lambda_items.append(item)
                elif item["process_service"] == "ecs":
                    ecs_items.append(item)
            
            # Verifica se o item é do tipo "lambda" e se a última execução foi há mais de 24 horas
            if item["process_service"] == "lambda":
                if time_diff >= timedelta(days=1):  # Verifica se a última execução foi maior que 24 horas
                    # Muda o process_service para "ecs" e adiciona na lista ecs_items
                    item["process_service"] = "ecs"
                    ecs_items.append(item)  # Adiciona na lista ecs_items
                    continue  # Não adiciona o item na lista lambda_items

    # Exibindo os itens filtrados
    print(f"ECS: {ecs_items}")
    print(f"Lambda: {lambda_items}")
    
    # Criando o evento para o processo de ingestão de dados
    ingestion_event = {
        "process_glue": glue_items,
        "process_glue_iceberg": glue_iceberg_items,
        "process_lambda": lambda_items,
        "process_ecs": ecs_items
    }

    # ingestion_event = {
    #     key: value
    #     for key, value in {
    #         "process_glue": glue_items,
    #         "process_glue_iceberg": glue_iceberg_items,
    #         "process_lambda": lambda_items,
    #         "process_ecs": ecs_items
    #     }.items()
    #     if value  # Adiciona no evento apenas os serviços com itens
    # }
    
    logger.info("Event for ingestion created based on Dynamodb parameters")
    return ingestion_event
