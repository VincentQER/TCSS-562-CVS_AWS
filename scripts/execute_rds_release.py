"""Explicitly authorized one-shot RDS release. No automatic write retries or rollback."""
import argparse
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'deployment/rds-mysql-alignment/admin-helper'
HELPER = ROOT / 'test-output/rds-admin-helper-null-metadata-20261126/package'
APP = ROOT / 'test-output/rds-adapted-local-20261126/package'
FUNCTION = 'tcss562-sync-rds-admin-once'
ROLE = FUNCTION + '-role'
ENDPOINT = 'vpce-0af3bbbb027193da6'
HOST = 'tcss562-sync-rds-mysql.cj6ke4cew4eg.us-east-2.rds.amazonaws.com'
REGION = 'us-east-2'
ACCOUNT = '803964124311'
ROLE_NAMES = {'prepare': 'tcss562-sync-prepare-round-role', 'load': 'tcss562-sync-load-exec', 'query': 'tcss562-sync-query-exec'}
EXPECTED = {'lambda-rds-admin-once.zip': 'cec4e40b5f150619d7c3a15a6702b2c39a2209fe6b560c88c4ff44c1fef7153a',
            'rds-admin-once.jar': 'eac02f9151ef7197046ff5b02171f462383263c8170330a5e7c1a671d88eb7c3',
            'lambda-rds-gp3.zip': '9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a',
            'client-sync-tlq-rds-gp3.jar': '0cf418ac31ebb90b1f4031e5889174499410445cdb8210bf9c93633e061f6bed'}
ENV_KEYS = ['DB_HOST', 'DB_NAME', 'DB_TABLE', 'DB_PORT', 'DB_SSL_MODE', 'DB_SECRET_ARN', 'DB_SECRET_REGION',
            'DB_SECRET_CACHE_SECONDS', 'TLQ_DB_PROFILE', 'TLQ_DB_ROLE', 'TLQ_RDS_EXPECTED_HOST', 'JAVA_TOOL_OPTIONS']
CONFIG_QUERY = ('{FunctionName:FunctionName,FunctionArn:FunctionArn,Role:Role,Handler:Handler,Runtime:Runtime,'
                'Architectures:Architectures,MemorySize:MemorySize,Timeout:Timeout,State:State,LastUpdateStatus:LastUpdateStatus,'
                'CodeSha256:CodeSha256,RevisionId:RevisionId,VpcConfig:VpcConfig,'
                'EnvironmentNames:keys(not_null(Environment.Variables, `{}`)),SafeVariables:Environment.Variables.{' +
                ','.join(k + ':' + k for k in ENV_KEYS) + '}}')
CREATE_QUERY = '{FunctionName:FunctionName,FunctionArn:FunctionArn,Role:Role,State:State,CodeSha256:CodeSha256,RevisionId:RevisionId}'


def require(value, code):
    if not value:
        raise RuntimeError(code)


