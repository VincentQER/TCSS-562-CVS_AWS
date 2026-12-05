"""Cleanup scope is tested with synthetic receipts only; no AWS calls."""
import copy
import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location('cleanup', Path(__file__).resolve().parents[1] / 'rds_admin_cleanup_plan.py')
CLEANUP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CLEANUP)


class CleanupPlanTests(unittest.TestCase):
    def receipt(self):
        initialization_id = '5e6b89e2-135f-4fea-a194-e9b386be5880'
        short = initialization_id.replace('-', '')
        return {'status': 'CREATED_WITH_VERIFIED_OWNERSHIP', 'initializationId': initialization_id, 'account': '803964124311', 'region': 'us-east-2',
                'createdResources': [{'arn': arn, 'existedBefore': False, 'createdByThisRun': True,
                                      'creationRequestId': '984619bf-6f9f-4306-b015-21f357e23406', 'ownershipTag': initialization_id}
                                     for arn in [CLEANUP.FUNCTION, CLEANUP.ROLE]],
                'endpointId': CLEANUP.ENDPOINT,
                'temporaryEndpointSids': ['RdsAdminRead' + short, 'RdsAdminCreate' + short]}

    def test_only_new_owned_function_and_role_are_deletion_targets(self):
        result = CLEANUP.plan(self.receipt())
        targets = [a['resource'] for a in result['orderedActions'] if a['action'].endswith('DeleteFunction') or a['action'].endswith('DeleteRole')]
        self.assertEqual([CLEANUP.FUNCTION, CLEANUP.ROLE], targets)
        self.assertFalse(result['automaticExecution'])
        self.assertTrue(result['mandatoryBeforeAnyWrite'])

    def test_preexisting_unknown_or_unowned_resources_are_rejected(self):
        for key, value in [('existedBefore', True), ('createdByThisRun', False), ('ownershipTag', 'other'), ('creationRequestId', '')]:
            receipt = self.receipt()
            receipt['createdResources'][0][key] = value
            with self.assertRaises(ValueError): CLEANUP.plan(receipt)
        receipt = self.receipt()
        receipt['createdResources'][0]['arn'] = CLEANUP.FUNCTION.replace('rds-admin-once', 'init')
        with self.assertRaises(ValueError): CLEANUP.plan(receipt)

    def test_unrecorded_endpoint_statement_or_wrong_account_cannot_be_removed(self):
        for change in [{'temporaryEndpointSids': ['AllowV2PrepareOwnSecretOnly']}, {'endpointId': 'other'}, {'account': 'other'}, {'status': 'PENDING'}]:
            receipt = self.receipt(); receipt.update(change)
            with self.assertRaises(ValueError): CLEANUP.plan(receipt)

    def test_cli_receipt_uses_real_hash_and_service_identifiers_without_fabricated_request_id(self):
        receipt = self.receipt()
        for item in receipt['createdResources']:
            item.pop('creationRequestId')
            item['creationReceiptSha256'] = 'a' * 64
            item['serviceResourceIdentifier'] = ('AROA' + 'A' * 17 if item['arn'] == CLEANUP.ROLE
                                                 else '984619bf-6f9f-4306-b015-21f357e23406')
        self.assertFalse(CLEANUP.plan(receipt)['automaticExecution'])
        receipt['createdResources'][0]['creationReceiptSha256'] = ''
        with self.assertRaises(ValueError): CLEANUP.plan(receipt)


if __name__ == '__main__': unittest.main()
