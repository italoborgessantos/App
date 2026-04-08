# erros de inicializacao
sudo grep -i log_error /etc/mysql/mysql.conf.d/mysqld.cnf
sudo apt update && sudo apt install amazon-cloudwatch-agent -y
sudo systemctl enable amazon-cloudwatch-agent

Crie (ou edite) o arquivo de configuração /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json:

{
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          {
            "file_path": "/var/log/mysql/error.log",
            "log_group_name": "/ec2/mysql/error",
            "log_stream_name": "{instance_id}"
          }
        ]
      }
    }
  }
}
sudo systemctl restart amazon-cloudwatch-agent
# metrica cldwatch
aws logs put-metric-filter \
  --log-group-name "/ec2/mysql/error" \
  --filter-name "InnoDBCorruptionFilter" \
  --filter-pattern '"Unable to open tablespace" "Table corruption" "InnoDB: Recreating log files" "Page corruption" "Plugin initialization aborted" "innodb_force_recovery"' \
  --metric-transformations metricName="InnoDBCorruption",metricNamespace="MySQLSim",metricValue=1

# Alarme cloudwatch
  aws cloudwatch put-metric-alarm \
  --alarm-name "MySQLInnoDBCorruptionAlarm" \
  --metric-name "InnoDBCorruption" \
  --namespace "MySQLSim" \
  --statistic "Sum" \
  --period 60 \
  --threshold 1 \
  --comparison-operator "GreaterThanOrEqualToThreshold" \
  --evaluation-periods 1 \
  --alarm-actions "arn:aws:sns:REGIÃO:ID_CONTA:meu-topico-sns"

# teste manual
sudo tail -f /var/log/mysql/error.log | egrep "Unable to open tablespace|Table corruption|InnoDB: Recreating log files|Page corruption|Plugin initialization aborted|innodb_force_recovery"


# processo mysql ativo

if pgrep -x mysqld >/dev/null; then
  aws cloudwatch put-metric-data --namespace "MySQLSim" --metric-name "mysqld_alive" --value 1
else
  aws cloudwatch put-metric-data --namespace "MySQLSim" --metric-name "mysqld_alive" --value 0
fi