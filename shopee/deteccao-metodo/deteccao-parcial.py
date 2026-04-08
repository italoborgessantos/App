import pymysql
import base64
import boto3
import os
from datetime import datetime
import sys
import math

TABLE = 'order_products'
FIELD = 'is_encrypted'
ALERT_THRESHOLD = 0.6
LOG_FILE = "/home/ubuntu/deteccao/rto_log.txt"
LOCKFILE = "/tmp/detect_attack.lock"
STATE_FILE = "/tmp/detect_last_id.txt"
FRACTION = 0.25


def escreve_log(mensagem: str):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    linha = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {mensagem}\n"
    with open(LOG_FILE, "a") as arquivo:
        arquivo.write(linha)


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
    escreve_log("[ABORTADO] Script detect_attack.py já em execução.")
    sys.exit(0)

with open(LOCKFILE, "w") as f:
    f.write(str(os.getpid()))

try:
    db_host = boto3.client("ssm", region_name="us-east-1").get_parameter(
        Name="/app/db/endpoint", WithDecryption=False)['Parameter']['Value']

    connection = pymysql.connect(
        host=db_host,
        user='admin',
        password='emp280556.',
        database='db_shop',
        cursorclass=pymysql.cursors.DictCursor
    )

    with connection.cursor() as cursor:
        # Descobre o total de registros
        cursor.execute(f"SELECT COUNT(*) as total FROM {TABLE}")
        total_rows = cursor.fetchone()['total']

        # Define o tamanho da página dinamicamente (mínimo 500)
        PAGE_SIZE = max(500, math.ceil(total_rows * FRACTION))
        escreve_log(
            f"Tamanho do lote dinâmico definido: {PAGE_SIZE} registros.")

        # Lê o último ID processado
        last_id = 0
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, "r") as f:
                try:
                    last_id = int(f.read().strip())
                except ValueError:
                    last_id = 0

        # Seleciona o próximo lote
        cursor.execute(
            f"SELECT id, {FIELD} FROM {TABLE} WHERE id > %s ORDER BY id ASC LIMIT %s",
            (last_id, PAGE_SIZE)
        )
        rows = cursor.fetchall()

        # Caso chegue ao fim, reinicia o ciclo
        if not rows:
            escreve_log("Fim da tabela alcançado. Reiniciando varredura.")
            last_id = 0
            cursor.execute(
                f"SELECT id, {FIELD} FROM {TABLE} WHERE id > %s ORDER BY id ASC LIMIT %s",
                (last_id, PAGE_SIZE)
            )
            rows = cursor.fetchall()

        # Atualiza o último ID processado
        if rows:
            new_last_id = rows[-1]['id']
            with open(STATE_FILE, "w") as f:
                f.write(str(new_last_id))

        # Calcula a proporção de registros "suspeitos"
        suspeitos = sum(1 for row in rows if row[FIELD])
        proporcao = suspeitos / len(rows) if rows else 0

        if proporcao > ALERT_THRESHOLD:
            escreve_log(
                f"[ALERTA] Proporção suspeita: {proporcao:.2f} ({suspeitos}/{len(rows)})")
        else:
            escreve_log(
                f"Proporção normal: {proporcao:.2f} ({suspeitos}/{len(rows)})")

        # Envia métrica ao CloudWatch
        boto3.client('cloudwatch', region_name='us-east-1').put_metric_data(
            Namespace='App/Ransomware',
            MetricData=[{
                'MetricName': 'DadosCriptografados',
                'Value': proporcao,
                'Unit': 'None'
            }]
        )

except Exception as e:
    escreve_log(f"[ERRO] {str(e)}")
finally:
    if os.path.exists(LOCKFILE):
        os.remove(LOCKFILE)
