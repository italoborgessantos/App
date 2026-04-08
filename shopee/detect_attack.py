import pymysql
import base64
import boto3
import os
from datetime import datetime
import sys


TABLE = 'order_products'
FIELD = 'is_encrypted'
ALERT_THRESHOLD = 0.6
LOG_FILE = "/home/ubuntu/deteccao/rto_log.txt"
LOCKFILE = "/tmp/detect_attack.lock"

with open(LOG_FILE, "a") as f:
    f.write(
        f"[{datetime.now()}] Entrou no codigo.\n"
    )


def is_detect_script_running():
    if os.path.exists(LOCKFILE):
        try:
            with open(LOCKFILE, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, 0)
            return True
        except (ValueError, ProcessLookupError, PermissionError):
            return False
    return False


if is_detect_script_running():
    with open(LOG_FILE, "a") as f:
        f.write(
            f"[{datetime.now()}] [ABORTADO] Script detect_attack.py em execução. Detecção em andamento.\n"
        )
    sys.exit(0)

with open(LOCKFILE, "w") as f:
    f.write(str(os.getpid()))

db_host = boto3.client("ssm", region_name="us-east-1").get_parameter(
    Name="/app/db/endpoint", WithDecryption=False)['Parameter']['Value']

connection = pymysql.connect(
    host=db_host,
    user='admin',
    password='emp280556.',
    database='db_shop',
    cursorclass=pymysql.cursors.DictCursor
)


def escreve_log(mensagem: str):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    linha = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {mensagem}\n"
    with open(LOG_FILE, "a") as arquivo:
        arquivo.write(linha)


def is_base64(s):
    try:
        return base64.b64encode(base64.b64decode(s)).decode() == s
    except Exception:
        return False


try:
    with connection.cursor() as cursor:
        escreve_log("Detector iniciado")
        cursor.execute(f"SELECT {FIELD} FROM {TABLE} LIMIT 1000")
        rows = cursor.fetchall()

    # suspeitos = sum(1 for row in rows if row[0] and is_base64(row[0]))
    suspeitos = sum(1 for row in rows if row[FIELD])
    proporcao = suspeitos / len(rows)
    if proporcao > ALERT_THRESHOLD:
        escreve_log(
            f"Proporção suspeita detectada: {proporcao:.2f} ({suspeitos} de {len(rows)})")
    else:
        escreve_log(
            f"Proporção normal: {proporcao:.2f} ({suspeitos} de {len(rows)})")

    cloudwatch = boto3.client('cloudwatch', region_name='us-east-1')
    cloudwatch.put_metric_data(
        Namespace='App/Ransomware',
        MetricData=[{
            'MetricName': 'DadosCriptografados',
            'Value': proporcao,
            'Unit': 'None'
        }]
    )
except Exception as e:
    print("Erro durante a deteccao:", e)
    with open(LOG_FILE, "a") as f:
        f.write(f"[{datetime.now()}] [ERRO] {str(e)}\n")

finally:
    if os.path.exists(LOCKFILE):
        os.remove(LOCKFILE)
