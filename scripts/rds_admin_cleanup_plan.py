"""Produce an ownership-scoped cleanup REVIEW plan. No AWS calls or deletion."""
import argparse
import json
from pathlib import Path
import uuid
import re

FUNCTION = 'arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-rds-admin-once'
ROLE = 'arn:aws:iam::803964124311:role/tcss562-sync-rds-admin-once-role'
ENDPOINT = 'vpce-0af3bbbb027193da6'


def plan(receipt):
    if receipt.get('status') != 'CREATED_WITH_VERIFIED_OWNERSHIP':
        raise ValueError('CREATION_RECEIPT_NOT_VERIFIED')
    initialization_id = receipt['initializationId']
    if str(uuid.UUID(initialization_id)) != initialization_id:
        raise ValueError('INVALID_INITIALIZATION_ID')
    if receipt.get('account') != '803964124311' or receipt.get('region') != 'us-east-2':
        raise ValueError('WRONG_TARGET')
    created = receipt.get('createdResources', [])
    if {item.get('arn') for item in created} != {FUNCTION, ROLE} or len(created) != 2:
        raise ValueError('ONLY_THIS_HELPER_FUNCTION_AND_ROLE_ALLOWED')
    for item in created:
        if (item.get('existedBefore') is not False or item.get('createdByThisRun') is not True
                or item.get('ownershipTag') != initialization_id):
            raise ValueError('MISSING_CREATION_OR_OWNERSHIP_EVIDENCE')
        if item.get('creationRequestId'):
            try:
                uuid.UUID(item['creationRequestId'])
            except (ValueError, TypeError, AttributeError):
                raise ValueError('INVALID_CREATION_REQUEST_ID') from None
        else:
            # AWS CLI strips successful ResponseMetadata. Preserve the real
            # response hash and service identifier instead of inventing a request ID.
            if not re.fullmatch('[a-f0-9]{64}', item.get('creationReceiptSha256', '')):
                raise ValueError('MISSING_CREATION_RECEIPT_HASH')
            identifier = item.get('serviceResourceIdentifier', '')
            if item['arn'] == ROLE:
                if not re.fullmatch('AROA[A-Z0-9]{12,32}', identifier):
                    raise ValueError('INVALID_ROLE_IDENTIFIER')
            else:
                try:
                    uuid.UUID(identifier)
                except (ValueError, TypeError, AttributeError):
                    raise ValueError('INVALID_FUNCTION_REVISION') from None
    short = initialization_id.replace('-', '')
    sids = receipt.get('temporaryEndpointSids')
    expected = ['RdsAdminRead' + short, 'RdsAdminCreate' + short]
    if sids != expected or receipt.get('endpointId') != ENDPOINT:
        raise ValueError('UNKNOWN_ENDPOINT_CHANGES')
    return {'status': 'REVIEW_ONLY_NO_CLOUD_ACTIONS', 'initializationId': initialization_id,
            'mandatoryBeforeAnyWrite': [
                'Re-read exact function/role ownership tags and compare receipt; stop on mismatch or missing resource.',
                'No active helper invocation; accepted initialization/account verification or explicit failure reconciliation.',
                'Re-read current endpoint policy; preserve every statement except exact recorded temporary Sids.',
                'Record current helper policy names and ensure no other resource uses the role; never delete shared ENIs.'],
            'orderedActions': [
                {'action': 'RemoveOnlyRecordedTemporaryEndpointStatements', 'resource': ENDPOINT, 'sids': expected},
                {'action': 'lambda:DeleteFunction', 'resource': FUNCTION},
                {'action': 'WaitForLambdaServiceENICleanupWithoutDeletingSharedNetworkResources', 'resource': FUNCTION},
                {'action': 'iam:DeleteRolePolicy', 'resource': ROLE, 'policyName': 'RdsAdminOnceRuntime'},
                {'action': 'iam:DeleteRole', 'resource': ROLE}],
            'preserve': ['all original resources including tcss562-sync-init', 'tlq and isolated databases/tables/users',
                         'three application Secrets and managed master Secret', 'permanent application Secret permissions',
                         'old Aurora/code/configuration/locks/reports', 'helper log group and safe evidence',
                         'shared ENIs/subnets/security groups/endpoint/keys'],
            'automaticExecution': False, 'automaticCleanupAfterFailure': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = plan(json.loads(args.receipt.read_text(encoding='utf-8')))
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
