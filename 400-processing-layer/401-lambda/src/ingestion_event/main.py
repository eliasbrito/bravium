# BIBLIOTECAS PADRÃO
import logging
import os

# BIBLIOTECAS DE TERCEIROS
import boto3

# BIBLIOTECAS PRÓPRIAS
import functions as func

# Basic logging configuration
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Global variables
REGION_NAME = os.environ["REGION"]
DYNAMO_TABLE_NAME_CONFIG_INGESTION = os.environ["DYNAMO_TABLE_NAME_CONFIG_INGESTION"]


def lambda_handler(event, context):
    # DynamoDB client
    dynamodb_client = boto3.client("dynamodb", region_name=REGION_NAME)
    # Scan all table
    items = func.scan_dynamodb_table(
        dynamodb_client, DYNAMO_TABLE_NAME_CONFIG_INGESTION
    )
    for item in items:
        if isinstance(item["column_updated"], list):
            item["column_updated"] = [
                col.get("S")
                for col in item["column_updated"]
                if isinstance(col, dict) and "S" in col
            ]
    # Separation of tables by service and processing method
    glue_items = [item for item in items if item["process_service"] == "glue"]
    glue_iceberg_items = [
        item for item in items if item["process_service"] == "glue_iceberg"
    ]
    lambda_items = [item for item in items if item["process_service"] == "lambda"]
    ecs_items = [item for item in items if item["process_service"] == "ecs"]
    # Creating the event for the data ingestion process into the raw bucket
    ingestion_event = {
        key: value
        for key, value in {
            "process_glue": glue_items,
            "process_glue_iceberg": glue_iceberg_items,
            "process_lambda": lambda_items,
            "process_ecs": ecs_items
        }.items()
        if value
    }
    logger.info("Event for ingestion created based on Dynamodb parameters")
    return ingestion_event
