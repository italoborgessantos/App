# config.py
import os
import boto3


def get_database_url():
    ssm = boto3.client("ssm", region_name="us-east-1")
    db_host = ssm.get_parameter(
        Name="/app/db/endpoint", WithDecryption=False)['Parameter']['Value']

    db_user = os.getenv("DB_USER")
    db_pass = os.getenv("DB_PASSWORD")
    db_name = os.getenv("DB_NAME")
    db_port = os.getenv("DB_PORT", "3306")

    return f"mysql+pymysql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"
