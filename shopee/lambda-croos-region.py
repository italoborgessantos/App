import time
import boto3
import json
from botocore.exceptions import ClientError

# ===== CLIENTES AWS =====
rds = boto3.client('rds', region_name='us-east-1')
backup = boto3.client('backup', region_name='us-east-1')
backup_secondary = boto3.client('backup', region_name='us-west-2')  # região DR
ssm = boto3.client('ssm', region_name='us-east-1')
ssm_cmd = boto3.client('ssm', region_name='us-east-1')
ec2 = boto3.client('ec2', region_name='us-east-1')

# ===== CONFIGURAÇÕES =====
COOLDOWN_SECONDS = 15 * 60
LAST_RUN_PARAM = '/app/lambda/last_run'

original_instance_id = 'webshopdb'
resource_arn = 'arn:aws:rds:us-east-1:509399598717:db:webshopdb'
restore_db_instance_id = 'webshopdb-restaurado'
ec2_instance_id = 'i-08866d6ae981bfebb'
role_arn = 'arn:aws:iam::509399598717:role/service-role/AWSBackupDefaultServiceRole'


# ===== FUNÇÕES AUXILIARES =====
def get_last_run():
    try:
        response = ssm.get_parameter(Name=LAST_RUN_PARAM)
        return int(response['Parameter']['Value'])
    except ClientError as e:
        if e.response['Error']['Code'] == 'ParameterNotFound':
            return 0
        else:
            raise e


def update_last_run(timestamp):
    ssm.put_parameter(
        Name=LAST_RUN_PARAM,
        Value=str(timestamp),
        Type='String',
        Overwrite=True
    )


def wait_for_ec2_status_ok(instance_id, timeout_minutes=5):
    """Espera até que o status de instância/checks esteja OK após reboot."""
    waiter = ec2.get_waiter('instance_status_ok')
    try:
        waiter.wait(
            InstanceIds=[instance_id],
            WaiterConfig={'Delay': 15, 'MaxAttempts': int(
                timeout_minutes * 60 / 15)}
        )
        return True
    except Exception as e:
        print(f"Timeout/Erro esperando EC2 status OK: {e}")
        return False


def escolher_backup_seguro(detection_timestamp):
    """
    Decide entre usar backup local (us-east-1) ou cópia cross-region (us-west-2),
    priorizando cross-region se disponível e íntegro.
    """
    print("Buscando backups locais e cross-region...")

    # --- LOCAL ---
    local_backups = backup.list_recovery_points_by_backup_vault(
        BackupVaultName='Default', MaxResults=50
    )['RecoveryPoints']

    locais_validos = [
        r for r in local_backups
        if r['ResourceArn'] == resource_arn
        and r['CreationDate'].timestamp() < detection_timestamp
    ]

    # --- BACKUPS CROSS-REGION ---
    cross_backups = backup_secondary.list_recovery_points_by_backup_vault(
        BackupVaultName='Default', MaxResults=50
    )['RecoveryPoints']

    cross_validos = [
        r for r in cross_backups
        if r['ResourceArn'].endswith(original_instance_id)
    ]

    if cross_validos:
        escolhido = sorted(
            cross_validos, key=lambda r: r['CreationDate'], reverse=True)[0]
        print(
            f" Usando cópia cross-region segura: {escolhido['RecoveryPointArn']}")
        return escolhido, 'cross'
    elif locais_validos:
        escolhido = sorted(
            locais_validos, key=lambda r: r['CreationDate'], reverse=True)[0]
        print(
            f" Usando backup local anterior ao ataque: {escolhido['RecoveryPointArn']}")
        return escolhido, 'local'
    else:
        raise Exception(
            "Nenhum backup seguro encontrado (local ou cross-region).")


def lambda_handler(event, context):
    now = int(time.time())
    last_run = get_last_run()

    if now - last_run < COOLDOWN_SECONDS:
        print(
            f"Cooldown ativo. Última execução há {now - last_run} segundos. Saindo.")
        return {'statusCode': 200, 'body': 'Cooldown ativo.'}

    update_last_run(now)

    detection_timestamp = event.get('detection_time', now - 15 * 60)
    print(f"Usando detection_time = {detection_timestamp}")

    try:
        print(
            f"Iniciando reboot do EC2 {ec2_instance_id} para interromper processos em execução...")
        ec2.reboot_instances(InstanceIds=[ec2_instance_id])
    except ClientError as e:
        print(f"Falha ao pedir reboot da instância: {e}")
        raise

    if not wait_for_ec2_status_ok(ec2_instance_id, timeout_minutes=6):
        raise Exception(
            "EC2 não voltou ao estado OK dentro do tempo esperado após reboot.")

    print("EC2 reiniciado e checado com sucesso — prosseguindo com a restauração...")

    safe_backup, origem = escolher_backup_seguro(detection_timestamp)
    recovery_point_arn = safe_backup['RecoveryPointArn']
    print(f"Backup escolhido ({origem}): {recovery_point_arn}")

    if origem == 'cross':
        backup_client = backup_secondary
    else:
        backup_client = backup

    original_instance = rds.describe_db_instances(
        DBInstanceIdentifier=original_instance_id)['DBInstances'][0]
    sgp = [sg['VpcSecurityGroupId']
           for sg in original_instance['VpcSecurityGroups']]

    response = backup_client.start_restore_job(
        RecoveryPointArn=recovery_point_arn,
        Metadata={
            'DBInstanceIdentifier': restore_db_instance_id,
            'Engine': 'mysql',
            'DBInstanceClass': 'db.t3.micro',
            'MultiAZ': 'false',
            'PubliclyAccessible': 'false',
            'Port': '3306',
            'VpcSecurityGroupIds': json.dumps(sgp)
        },
        IamRoleArn=role_arn,
        IdempotencyToken=str(now)
    )

    restore_job_id = response['RestoreJobId']
    print(f"Restore iniciado: {restore_job_id}")

    max_wait_minutes = 13
    waited = 0

    while waited < max_wait_minutes * 60:
        status = backup_client.describe_restore_job(
            RestoreJobId=restore_job_id)['Status']
        print(f"Status do restore: {status}")
        if status in ['COMPLETED', 'FAILED', 'ABORTED']:
            break
        time.sleep(30)
        waited += 30

    if status != 'COMPLETED':
        failure_reason = backup_client.describe_restore_job(
            RestoreJobId=restore_job_id).get('StatusMessage', 'Sem mensagem')
        raise Exception(
            f"Falha na restauração: {status}. Motivo: {failure_reason}")

    print("Restauração concluída com sucesso. Aguardando instância disponível...")

    waiter = rds.get_waiter('db_instance_available')
    waiter.wait(DBInstanceIdentifier=restore_db_instance_id)

    restored_instance = rds.describe_db_instances(
        DBInstanceIdentifier=restore_db_instance_id)['DBInstances'][0]
    new_endpoint = restored_instance['Endpoint']['Address']

    ssm.put_parameter(
        Name='/app/db/endpoint',
        Value=new_endpoint,
        Type='String',
        Overwrite=True
    )

    print(f"Novo endpoint atualizado: {new_endpoint}")

    ssm_cmd.send_command(
        InstanceIds=[ec2_instance_id],
        DocumentName='AWS-RunShellScript',
        Parameters={'commands': ['bash /home/ubuntu/shopee/restart_app.sh']}
    )

    print("Aplicação reiniciada no EC2.")

    return {
        'statusCode': 200,
        'body': f"Restauração concluída com sucesso ({origem}), novo endpoint: {new_endpoint}"
    }


""" para testes 
{
  "detection_time": 4102444800
}"""
