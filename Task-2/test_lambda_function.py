import unittest
from unittest.mock import patch, MagicMock
import sys
import os
from datetime import datetime, timezone, timedelta

# Add current directory to path so test can import lambda_function
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from lambda_function import lambda_handler

class TestS3CleanupLambda(unittest.TestCase):

    @patch.dict(os.environ, {"BUCKET_NAME": "test-cleanup-bucket"})
    @patch('boto3.client')
    def test_lambda_handler_deletes_old_objects(self, mock_boto_client):
        mock_s3 = MagicMock()
        mock_boto_client.return_value = mock_s3
        
        # Configure mock page objects
        now = datetime.now(timezone.utc)
        old_date = now - timedelta(days=31)
        new_date = now - timedelta(days=15)
        
        # Mock the paginator and return values
        mock_paginator = MagicMock()
        mock_s3.get_paginator.return_value = mock_paginator
        mock_paginator.paginate.return_value = [
            {
                'Contents': [
                    {'Key': 'old_file.txt', 'LastModified': old_date},
                    {'Key': 'new_file.txt', 'LastModified': new_date}
                ]
            }
        ]
        
        # Mock delete_objects response
        mock_s3.delete_objects.return_value = {
            'Deleted': [{'Key': 'old_file.txt'}]
        }
        
        # Run handler
        response = lambda_handler(None, None)
        
        # Verify paginator was called with correct bucket
        mock_s3.get_paginator.assert_called_once_with('list_objects_v2')
        mock_paginator.paginate.assert_called_once_with(Bucket='test-cleanup-bucket')
        
        # Verify only the old file was deleted
        mock_s3.delete_objects.assert_called_once_with(
            Bucket='test-cleanup-bucket',
            Delete={'Objects': [{'Key': 'old_file.txt'}]}
        )
        
        # Verify response structure
        self.assertEqual(response['statusCode'], 200)
        self.assertEqual(response['body']['deleted_objects_count'], 1)
        self.assertEqual(response['body']['bucket'], 'test-cleanup-bucket')

    @patch.dict(os.environ, {"BUCKET_NAME": "test-cleanup-bucket"})
    @patch('boto3.client')
    def test_lambda_handler_no_old_objects(self, mock_boto_client):
        mock_s3 = MagicMock()
        mock_boto_client.return_value = mock_s3
        
        now = datetime.now(timezone.utc)
        new_date = now - timedelta(days=5)
        
        mock_paginator = MagicMock()
        mock_s3.get_paginator.return_value = mock_paginator
        mock_paginator.paginate.return_value = [
            {
                'Contents': [
                    {'Key': 'new_file.txt', 'LastModified': new_date}
                ]
            }
        ]
        
        # Run handler
        response = lambda_handler(None, None)
        
        # Verify no deletion operations were triggered
        mock_s3.delete_objects.assert_not_called()
        self.assertEqual(response['statusCode'], 200)
        self.assertEqual(response['body']['deleted_objects_count'], 0)

    @patch.dict(os.environ, {}, clear=True)
    def test_lambda_handler_missing_env_var(self):
        # Run handler and verify it raises ValueError when BUCKET_NAME is not set
        with self.assertRaises(ValueError) as context:
            lambda_handler(None, None)
        self.assertIn("Missing 'BUCKET_NAME'", str(context.exception))

if __name__ == '__main__':
    unittest.main()
