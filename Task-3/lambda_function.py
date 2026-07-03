import boto3
import logging
from botocore.exceptions import ClientError

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    AWS Lambda function to audit S3 buckets and identify those without Server-Side Encryption (SSE) enabled.
    """
    # 1. Initialize the Boto3 S3 client
    s3 = boto3.client('s3')
    
    logger.info("Starting S3 bucket encryption auditing...")
    
    try:
        # 2. List all S3 buckets in the AWS account
        response = s3.list_buckets()
    except Exception as e:
        logger.error(f"Failed to list S3 buckets: {str(e)}")
        raise e
        
    buckets = response.get('Buckets', [])
    logger.info(f"Total buckets found to audit: {len(buckets)}")
    
    unencrypted_buckets = []
    
    # 3. Iterate through each bucket and audit its encryption status
    for bucket in buckets:
        bucket_name = bucket['Name']
        try:
            # Check for server-side encryption configuration
            s3.get_bucket_encryption(Bucket=bucket_name)
            logger.info(f"Bucket '{bucket_name}' has Server-Side Encryption (SSE) configured.")
        except ClientError as e:
            # If encryption is not configured, S3 returns a 404 ClientError (ServerSideEncryptionConfigurationNotFoundError)
            error_code = e.response['Error']['Code']
            if error_code == 'ServerSideEncryptionConfigurationNotFoundError':
                logger.warning(f"Unencrypted S3 Bucket Detected: '{bucket_name}' (No SSE configuration)")
                unencrypted_buckets.append(bucket_name)
            else:
                # Log other client errors (e.g. AccessDenied due to region restriction or IAM permissions)
                logger.error(f"Could not retrieve encryption status for bucket '{bucket_name}': {str(e)}")
                
    # 4. Print the final log summary listing all unencrypted S3 buckets
    if unencrypted_buckets:
        logger.warning(f"Audit Complete. Found {len(unencrypted_buckets)} unencrypted bucket(s): {unencrypted_buckets}")
    else:
        logger.info("Audit Complete. All S3 buckets are successfully encrypted!")
        
    return {
        'statusCode': 200,
        'body': {
            'message': 'S3 encryption audit completed.',
            'total_buckets_audited': len(buckets),
            'unencrypted_buckets_count': len(unencrypted_buckets),
            'unencrypted_buckets': unencrypted_buckets
        }
    }
