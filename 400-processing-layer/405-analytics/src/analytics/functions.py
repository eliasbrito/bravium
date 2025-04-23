# BIBLIOTECAS PADRÃO
import logging

# BIBLIOTECAS DE TERCEIROS
import boto3
from botocore.exceptions import ClientError
from datetime import datetime, timedelta

# Basic logging configuration
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def get_secret(region_name, secret_arn):
    """Função para obter as credenciais do AWS Secrets Manager

    Args:
        region_name (string): Região AWS da qual se deseja obter as credenciais
        secret_arn (string): ARN completo do secret a ser obtido do AWS Secrets Manager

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
            SecretId=secret_arn
        )
    except ClientError as e:
        raise e

    secret = get_secret_value_response['SecretString']

    return secret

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