def digest(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()


def load(file):
    return json.loads(Path(file).read_text(encoding='utf-8-sig'))


class Release:
    def __init__(self, directory):
        self.out = Path(directory).resolve()
        self.out.mkdir(parents=True, exist_ok=True)
        self.config = load(REVIEW / 'function-config.REVIEW.json')
        self.id = self.config['Tags']['InitializationId']
        self.counter = len(list(self.out.glob('request-*.json')))
        self.process_env = dict(os.environ, AWS_MAX_ATTEMPTS='1', AWS_RETRY_MODE='standard',
                                AWS_PAGER='', AWS_CLI_AUTO_PROMPT='off')

    def save(self, name, value, exclusive=False):
        with (self.out / name).open('x' if exclusive else 'w', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2)
            stream.write('\n')

    def file(self, name, value):
        self.save(name, value)
        return 'file://' + (self.out / name).as_posix()

    def aws(self, name, arguments, write=False, absent=(), profile='tcss562-admin'):
        self.counter += 1
        stem = f'{self.counter:04d}-{name}'
        intent = {'name': name, 'arguments': arguments, 'profile': profile, 'region': REGION,
                  'mutation': write, 'time': datetime.datetime.now(datetime.timezone.utc).isoformat()}
        self.save('request-' + stem + '.json', intent, exclusive=True)
        print(('WRITE ' if write else 'READ ') + name, flush=True)
        command = ['aws', '--profile', profile, '--region', REGION, '--no-cli-pager',
                   '--cli-connect-timeout', '30', '--cli-read-timeout', '300'] + arguments + ['--output', 'json']
        try:
            result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8',
                                    errors='replace', env=self.process_env, timeout=360)
        except subprocess.TimeoutExpired:
            self.save('uncertain-' + stem + '.json', dict(intent, outcome='TIMEOUT_NO_RETRY'))
            raise RuntimeError('REQUEST_TIMEOUT_PRESERVE_STATE_NO_RETRY') from None
        (self.out / (stem + '.stdout.json')).write_text(result.stdout, encoding='utf-8')
        (self.out / (stem + '.stderr.txt')).write_text(result.stderr, encoding='utf-8')
        self.last_response_file = self.out / (stem + '.stdout.json')
        self.save('receipt-' + stem + '.json', dict(intent, exitCode=result.returncode,
                  responseSha256=digest(self.last_response_file)))
        if result.returncode:
            if not write and any('(' + code + ')' in result.stderr for code in absent):
                return None
            print(result.stderr, flush=True)
            raise RuntimeError('AWS_REQUEST_FAILED_' + name)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def identity(self, profile, user):
        identity = self.aws('identity-' + user, ['sts', 'get-caller-identity'], profile=profile)
        require(identity.get('Account') == ACCOUNT and identity.get('Arn') == f'arn:aws:iam::{ACCOUNT}:user/{user}', 'IDENTITY_MISMATCH')

    def packages(self):
        for name, expected in EXPECTED.items():
            path = (HELPER if name in ('lambda-rds-admin-once.zip', 'rds-admin-once.jar') else APP) / name
            require(digest(path) == expected, 'ARTIFACT_HASH_MISMATCH_' + name)
        frozen = load(HELPER.parent / 'package-provenance.json')['sourceSha256']
        for path, expected in frozen.items():
            if path.startswith('deployment/rds-mysql-alignment/admin-helper/'):
                require(digest(ROOT / path) == expected, 'REVIEW_FILE_DRIFT')

    def database(self, name):
        item = self.aws(name, ['rds', 'describe-db-instances', '--db-instance-identifier', 'tcss562-sync-rds-mysql', '--query',
             'DBInstances[0].{Engine:Engine,Version:EngineVersion,Class:DBInstanceClass,MultiAZ:MultiAZ,Storage:StorageType,GiB:AllocatedStorage,Iops:Iops,Throughput:StorageThroughput,MaxGiB:MaxAllocatedStorage,Status:DBInstanceStatus,Endpoint:Endpoint.Address,Port:Endpoint.Port,Public:PubliclyAccessible,Encrypted:StorageEncrypted,Pending:PendingModifiedValues,ParameterGroups:DBParameterGroups,VpcId:DBSubnetGroup.VpcId,SubnetGroup:DBSubnetGroup.DBSubnetGroupName,Groups:VpcSecurityGroups}'])
        expected = {'Engine': 'mysql', 'Version': '8.4.11', 'Class': 'db.m7g.xlarge', 'MultiAZ': False,
                    'Storage': 'gp3', 'GiB': 20, 'Iops': 3000, 'Throughput': 125, 'Status': 'available',
                    'Endpoint': HOST, 'Port': 3306, 'Public': False, 'Encrypted': True,
                    'VpcId': 'vpc-064db30f86f55ef36', 'SubnetGroup': 'tcss562-sync-db-subnets'}
        require(all(item.get(k) == v for k, v in expected.items()) and item.get('MaxGiB') in (None, 0, 20)
                and not item.get('Pending') and all(p['ParameterApplyStatus'] == 'in-sync' for p in item['ParameterGroups'])
                and [g['VpcSecurityGroupId'] for g in item['Groups']] == ['sg-0b5a087c23914d72e'], 'RDS_TARGET_MISMATCH')
        return item

    def function(self, name, absent=False):
        query = CONFIG_QUERY
        if name == FUNCTION:
            query = query[:-2] + ',MASTER_SECRET_ARN:MASTER_SECRET_ARN,INITIALIZATION_ID:INITIALIZATION_ID}}'
        item = self.aws('function-' + name, ['lambda', 'get-function-configuration', '--function-name', name,
                                          '--query', query], absent=('ResourceNotFoundException',) if absent else ())
        if item:
            require(set(item['EnvironmentNames']) <= set(ENV_KEYS) | ({'MASTER_SECRET_ARN', 'INITIALIZATION_ID'} if name == FUNCTION else set()), 'UNEXPECTED_ENVIRONMENT_KEYS')
        return item

    def wait_function(self, name):
        for _ in range(60):
            item = self.function(name)
            require(item.get('State') != 'Failed' and item.get('LastUpdateStatus') != 'Failed', 'FUNCTION_UPDATE_FAILED')
            if item.get('State') == 'Active' and item.get('LastUpdateStatus', 'Successful') == 'Successful':
                return item
            time.sleep(5)
        raise RuntimeError('FUNCTION_STATE_NOT_CLEAR_NO_RETRY')

    def endpoint(self):
        items = self.aws('endpoint-policy', ['ec2', 'describe-vpc-endpoints', '--vpc-endpoint-ids', ENDPOINT,
               '--query', 'VpcEndpoints[].{Id:VpcEndpointId,State:State,PrivateDns:PrivateDnsEnabled,Policy:PolicyDocument}'])
        require(len(items) == 1 and items[0]['State'] == 'available' and items[0]['PrivateDns'], 'ENDPOINT_NOT_READY')
        return json.loads(items[0]['Policy'])

    def set_endpoint(self, policy, filename):
        uri = self.file(filename, policy)
        result = self.aws('update-endpoint', ['ec2', 'modify-vpc-endpoint', '--vpc-endpoint-id', ENDPOINT,
                                            '--policy-document', uri], write=True)
        require(result.get('Return') is True, 'ENDPOINT_UPDATE_UNCERTAIN')
        require(self.endpoint() == policy, 'ENDPOINT_POLICY_RECONCILIATION_MISMATCH')

    def preflight(self):
        self.identity('tcss562-dev', 'tlq-dev')
        self.database('target-preflight')
        require(not (ROOT / '.local-round.lock').exists(), 'EXISTING_ROUND_LOCK_STOP')
        require(self.function(FUNCTION, absent=True) is None, 'HELPER_ALREADY_EXISTS')
        role = self.aws('helper-role-absence', ['iam', 'get-role', '--role-name', ROLE], absent=('NoSuchEntity',))
        require(role is None, 'HELPER_ROLE_ALREADY_EXISTS')
        for kind in ('prepare', 'load', 'query'):
            secret = self.aws('secret-absence-' + kind, ['secretsmanager', 'describe-secret', '--secret-id',
                              'tcss562-sync/rds-v1/' + kind], absent=('ResourceNotFoundException',))
            require(secret is None, 'UNEXPECTED_APPLICATION_SECRET')
        logs = self.aws('helper-log-group', ['logs', 'describe-log-groups', '--log-group-name-prefix', '/aws/lambda/' + FUNCTION,
                        '--query', 'logGroups[].{Name:logGroupName,Arn:arn,Retention:retentionInDays}'])
        self.save('helper-log-before.json', [x for x in logs if x['Name'] == '/aws/lambda/' + FUNCTION])
        self.save('endpoint-before.json', self.endpoint())
        before = {}
        for suffix in ('transform', 'prepare-round', 'load', 'query'):
            name = 'tcss562-sync-' + suffix
            item = self.function(name)
            require(item['State'] == 'Active' and item['LastUpdateStatus'] == 'Successful', 'OLD_FUNCTION_NOT_STABLE')
            before[suffix] = item
            rollback = ROOT / 'test-output/timing-deployment-20261126/rollback' / ('load.zip' if suffix == 'prepare-round' else suffix + '.zip')
            require(base64.b64encode(hashlib.sha256(rollback.read_bytes()).digest()).decode() == item['CodeSha256'], 'ROLLBACK_BYTES_MISMATCH')
            self.aws('url-' + suffix, ['lambda', 'get-function-url-config', '--function-name', name,
                     '--query', '{FunctionArn:FunctionArn,FunctionUrl:FunctionUrl,AuthType:AuthType,InvokeMode:InvokeMode}'])
        self.save('functions-before.json', before)
        self.save('preflight-complete.json', {'status': 'PASSED', 'packages': EXPECTED, 'initializationId': self.id})

    def provision(self):
        require((self.out / 'preflight-complete.json').exists(), 'PREFLIGHT_REQUIRED')
        self.database('target-before-provision')
        role_config = load(REVIEW / 'role-create.REVIEW.json')
        role_config.pop('RuntimeInlinePolicyName')
        role_config['AssumeRolePolicyDocument'] = json.dumps(role_config['AssumeRolePolicyDocument'])
        result = self.aws('create-helper-role', ['iam', 'create-role', '--cli-input-json', self.file('create-role-input.json', role_config)], write=True)
        role_response = self.last_response_file
        resource = result['Role']
        require(resource['Arn'] == self.config['Role'], 'CREATED_ROLE_TARGET_MISMATCH')
        ledger = {'status': 'PENDING_FUNCTION_CREATION', 'initializationId': self.id, 'account': ACCOUNT, 'region': REGION,
                  'endpointId': ENDPOINT, 'temporaryEndpointSids': [s['Sid'] for s in load(REVIEW / 'endpoint-temporary-additions.REVIEW.json')],
                  'createdResources': [{'arn': resource['Arn'], 'existedBefore': False, 'createdByThisRun': True,
                    'creationReceiptSha256': digest(role_response), 'serviceResourceIdentifier': resource['RoleId'], 'ownershipTag': self.id}]}
        self.save('creation-receipt.json', ledger)
        self.aws('put-helper-runtime-policy', ['iam', 'put-role-policy', '--role-name', ROLE, '--policy-name', 'RdsAdminOnceRuntime',
                 '--policy-document', 'file://' + (REVIEW / 'runtime-policy.REVIEW.json').as_posix()], write=True)
        actual = self.aws('verify-helper-runtime-policy', ['iam', 'get-role-policy', '--role-name', ROLE, '--policy-name', 'RdsAdminOnceRuntime'])
        require(actual['PolicyDocument'] == load(REVIEW / 'runtime-policy.REVIEW.json'), 'HELPER_POLICY_MISMATCH')
        if not load(self.out / 'helper-log-before.json'):
            self.aws('create-helper-log-group', ['logs', 'create-log-group', '--log-group-name', '/aws/lambda/' + FUNCTION,
                     '--tags', self.file('log-tags.json', self.config['Tags'])], write=True)
            self.aws('set-new-helper-log-retention', ['logs', 'put-retention-policy', '--log-group-name', '/aws/lambda/' + FUNCTION,
                     '--retention-in-days', '7'], write=True)
        current = self.endpoint()
        require(current == load(self.out / 'endpoint-before.json'), 'ENDPOINT_DRIFT_BEFORE_TEMPORARY_CHANGE')
        additions = load(REVIEW / 'endpoint-temporary-additions.REVIEW.json')
        current['Statement'] += additions
        self.set_endpoint(current, 'endpoint-temporary.json')
        args = ['lambda', 'create-function', '--function-name', FUNCTION, '--runtime', self.config['Runtime'],
                '--role', self.config['Role'], '--handler', self.config['Handler'], '--timeout', '120', '--memory-size', '512',
                '--architectures', 'x86_64', '--vpc-config', self.file('helper-vpc.json', self.config['VpcConfig']),
                '--environment', self.file('helper-env.json', self.config['Environment']), '--tags', self.file('helper-tags.json', self.config['Tags']),
                '--zip-file', 'fileb://' + (HELPER / 'lambda-rds-admin-once.zip').as_posix(), '--query', CREATE_QUERY]
        created = self.aws('create-helper-function', args, write=True)
        function_receipt = self.last_response_file
        require(created['FunctionArn'] == f'arn:aws:lambda:{REGION}:{ACCOUNT}:function:{FUNCTION}', 'CREATED_FUNCTION_MISMATCH')
        ledger['createdResources'].append({'arn': created['FunctionArn'], 'existedBefore': False, 'createdByThisRun': True,
             'creationReceiptSha256': digest(function_receipt), 'serviceResourceIdentifier': created['RevisionId'], 'ownershipTag': self.id})
        self.save('creation-receipt.json', ledger)
        self.aws('set-helper-concurrency', ['lambda', 'put-function-concurrency', '--function-name', FUNCTION,
                 '--reserved-concurrent-executions', '1'], write=True)
        item = self.wait_function(FUNCTION)
        expected = load(HELPER / 'sha256-manifest.json')['lambda-rds-admin-once.zip']['codeSha256']
        require(item['CodeSha256'] == expected and item['Handler'] == self.config['Handler'], 'HELPER_CODE_MISMATCH')
        self.ownership()
        ledger['status'] = 'CREATED_WITH_VERIFIED_OWNERSHIP'
        self.save('creation-receipt.json', ledger)
        self.save('provision-complete.json', {'status': 'PASSED', 'helper': item})

    def resume_provision(self):
        require((self.out / 'resume-source.json').exists(), 'EXPLICIT_RESUME_CHECKPOINT_REQUIRED')
        self.database('target-before-authorized-resume')
        ledger = load(self.out / 'creation-receipt.json')
        role = self.aws('existing-helper-role', ['iam', 'get-role', '--role-name', ROLE])['Role']
        tags = {x['Key']: x['Value'] for x in role.get('Tags', [])}
        require(role['RoleId'] == ledger['createdResources'][0]['serviceResourceIdentifier']
                and all(tags.get(k) == v for k, v in self.config['Tags'].items()), 'EXISTING_HELPER_ROLE_OWNER_MISMATCH')
        require(role['AssumeRolePolicyDocument'] == load(REVIEW / 'trust-policy.REVIEW.json'), 'EXISTING_ROLE_TRUST_DRIFT')
        policy = self.aws('existing-helper-runtime-policy', ['iam', 'get-role-policy', '--role-name', ROLE, '--policy-name', 'RdsAdminOnceRuntime'])
        require(policy['PolicyDocument'] == load(REVIEW / 'runtime-policy.REVIEW.json'), 'EXISTING_ROLE_POLICY_DRIFT')
        names = self.aws('existing-helper-policy-names', ['iam', 'list-role-policies', '--role-name', ROLE])
        attached = self.aws('existing-helper-attached', ['iam', 'list-attached-role-policies', '--role-name', ROLE])
        require(names['PolicyNames'] == ['RdsAdminOnceRuntime'] and not attached['AttachedPolicies'], 'EXISTING_ROLE_EXTRA_POLICIES')
        logs = self.aws('existing-helper-log', ['logs', 'describe-log-groups', '--log-group-name-prefix', '/aws/lambda/' + FUNCTION,
                        '--query', 'logGroups[].{Name:logGroupName,Retention:retentionInDays}'])
        logtags = self.aws('existing-helper-log-tags', ['logs', 'list-tags-log-group', '--log-group-name', '/aws/lambda/' + FUNCTION])
        require(any(x['Name'] == '/aws/lambda/' + FUNCTION and x['Retention'] == 7 for x in logs)
                and all(logtags['tags'].get(k) == v for k, v in self.config['Tags'].items()), 'EXISTING_HELPER_LOG_DRIFT')
        expected_endpoint = load(self.out / 'endpoint-before.json')
        expected_endpoint['Statement'] += load(REVIEW / 'endpoint-temporary-additions.REVIEW.json')
        require(self.endpoint() == expected_endpoint, 'EXISTING_ENDPOINT_DRIFT')
        # Last service check before the sole, newly authorized creation submission.
        require(self.function(FUNCTION, absent=True) is None, 'HELPER_PRESENT_DO_NOT_CREATE')
        args = ['lambda', 'create-function', '--function-name', FUNCTION, '--runtime', self.config['Runtime'],
                '--role', self.config['Role'], '--handler', self.config['Handler'], '--timeout', '120', '--memory-size', '512',
                '--architectures', 'x86_64', '--vpc-config', self.file('helper-vpc.json', self.config['VpcConfig']),
                '--environment', self.file('helper-env.json', self.config['Environment']), '--tags', self.file('helper-tags.json', self.config['Tags']),
                '--zip-file', 'fileb://' + (HELPER / 'lambda-rds-admin-once.zip').as_posix(), '--query', CREATE_QUERY]
        try:
            created = self.aws('authorized-resume-create-helper-function', args, write=True)
        except RuntimeError:
            # This read-only reconciliation is explicitly authorized on another lost response.
            item = self.function(FUNCTION, absent=True)
            report = {'status': 'READ_ONLY_AFTER_FAILED_CREATE', 'function': item,
                      'existence': 'PRESENT' if item else 'EXPLICIT_RESOURCE_NOT_FOUND', 'noAdditionalWrites': True}
            if item:
                report['tags'] = self.aws('post-failure-helper-tags', ['lambda', 'list-tags', '--resource', item['FunctionArn']])
            self.save('failed-create-immediate-reconciliation.json', report)
            raise RuntimeError('RESUMED_CREATE_FAILED_RECONCILED_NO_RETRY') from None
        response_file = self.last_response_file
        require(created['FunctionArn'] == f'arn:aws:lambda:{REGION}:{ACCOUNT}:function:{FUNCTION}', 'CREATED_HELPER_TARGET_MISMATCH')
        ledger['createdResources'].append({'arn': created['FunctionArn'], 'existedBefore': False, 'createdByThisRun': True,
             'creationReceiptSha256': digest(response_file), 'serviceResourceIdentifier': created['RevisionId'], 'ownershipTag': self.id})
        self.save('creation-receipt.json', ledger)
        item = self.wait_function(FUNCTION)
        expected_hash = load(HELPER / 'sha256-manifest.json')['lambda-rds-admin-once.zip']['codeSha256']
        require(item['CodeSha256'] == expected_hash and all(item[k] == self.config[k]
                for k in ['Handler', 'Role', 'Runtime', 'Architectures', 'MemorySize', 'Timeout']), 'NEW_HELPER_CONFIG_MISMATCH')
        require(set(item['EnvironmentNames']) == set(self.config['Environment']['Variables'])
                and all(item['SafeVariables'][k] == v for k, v in self.config['Environment']['Variables'].items()), 'NEW_HELPER_ENV_MISMATCH')
        require(item['VpcConfig']['VpcId'] == 'vpc-064db30f86f55ef36'
                and set(item['VpcConfig']['SubnetIds']) == set(self.config['VpcConfig']['SubnetIds'])
                and set(item['VpcConfig']['SecurityGroupIds']) == set(self.config['VpcConfig']['SecurityGroupIds']), 'NEW_HELPER_VPC_MISMATCH')
        self.ownership()
        self.aws('set-owned-helper-concurrency', ['lambda', 'put-function-concurrency', '--function-name', FUNCTION,
                 '--reserved-concurrent-executions', '1'], write=True)
        concurrency = self.aws('verify-helper-concurrency', ['lambda', 'get-function-concurrency', '--function-name', FUNCTION])
        require(concurrency.get('ReservedConcurrentExecutions') == 1, 'HELPER_CONCURRENCY_MISMATCH')
        ledger['status'] = 'CREATED_WITH_VERIFIED_OWNERSHIP'; self.save('creation-receipt.json', ledger)
        self.save('provision-complete.json', {'status': 'PASSED', 'helper': item, 'reusedExistingRoleLogsEndpoint': True})

    def ownership(self):
        tags = self.aws('helper-function-tags', ['lambda', 'list-tags', '--resource', f'arn:aws:lambda:{REGION}:{ACCOUNT}:function:{FUNCTION}'])
        role = self.aws('helper-role-owner', ['iam', 'get-role', '--role-name', ROLE])['Role']
        require(tags.get('Tags', {}).get('InitializationId') == self.id and
                {x['Key']: x['Value'] for x in role.get('Tags', [])}.get('InitializationId') == self.id,
                'LIVE_RESOURCE_OWNERSHIP_MISMATCH')
        return role

    def invoke(self, operation, event):
        require((self.out / 'provision-complete.json').exists(), 'PROVISION_REQUIRED')
        target = self.out / (operation + '-response.json')
        require(not target.exists(), 'HELPER_RESPONSE_ALREADY_EXISTS_NO_RETRY')
        payload = self.file(operation + '-event.json', event)
        meta = self.aws('invoke-' + operation, ['lambda', 'invoke', '--function-name', FUNCTION, '--invocation-type', 'RequestResponse',
                        '--cli-binary-format', 'raw-in-base64-out', '--payload', payload, target.as_posix()], write=True)
        require(not meta.get('FunctionError') and meta.get('StatusCode') == 200, 'HELPER_FUNCTION_ERROR_STOP')
        result = load(target)
        require(result.get('status') == {'inspect': 'INSPECTED', 'initialize': 'INITIALIZED', 'verify': 'VERIFIED'}[operation],
                'HELPER_STOPPED_' + str(result.get('stage', 'UNKNOWN')))
        print(json.dumps(result, indent=2), flush=True)
        return result

    def inspect(self):
        result = self.invoke('inspect', load(REVIEW / 'inspect.event.json'))
        snapshot = result['inspection']
        require(snapshot.get('canonicalSqlModeCompatible') is True and snapshot.get('tlqExists') == '1'
                and snapshot.get('targetExists') == '0' and snapshot.get('targetAccounts') == '0'
                and all(snapshot.get(r + 'Secret') == 'ABSENT' for r in ROLE_NAMES), 'INSPECT_TARGET_OR_SQL_MISMATCH')
        self.save('inspect-accepted.json', {'status': 'PASSED', 'inspectionSha256': result['inspectionSha256']})

    def initialize(self):
        accepted = load(self.out / 'inspect-accepted.json')
        event = load(REVIEW / 'initialize.REVIEW.event.json')
        event['inspectionSha256'] = accepted['inspectionSha256']
        result = self.invoke('initialize', event)
        require(result['stage'] == 'COMPLETE' and result['initializationId'] == self.id, 'INITIALIZATION_NOT_COMPLETE')
        self.invoke('verify', load(REVIEW / 'verify.event.json'))
        self.save('initialize-complete.json', {'status': 'PASSED'})

    def bind(self):
        require(any((self.out / name).exists() for name in ('initialize-complete.json', 'recovery-complete.json', 'exact-recovery-complete.json')), 'INITIALIZATION_REQUIRED')
        result = self.initialization_result()
        additions = []
        for role, name in ROLE_NAMES.items():
            arn = result['createdSecretArns'][role]
            require(re.fullmatch(f'arn:aws:secretsmanager:{REGION}:{ACCOUNT}:secret:tcss562-sync/rds-v1/{role}-[A-Za-z0-9]{{6}}', arn), 'SECRET_ARN_MISMATCH')
            metadata = self.aws('verify-new-secret-' + role, ['secretsmanager', 'describe-secret', '--secret-id', arn])
            require({t['Key']: t['Value'] for t in metadata.get('Tags', [])}.get('InitializationId') == self.id, 'SECRET_OWNER_MISMATCH')
            before = self.aws('runtime-inline-policy-names-' + role, ['iam', 'list-role-policies', '--role-name', name])
            policy_name = 'RdsOwnSecretV1'
            require(policy_name not in before['PolicyNames'], 'UNEXPECTED_EXISTING_RUNTIME_POLICY')
            policy = {'Version': '2012-10-17', 'Statement': [{'Effect': 'Allow', 'Action': 'secretsmanager:GetSecretValue',
                      'Resource': arn, 'Condition': {'StringEquals': {'aws:RequestedRegion': REGION}}}]}
            self.aws('add-runtime-own-secret-' + role, ['iam', 'put-role-policy', '--role-name', name, '--policy-name', policy_name,
                     '--policy-document', self.file(role + '-runtime-secret-policy.json', policy)], write=True)
            got = self.aws('verify-runtime-own-secret-' + role, ['iam', 'get-role-policy', '--role-name', name, '--policy-name', policy_name])
            require(got['PolicyDocument'] == policy, 'RUNTIME_SECRET_POLICY_MISMATCH')
            additions.append({'Sid': 'RdsOwnSecretV1' + role, 'Effect': 'Allow', 'Principal': '*', 'Action': 'secretsmanager:GetSecretValue',
                 'Resource': arn, 'Condition': {'ArnEquals': {'aws:PrincipalArn': f'arn:aws:iam::{ACCOUNT}:role/{name}'}}})
        current = self.endpoint()
        require(not ({x.get('Sid') for x in current['Statement']} & {x['Sid'] for x in additions}), 'PERMANENT_ENDPOINT_SID_ALREADY_EXISTS')
        current['Statement'] += additions
        self.set_endpoint(current, 'endpoint-with-runtime.json')
        self.save('bindings-complete.json', {'status': 'PASSED'})

    def deploy(self):
        require((self.out / 'bindings-complete.json').exists(), 'BINDINGS_REQUIRED')
        require(not (ROOT / '.local-round.lock').exists(), 'EXISTING_ROUND_LOCK_STOP')
        self.database('target-before-deployment')
        before = load(self.out / 'functions-before.json')
        arns = self.initialization_result()['createdSecretArns']
        target = load(ROOT / 'deployment/rds-mysql-alignment/rds-target.template.json')
        target['endpoint'] = HOST
        for suffix in ('transform', 'prepare-round', 'load', 'query'):
            name = 'tcss562-sync-' + suffix
            current = self.function(name)
            require(current['RevisionId'] == before[suffix]['RevisionId'] and current['CodeSha256'] == before[suffix]['CodeSha256'], 'FUNCTION_DRIFT_BEFORE_UPDATE')
            self.aws('deploy-code-' + suffix, ['lambda', 'update-function-code', '--function-name', name,
                     '--zip-file', 'fileb://' + (APP / 'lambda-rds-gp3.zip').as_posix(), '--revision-id', current['RevisionId'],
                     '--query', CREATE_QUERY], write=True)
            current = self.wait_function(name)
            require(current['CodeSha256'] == target['functions'][suffix]['codeSha256'], 'DEPLOYED_CODE_MISMATCH')
            if suffix != 'transform':
                role = 'prepare' if suffix == 'prepare-round' else suffix
                env = {k: v for k, v in before[suffix]['SafeVariables'].items() if k in before[suffix]['EnvironmentNames']}
                env.update(DB_HOST=HOST, DB_PORT='3306', DB_NAME='tcss562_sync_rds_v1', DB_TABLE='payments_raw',
                           DB_SECRET_ARN=arns[role], DB_SECRET_REGION=REGION, DB_SSL_MODE='VERIFY_IDENTITY',
                           TLQ_DB_PROFILE='rds-mysql-v1', TLQ_DB_ROLE=role, TLQ_RDS_EXPECTED_HOST=HOST)
                self.aws('deploy-database-config-' + suffix, ['lambda', 'update-function-configuration', '--function-name', name,
                         '--environment', self.file(suffix + '-rds-env.json', {'Variables': env}), '--revision-id', current['RevisionId'],
                         '--query', CREATE_QUERY], write=True)
                current = self.wait_function(name)
                require({k: current['SafeVariables'][k] for k in env} == env and current['Role'] == before[suffix]['Role']
                        and current['VpcConfig'] == before[suffix]['VpcConfig'], 'CONFIG_RECONCILIATION_MISMATCH')
                target['functions'][suffix]['secretArn'] = arns[role]
            self.save('deployed-' + suffix + '.json', current)
        initialized = self.initialization_result()
        inspection = initialized['inspection']
        sessions = initialized['applicationSessions']
        session = sessions['load']
        require(all(sessions[r][k] == session[k] for r in ROLE_NAMES for k in ['sql_mode', 'character_set_client', 'character_set_connection', 'collation_connection', 'time_zone']), 'APP_SESSIONS_DIFFER')
        settings = {'status': 'APPROVED', 'joeSettingsMatched': True, 'businessRulesCompatible': True,
                    'global': {k: inspection[v] for k, v in {'character_set_server':'character_set_server', 'collation_server':'collation_server',
                        'sql_mode':'global_sql_mode', 'time_zone':'global_time_zone', 'system_time_zone':'system_time_zone',
                        'lower_case_table_names':'lower_case_table_names', 'default_storage_engine':'default_storage_engine'}.items()},
                    'session': {k: session[k] for k in ['character_set_client', 'character_set_connection', 'collation_connection', 'sql_mode', 'time_zone']},
                    'schema': {'character_set': initialized['createdSchema']['characterSet'], 'collation': initialized['createdSchema']['collation']}}
        self.save('rds-target.json', target); self.save('rds-settings.json', settings)
        self.save('settings-approval-scope.json', {'businessCompatibility': 'Approved source business contract and observed local RDS constraints',
                  'joeActualDeployedParametersVerified': False, 'formalBenchmark': False})
        sys.path.insert(0, str(ROOT / 'scripts'))
        import rds_profile
        ready = rds_profile.inspect(target, {k: {'url': v['url']} for k, v in target['functions'].items()},
                                   lambda a: self.aws('deployed-readiness', a))
        rds_profile.load_settings(self.out / 'rds-settings.json')
        self.save('deployment-readiness.json', ready)
        self.save('deploy-complete.json', {'status': 'PASSED'})

    def initialization_result(self):
        if (self.out / 'exact-recovery-complete.json').exists():
            receipt = load(self.out / 'exact-recovery-complete.json')
            path = self.out / 'resumeExactRecovery-response.json'
            require(receipt.get('responseSha256') == digest(path), 'EXACT_RECOVERY_RECEIPT_HASH_MISMATCH')
            result = load(path)
            require(result.get('status') == 'EXACT_RECOVERED' and result.get('stage') == 'COMPLETE'
                    and result.get('initializationId') == self.id and result.get('createdSecretArns') == {}, 'EXACT_RECOVERY_NOT_ACCEPTED')
            require(set(result.get('applicationSecretArns', {})) == {'prepare', 'load', 'query'}
                    and result.get('reusedSecretArns') == result['applicationSecretArns']
                    and result.get('queryCreationReceiptSha256') == receipt.get('queryCreationReceiptSha256'), 'EXACT_RECOVERY_LINEAGE_MISMATCH')
            return dict(result, createdSecretArns=result['applicationSecretArns'])
        if (self.out / 'recovery-complete.json').exists():
            receipt = load(self.out / 'recovery-complete.json')
            path = self.out / 'recover-response.json'
            require(receipt.get('responseSha256') == digest(path), 'RECOVERY_RECEIPT_HASH_MISMATCH')
            result = load(path)
            require(result.get('status') == 'RECOVERED' and result.get('stage') == 'COMPLETE'
                    and result.get('initializationId') == self.id, 'RECOVERY_NOT_ACCEPTED')
            require(set(result.get('createdSecretArns', {})) == {'load', 'query'}
                    and set(result.get('applicationSecretArns', {})) == {'prepare', 'load', 'query'}
                    and result.get('reusedSecretArns', {}).get('prepare') == result['applicationSecretArns']['prepare'],
                    'RECOVERY_SECRET_RECEIPT_MISMATCH')
            # In-memory compatibility view only; preserve original failed initialize files.
            return dict(result, createdSecretArns=result['applicationSecretArns'])
        return load(self.out / 'initialize-response.json')

    def test(self):
        require((self.out / 'deploy-complete.json').exists(), 'DEPLOYMENT_REQUIRED')
        require(not (ROOT / '.local-round.lock').exists(), 'EXISTING_ROUND_LOCK_STOP')
        self.identity('tcss562-dev', 'tlq-dev')
        self.database('target-before-one-round')
        target = load(self.out / 'rds-target.json')
        reference = self.out / 'reference-precheck.json'
        local = subprocess.run([sys.executable, str(ROOT / 'scripts/verify_timing_1k.py'), '--reference-only', '--report', str(reference)],
                               capture_output=True, text=True, cwd=ROOT)
        (self.out / 'reference-precheck.log').write_text(local.stdout + local.stderr)
        require(local.returncode == 0, 'REFERENCE_PRECHECK_FAILED')
        args = ['C:/Program Files/Git/bin/bash.exe', str(ROOT / 'scripts/tlq-round.sh'),
                '--database-profile', 'rds-mysql-v1', '--rds-target-file', self.out.joinpath('rds-target.json').as_posix(),
                '--rds-settings-file', self.out.joinpath('rds-settings.json').as_posix(), '--csv', ROOT.joinpath('test-data/1K_RECORDS.csv').as_posix(),
                '--batch-size', '200', '--auth', 'aws-iam', '--profile', 'tcss562-dev', '--region', REGION, '--timeout-seconds', '60',
                '--prepare-url', target['functions']['prepare-round']['url'], '--transform-url', target['functions']['transform']['url'],
                '--load-url', target['functions']['load']['url'], '--query-url', target['functions']['query']['url'],
                '--jar', APP.joinpath('client-sync-tlq-rds-gp3.jar').as_posix(), '--output-root', self.out.joinpath('runs').as_posix()]
        env = dict(self.process_env, TLQ_PYTHON=sys.executable)
        print('Starting the SINGLE authorized RDS 1K round.', flush=True)
        run = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
        (self.out / 'one-round.stdout.log').write_text(run.stdout, encoding='utf-8')
        (self.out / 'one-round.stderr.log').write_text(run.stderr, encoding='utf-8')
        require(run.returncode == 0, 'ONE_ROUND_FAILED_PRESERVE_LOCK_NO_RETRY')
        runs = list((self.out / 'runs').glob('run-*')); require(len(runs) == 1, 'UNEXPECTED_RUN_COUNT')
        verify = subprocess.run([sys.executable, str(ROOT / 'scripts/verify_timing_1k.py'), '--require-rds', '--run-dir', str(runs[0]),
                                '--report', str(self.out / 'independent-rds-verification.json')], capture_output=True, text=True, cwd=ROOT)
        (self.out / 'independent-verification.log').write_text(verify.stdout + verify.stderr)
        require(verify.returncode == 0, 'INDEPENDENT_VERIFICATION_FAILED_NO_REPEAT')
        self.save('test-complete.json', {'status': 'PASSED', 'runDirectory': str(runs[0])})

    def cleanup(self):
        require((self.out / 'test-complete.json').exists(), 'ACCEPTED_ROUND_REQUIRED_FOR_CLEANUP')
        self.ownership()
        sys.path.insert(0, str(ROOT / 'scripts'))
        import rds_admin_cleanup_plan
        receipt = load(self.out / 'creation-receipt.json')
        plan = rds_admin_cleanup_plan.plan(receipt)
        self.save('cleanup-review.json', plan)
        policies = self.aws('helper-cleanup-policies', ['iam', 'list-role-policies', '--role-name', ROLE])
        require(policies['PolicyNames'] == ['RdsAdminOnceRuntime'], 'HELPER_ROLE_POLICY_DRIFT')
        attached = self.aws('helper-cleanup-attached', ['iam', 'list-attached-role-policies', '--role-name', ROLE])
        require(not attached['AttachedPolicies'], 'HELPER_ATTACHED_POLICY_DRIFT')
        current = self.endpoint(); remove = set(receipt['temporaryEndpointSids'])
        require(remove <= {s.get('Sid') for s in current['Statement']}, 'TEMPORARY_ENDPOINT_STATEMENTS_MISSING')
        original_temp = load(REVIEW / 'endpoint-temporary-additions.REVIEW.json')
        require(all(s in current['Statement'] for s in original_temp), 'TEMPORARY_ENDPOINT_STATEMENT_DRIFT')
        current['Statement'] = [s for s in current['Statement'] if s.get('Sid') not in remove]
        self.set_endpoint(current, 'endpoint-final.json')
        self.aws('delete-owned-helper-function', ['lambda', 'delete-function', '--function-name', FUNCTION], write=True)
        require(self.function(FUNCTION, absent=True) is None, 'HELPER_STILL_PRESENT')
        # Same subnet/SG Hyperplane ENIs are shared by the three existing functions.
        # Never remove those ENIs or wait for shared network resources to disappear.
        self.aws('delete-owned-helper-inline-policy', ['iam', 'delete-role-policy', '--role-name', ROLE,
                 '--policy-name', 'RdsAdminOnceRuntime'], write=True)
        self.aws('delete-owned-helper-role', ['iam', 'delete-role', '--role-name', ROLE], write=True)
        require(self.aws('verify-helper-role-deleted', ['iam', 'get-role', '--role-name', ROLE], absent=('NoSuchEntity',)) is None,
                'HELPER_ROLE_STILL_PRESENT')
        self.database('final-rds-state')
        self.save('cleanup-complete.json', {'status': 'PASSED', 'removedTemporarySids': sorted(remove),
                  'deletedFunction': FUNCTION, 'deletedRole': ROLE, 'logsSecretsOriginalResourcesPreserved': True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['preflight', 'provision', 'resume_provision', 'inspect', 'initialize', 'bind', 'deploy', 'test', 'cleanup'])
    parser.add_argument('--directory', required=True)
    args = parser.parse_args()
    release = Release(args.directory)
    try:
        require(not (release.out / 'STOP.json').exists(), 'EXISTING_STOP_REQUIRES_RECONCILIATION')
        release.packages()
        release.save('phase-' + args.phase + '-started.json', {'phase': args.phase, 'initializationId': release.id}, exclusive=True)
        release.identity('tcss562-admin', 'tcss562-admin')
        getattr(release, args.phase)()
        release.save('phase-' + args.phase + '-complete.json', {'status': 'PASSED'})
        print('PHASE PASSED: ' + args.phase, flush=True)
    except Exception as failure:
        release.save('STOP.json', {'phase': args.phase, 'error': str(failure), 'noAutomaticRetry': True,
                     'noAutomaticRollbackOrCleanup': True, 'time': datetime.datetime.now(datetime.timezone.utc).isoformat()})
        print('STOPPED: ' + str(failure), flush=True)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
