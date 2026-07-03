import unittest
from unittest.mock import patch, MagicMock
import sys
import os
from datetime import datetime, timezone, timedelta

# Add current directory to path so test can import lambda_function
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from lambda_function import lambda_handler

class TestEBSBackupLambda(unittest.TestCase):

    @patch.dict(os.environ, {"VOLUME_ID": "vol-0123456789abcdef0"})
    @patch('boto3.client')
    def test_lambda_handler_creates_and_cleans_snapshots(self, mock_boto_client):
        mock_ec2 = MagicMock()
        mock_boto_client.return_value = mock_ec2
        
        # Configure mock return values
        mock_ec2.create_snapshot.return_value = {
            'SnapshotId': 'snap-newbackup123'
        }
        
        now = datetime.now(timezone.utc)
        old_date = now - timedelta(days=32)
        new_date = now - timedelta(days=5)
        
        # Mock describe_snapshots
        mock_ec2.describe_snapshots.return_value = {
            'Snapshots': [
                {
                    'SnapshotId': 'snap-oldexpired987',
                    'StartTime': old_date
                },
                {
                    'SnapshotId': 'snap-recentbackup456',
                    'StartTime': new_date
                }
            ]
        }
        
        # Run handler
        response = lambda_handler(None, None)
        
        # 1. Verify client was created
        mock_boto_client.assert_called_once_with('ec2')
        
        # 2. Verify create_snapshot was called with correct parameters
        mock_ec2.create_snapshot.assert_called_once_with(
            VolumeId='vol-0123456789abcdef0',
            Description='Automated backup of volume vol-0123456789abcdef0 by Lambda EBS Backup Manager'
        )
        
        # 3. Verify tagging of new snapshot
        mock_ec2.create_tags.assert_called_once_with(
            Resources=['snap-newbackup123'],
            Tags=[{'Key': 'CreatedBy', 'Value': 'Lambda-Backup'}]
        )
        
        # 4. Verify describe_snapshots filters
        mock_ec2.describe_snapshots.assert_called_once_with(
            Filters=[
                {'Name': 'volume-id', 'Values': ['vol-0123456789abcdef0']},
                {'Name': 'tag:CreatedBy', 'Values': ['Lambda-Backup']}
            ],
            OwnerIds=['self']
        )
        
        # 5. Verify only the old snapshot was deleted
        mock_ec2.delete_snapshot.assert_called_once_with(SnapshotId='snap-oldexpired987')
        
        # 6. Verify return values
        self.assertEqual(response['statusCode'], 200)
        self.assertEqual(response['body']['volume_id'], 'vol-0123456789abcdef0')
        self.assertEqual(response['body']['created_snapshot_id'], 'snap-newbackup123')
        self.assertEqual(response['body']['deleted_snapshots_count'], 1)
        self.assertEqual(response['body']['deleted_snapshots'], ['snap-oldexpired987'])

    @patch.dict(os.environ, {}, clear=True)
    def test_lambda_handler_missing_env_var(self):
        # Run handler and verify it raises ValueError when VOLUME_ID is not set
        with self.assertRaises(ValueError) as context:
            lambda_handler(None, None)
        self.assertIn("Missing 'VOLUME_ID'", str(context.exception))

if __name__ == '__main__':
    unittest.main()
