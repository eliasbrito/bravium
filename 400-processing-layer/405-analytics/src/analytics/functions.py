# BIBLIOTECAS PADRÃO
import logging

# BIBLIOTECAS DE TERCEIROS
from boto3.dynamodb.conditions import Key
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


def query_dynamodb_table(
    dynamodb_client: boto3.client,
    table_name: str,
    pk: str,
    sk_prefix: str
) -> list:
    """
    Performs a query operation on a DynamoDB table using pk and a sk prefix,
    and converts the result into a list of readable dictionaries.

    Args:
        dynamodb_client (boto3.client): A low-level DynamoDB client.
        table_name (str): The name of the DynamoDB table.
        pk (str): The partition key value to query.
        sk_prefix (str): The prefix for the sort key to query.

    Returns:
        list: A list of dictionaries containing the query results, with readable values.
    """
    response = dynamodb_client.query(
        TableName=table_name,
        KeyConditionExpression="pk = :pk_val AND begins_with(sk, :sk_prefix)",
        ExpressionAttributeValues={
            ":pk_val": {"S": pk},
            ":sk_prefix": {"S": sk_prefix}
        }
    )

    items = response.get("Items", [])

    # Convert to a list of readable dictionaries
    parsed_items = [
        {key: list(value.values())[0] for key, value in item.items()}
        for item in items
    ]

    logger.info(
        "Ingestion parameterization data collected from DynamoDB table %s with pk=%s and sk prefix=%s",
        table_name, pk, sk_prefix
    )
    return parsed_items

