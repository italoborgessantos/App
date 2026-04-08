# versão A - agregada para todas as tabelas
import pymysql
import boto3
import os
from datetime import datetime
import sys

LOG_FILE = "/home/ubuntu/deteccao/rto_log.txt"
LOCKFILE = "/tmp/detect_attack.lock"
DB_NAME = 'db_shop'
DETECTION_FIELDS = ['criptografado']


def escreve_log(mensagem: str):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    linha = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {mensagem}\n"
    with open(LOG_FILE, "a") as arquivo:
        arquivo.write(linha)


def obtain_connection():
    db_host = boto3.client("ssm", region_name="us-east-1").get_parameter(
        Name="/app/db/endpoint", WithDecryption=False)['Parameter']['Value']
    return pymysql.connect(
        host=db_host,
        user='admin',
        password='emp280556.',
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )


def get_detection_tables(cursor):
    cursor.execute(
        "SELECT TABLE_NAME, COLUMN_NAME "
        "FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA = %s AND COLUMN_NAME IN (%s, %s)",
        (DB_NAME, DETECTION_FIELDS[0], DETECTION_FIELDS[1])
    )
    rows = cursor.fetchall()
    table_fields = {}
    for row in rows:
        table = row['TABLE_NAME']
        column = row['COLUMN_NAME']
        if table not in table_fields:
            table_fields[table] = column
    return table_fields


# lockfile simples
if os.path.exists(LOCKFILE):
    escreve_log("Detect script already running — abortando.")
    sys.exit(0)
with open(LOCKFILE, "w") as f:
    f.write(str(os.getpid()))

try:
    conn = obtain_connection()
    with conn.cursor() as cur:
        escreve_log(
            "Detector (agregado) iniciado — consultando DB inteiro via SQL em todas as tabelas.")
        table_fields = get_detection_tables(cur)

        total_suspeitos = 0
        total = 0

        if not table_fields:
            escreve_log("Nenhuma tabela com campo de detecção encontrada.")

        for table, field in table_fields.items():
            cur.execute(
                f"SELECT SUM(CASE WHEN `{field}` = 1 THEN 1 ELSE 0 END) AS suspeitos, COUNT(*) AS total FROM `{table}`"
            )
            r = cur.fetchone()
            suspeitos = int(r['suspeitos'] or 0)
            tabela_total = int(r['total'] or 0)
            total_suspeitos += suspeitos
            total += tabela_total
            escreve_log(
                f"Tabela {table}: campo {field}, {suspeitos}/{tabela_total} suspeitos")

        proporcao = (total_suspeitos / total) if total > 0 else 0.0
        if proporcao > 0.6:
            escreve_log(
                f"Proporção suspeita detectada: {proporcao:.4f} ({total_suspeitos} de {total})")
        else:
            escreve_log(
                f"Proporção normal: {proporcao:.4f} ({total_suspeitos} de {total})")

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
    escreve_log(f"[ERRO] {e}")
    raise
finally:
    if os.path.exists(LOCKFILE):
        os.remove(LOCKFILE)
    try:
        conn.close()
    except:
        pass
