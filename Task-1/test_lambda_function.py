import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Add current directory to path so test can import lambda_function
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from lambda_function import lambda_handler

class TestEC2LambdaFunction(unittest.TestCase):

    @patch('boto3.client')
    def test_lambda_handler_success(self, mock_boto_client):
        # Setup mock EC2 client
        mock_ec2 = MagicMock()
        mock_boto_client.return_value = mock_ec2
        
        # Mock describe_instances responses
        # First call is for Auto-Stop, second call is for Auto-Start
        mock_ec2.describe_instances.side_effect = [
            # Auto-Stop response
            {
                'Reservations': [
                    {
                        'Instances': [
                            {'InstanceId': 'i-0123456789abcdef0'}
                        ]
                    }
                ]
            },
            # Auto-Start response
            {
                'Reservations': [
                    {
                        'Instances': [
                            {'InstanceId': 'i-fedcba9876543210f'}
                        ]
                    }
                ]
            }
        ]
        
        # Mock stop_instances and start_instances responses
        mock_ec2.stop_instances.return_value = {
            'StoppingInstances': [{'InstanceId': 'i-0123456789abcdef0'}]
        }
        mock_ec2.start_instances.return_value = {
            'StartingInstances': [{'InstanceId': 'i-fedcba9876543210f'}]
        }
        
        # Run handler
        response = lambda_handler(None, None)
        
        # Verify describe_instances calls
        self.assertEqual(mock_ec2.describe_instances.call_count, 2)
        
        # Verify stopping
        mock_ec2.stop_instances.assert_called_once_with(InstanceIds=['i-0123456789abcdef0'])
        
        # Verify starting
        mock_ec2.start_instances.assert_called_once_with(InstanceIds=['i-fedcba9876543210f'])
        
        # Verify returned JSON response
        self.assertEqual(response['statusCode'], 200)
        self.assertEqual(response['body']['stopped_instances'], ['i-0123456789abcdef0'])
        self.assertEqual(response['body']['started_instances'], ['i-fedcba9876543210f'])

    @patch('boto3.client')
    def test_lambda_handler_no_action_needed(self, mock_boto_client):
        # Setup mock EC2 client
        mock_ec2 = MagicMock()
        mock_boto_client.return_value = mock_ec2
        
        # Return empty list of instances for both describe calls
        mock_ec2.describe_instances.return_value = {'Reservations': []}
        
        # Run handler
        response = lambda_handler(None, None)
        
        # Verify no start/stop calls were made
        mock_ec2.stop_instances.assert_not_called()
        mock_ec2.start_instances.assert_not_called()
        
        # Verify return value
        self.assertEqual(response['statusCode'], 200)
        self.assertEqual(response['body']['stopped_instances'], [])
        self.assertEqual(response['body']['started_instances'], [])

    @patch('boto3.client')
    def test_lambda_handler_exception_handling(self, mock_boto_client):
        # Setup mock EC2 client
        mock_ec2 = MagicMock()
        mock_boto_client.return_value = mock_ec2
        
        # Mock Auto-Stop response to contain an instance, but stop_instances raises Exception
        mock_ec2.describe_instances.return_value = {
            'Reservations': [
                {
                    'Instances': [
                        {'InstanceId': 'i-fail'}
                    ]
                }
            ]
        }
        mock_ec2.stop_instances.side_effect = Exception("AWS API Error")
        
        # Run handler and verify exception is propagated
        with self.assertRaises(Exception):
            lambda_handler(None, None)

if __name__ == '__main__':
    unittest.main()
