import unittest
from unittest.mock import patch, MagicMock
import sys
import os
from botocore.exceptions import ClientError

# Add current directory to path so test can import lambda_function
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from lambda_function import lambda_handler

class TestS3EncryptionAuditLambda(unittest.TestCase):

    @patch('boto3.client')
    def test_lambda_handler_finds_unencrypted_buckets(self, mock_boto_client):
        mock_s3 = MagicMock()
        mock_boto_client.return_value = mock_s3
        
        # 1. Mock list_buckets to return two buckets
        mock_s3.list_buckets.return_value = {
            'Buckets': [
                {'Name': 'encrypted-bucket-1'},
                {'Name': 'unencrypted-bucket-2'}
            ]
        }
        
        # Create a ServerSideEncryptionConfigurationNotFoundError client error
        error_response = {
            'Error': {
                'Code': 'ServerSideEncryptionConfigurationNotFoundError',
                'Message': 'The server side encryption configuration was not found'
            }
        }
        client_error = ClientError(error_response, 'GetBucketEncryption')
        
        # 2. Mock get_bucket_encryption:
        # First call (encrypted-bucket-1) succeeds
        # Second call (unencrypted-bucket-2) throws ClientError
        mock_s3.get_bucket_encryption.side_effect = [
            {'ServerSideEncryptionConfiguration': {}}, # encrypted-bucket-1 response
            client_error                               # unencrypted-bucket-2 exception
        ]
        
        # Run handler
        response = lambda_handler(None, None)
        
        # Verify listing called
        mock_s3.list_buckets.assert_called_once()
        
        # Verify encryption checked for both
        self.assertEqual(mock_s3.get_bucket_encryption.call_count, 2)
        mock_s3.get_bucket_encryption.assert_any_call(Bucket='encrypted-bucket-1')
        mock_s3.get_bucket_encryption.assert_any_call(Bucket='unencrypted-bucket-2')
        
        # Verify result contains the unencrypted bucket
        self.assertEqual(response['statusCode'], 200)
        self.assertEqual(response['body']['total_buckets_audited'], 2)
        self.assertEqual(response['body']['unencrypted_buckets_count'], 1)
        self.assertEqual(response['body']['unencrypted_buckets'], ['unencrypted-bucket-2'])

    @patch('boto3.client')
    def test_lambda_handler_all_buckets_encrypted(self, mock_boto_client):
        mock_s3 = MagicMock()
        mock_boto_client.return_value = mock_s3
        
        mock_s3.list_buckets.return_value = {
            'Buckets': [
                {'Name': 'encrypted-bucket-a'}
            ]
        }
        mock_s3.get_bucket_encryption.return_value = {'ServerSideEncryptionConfiguration': {}}
        
        response = lambda_handler(None, None)
        
        self.assertEqual(response['statusCode'], 200)
        self.assertEqual(response['body']['unencrypted_buckets_count'], 0)
        self.assertEqual(response['body']['unencrypted_buckets'], [])

    @patch('boto3.client')
    def test_lambda_handler_list_buckets_fails(self, mock_boto_client):
        mock_s3 = MagicMock()
        mock_boto_client.return_value = mock_s3
        
        # list_buckets raises an generic Exception
        mock_s3.list_buckets.side_effect = Exception("AWS API Connection Timeout")
        
        with self.assertRaises(Exception) as context:
            lambda_handler(None, None)
        self.assertIn("AWS API Connection Timeout", str(context.exception))

if __name__ == '__main__':
    unittest.main()
