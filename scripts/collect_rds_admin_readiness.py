"""Explicit administrator metadata inventory. Never invokes SQL or cloud writes."""
import argparse
import datetime
import json
from pathlib import Path
import subprocess

ACCOUNT = '803964124311'
REGION = 'us-east-2'
VPC = 'vpc-064db30f86f55ef36'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['profiles', 'identity', 'collect', 'self-check'])
    parser.add_argument('--profile')
    parser.add_argument('--expected-arn')
    args = parser.parse_args()
    if args.mode == 'self-check':
        print('Local argument/parser check only; no AWS process started.')
        return
    if args.mode == 'profiles':
        subprocess.run(['aws', 'configure', 'list-profiles'], check=True, timeout=90)
        return
    if not args.profile or args.profile in ('default', 'tcss562-dev'):
        parser.error('Select a confirmed existing administrator profile; default/tcss562-dev are not selected or modified.')
    if args.mode == 'collect' and not args.expected_arn:
        parser.error('Run identity first; confirm the administrator ARN before collect.')
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = Path(__file__).resolve().parents[1] / 'test-output' / ('rds-admin-collection-' + stamp)
    out.mkdir()
    receipts = []

    def read(name, request):
        command = ['aws', '--profile', args.profile, '--region', REGION,
                   '--no-cli-pager'] + request + ['--output', 'json']
        try:
            result = subprocess.run(command, capture_output=True, text=True,
                                    encoding='utf-8', errors='replace', timeout=90)
        except subprocess.TimeoutExpired:
            receipts.append({'name': name, 'status': 'TIMED_OUT_NO_RETRY'})
            raise RuntimeError('Read-only request timed out; no automatic retry.') from None
        (out / (name + '.json')).write_text(result.stdout, encoding='utf-8')
        (out / (name + '.stderr.txt')).write_text(result.stderr, encoding='utf-8')
        receipts.append({'name': name, 'exitCode': result.returncode, 'arguments': request})
        print(name + ': exit=' + str(result.returncode))
        return json.loads(result.stdout) if result.returncode == 0 else None

    def save(name, value):
        (out / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

    try:
        identity = read('identity', ['sts', 'get-caller-identity'])
        if (not identity or identity.get('Account') != ACCOUNT
                or identity.get('Arn', '').endswith(':root')
                or identity.get('Arn') == 'arn:aws:iam::803964124311:user/tlq-dev'):
            raise RuntimeError('Wrong/unverified administrator identity; inventory stopped.')
        if args.expected_arn and identity['Arn'] != args.expected_arn:
            raise RuntimeError('Administrator ARN mismatch; inventory stopped.')
        print('Account=' + identity['Account'] + '; ARN=' + identity['Arn'])
        if args.mode == 'identity':
            return
        db = read('rds', ['rds', 'describe-db-instances', '--db-instance-identifier',
                         'tcss562-sync-rds-mysql', '--query',
                         'DBInstances[0].{Status:DBInstanceStatus,Engine:Engine,Version:EngineVersion,Class:DBInstanceClass,GiB:AllocatedStorage,StorageType:StorageType,Iops:Iops,Throughput:StorageThroughput,MultiAZ:MultiAZ,Public:PubliclyAccessible,Encrypted:StorageEncrypted,Endpoint:Endpoint,SubnetGroup:DBSubnetGroup,Groups:VpcSecurityGroups,Parameters:DBParameterGroups,DBName:DBName,MasterUsername:MasterUsername,MasterSecret:MasterUserSecret,CA:CertificateDetails,Pending:PendingModifiedValues}'])
        expected = {'Status': 'available', 'Engine': 'mysql', 'Version': '8.4.11',
                    'Class': 'db.m7g.xlarge', 'GiB': 20, 'StorageType': 'gp3',
                    'Iops': 3000, 'Throughput': 125, 'MultiAZ': False,
                    'Public': False, 'Encrypted': True}
        if (not db or any(db.get(k) != v for k, v in expected.items())
                or db.get('SubnetGroup', {}).get('VpcId') != VPC or db.get('Pending')):
            raise RuntimeError('RDS target mismatch, denied read, or pending change; stopped.')
        instances = read('vpc-instances', ['ec2', 'describe-instances', '--filters',
                         'Name=vpc-id,Values=' + VPC,
                         'Name=instance-state-name,Values=running,stopped', '--query',
                         'Reservations[].Instances[].{Id:InstanceId,State:State.Name,VpcId:VpcId,SubnetId:SubnetId,Groups:SecurityGroups,Profile:IamInstanceProfile.Arn}'])
        nodes = read('ssm-nodes', ['ssm', 'describe-instance-information', '--query',
                     'InstanceInformationList[].{Id:InstanceId,Ping:PingStatus,Platform:PlatformType,ResourceType:ResourceType}'])
        online = {n['Id'] for n in (nodes or []) if n.get('Ping') == 'Online'}
        candidates = [i for i in (instances or []) if i.get('State') == 'running' and i['Id'] in online]
        save('existing-entry-candidates.json', candidates)
        read('vpc-lambdas', ['lambda', 'list-functions', '--query',
             "Functions[?VpcConfig.VpcId=='" + VPC + "'].{Name:FunctionName,Handler:Handler,Role:Role,Runtime:Runtime,VpcConfig:VpcConfig}"])
        clusters = read('ecs-clusters', ['ecs', 'list-clusters', '--query', 'clusterArns'])
        for index, cluster in enumerate(clusters or []):
            tasks = read('ecs-tasks-' + str(index), ['ecs', 'list-tasks', '--cluster',
                         cluster, '--desired-status', 'RUNNING', '--query', 'taskArns'])
            for start in range(0, len(tasks or []), 100):
                read('ecs-details-' + str(index) + '-' + str(start), ['ecs', 'describe-tasks',
                     '--cluster', cluster, '--tasks'] + tasks[start:start + 100] + ['--query',
                     'tasks[].{Arn:taskArn,Status:lastStatus,ExecEnabled:enableExecuteCommand,Attachments:attachments[].details,Containers:containers[].{Name:name,Status:lastStatus}}'])
        read('cloud9-environments', ['cloud9', 'list-environments'])
        # Metadata listings identify candidates, never approve sessions or start them.
        for name, operation in [('security-groups', 'describe-security-groups'),
                                ('route-tables', 'describe-route-tables'),
                                ('network-acls', 'describe-network-acls'),
                                ('subnets', 'describe-subnets')]:
            read(name, ['ec2', operation, '--filters', 'Name=vpc-id,Values=' + VPC])
        for attribute in ['enableDnsSupport', 'enableDnsHostnames']:
            read(attribute, ['ec2', 'describe-vpc-attribute', '--vpc-id', VPC,
                             '--attribute', attribute])
        read('secrets-endpoints', ['ec2', 'describe-vpc-endpoints', '--filters',
             'Name=vpc-id,Values=' + VPC, 'Name=service-name,Values=com.amazonaws.us-east-2.secretsmanager'])
        secret_keys = set()
        for role in ['prepare', 'load', 'query']:
            secret = read(role + '-secret', ['secretsmanager', 'describe-secret',
                          '--secret-id', 'tcss562-sync/rds-v1/' + role, '--query',
                          '{ARN:ARN,Name:Name,KmsKeyId:KmsKeyId,DeletedDate:DeletedDate,Versions:VersionIdsToStages}'])
            if secret:
                read(role + '-secret-policy', ['secretsmanager', 'get-resource-policy',
                     '--secret-id', secret['ARN']])
                if secret.get('KmsKeyId'):
                    secret_keys.add(secret['KmsKeyId'])
        for role in ['tcss562-sync-prepare-round-role', 'tcss562-sync-load-exec', 'tcss562-sync-query-exec']:
            metadata = read(role + '-role', ['iam', 'get-role', '--role-name', role])
            inline = read(role + '-inline', ['iam', 'list-role-policies', '--role-name', role])
            for name in (inline or {}).get('PolicyNames', []):
                read(role + '-inline-' + str(len(receipts)), ['iam', 'get-role-policy',
                     '--role-name', role, '--policy-name', name])
            attached = read(role + '-attached', ['iam', 'list-attached-role-policies', '--role-name', role])
            policies = [p['PolicyArn'] for p in (attached or {}).get('AttachedPolicies', [])]
            boundary = (metadata or {}).get('Role', {}).get('PermissionsBoundary', {}).get('PermissionsBoundaryArn')
            if boundary:
                policies.append(boundary)
            for arn in sorted(set(policies)):
                policy = read(role + '-policy-' + str(len(receipts)), ['iam', 'get-policy', '--policy-arn', arn])
                if policy:
                    read(role + '-version-' + str(len(receipts)), ['iam', 'get-policy-version',
                         '--policy-arn', arn, '--version-id', policy['Policy']['DefaultVersionId']])
        master = db.get('MasterSecret') or {}
        if master.get('KmsKeyId'):
            secret_keys.add(master['KmsKeyId'])
        for key in sorted(secret_keys):
            number = str(len(receipts))
            read('key-' + number, ['kms', 'describe-key', '--key-id', key,
                 '--query', 'KeyMetadata.{Arn:Arn,KeyManager:KeyManager,Enabled:Enabled,KeyState:KeyState}'])
            read('key-policy-' + number, ['kms', 'get-key-policy', '--key-id', key,
                 '--policy-name', 'default'])
        save('summary.json', {'status': 'READ_ONLY_NOT_CONNECTIVITY_TEST',
             'administratorArn': identity['Arn'], 'region': REGION,
             'runningSsmCandidateIds': [i['Id'] for i in candidates],
             'entryConclusion': 'Candidates need approval/tool/network checks. Denied/empty inventories do not prove no reusable entry exists.',
             'failedReads': [r['name'] for r in receipts if r.get('exitCode') != 0],
             'secretContentsRead': False, 'cloudWrites': False, 'sqlExecuted': False})
    finally:
        save('receipts.json', receipts)
        print('Evidence directory: ' + str(out))


if __name__ == '__main__':
    main()
