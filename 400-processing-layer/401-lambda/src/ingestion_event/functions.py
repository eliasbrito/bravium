# BIBLIOTECAS PADRÃO
import logging

# BIBLIOTECAS DE TERCEIROS
import boto3

# Basic logging configuration
logger = logging.getLogger()
logger.setLevel(logging.INFO)


def scan_dynamodb_table(dynamodb_client: boto3.client, table_name: str) -> list:
    """
    Performs a scan operation on a DynamoDB table and converts the result into a list of readable dictionaries.

    Args:
        dynamodb_client (boto3.client): A DynamoDB client.
        table_name (str): The name of the DynamoDB table to scan.

    Returns:
        list: A list of dictionaries containing the scan results, with readable values.
    """
    response = dynamodb_client.scan(TableName=table_name)
    items = response.get("Items", [])
    # Convert to a list of readable dictionaries
    parsed_items = [
        {key: list(value.values())[0] for key, value in item.items()} for item in items
    ]
    logger.info(
        "ingestion parameterization data collected from dynamodb table %s", table_name
    )
    return parsed_items
