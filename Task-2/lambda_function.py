import os
import boto3
import logging
from datetime import datetime, timezone, timedelta

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    AWS Lambda function to delete objects in a specific S3 bucket older than 30 days.
    """
    # 1. Retrieve the target S3 bucket name from environment variables
    bucket_name = os.environ.get('BUCKET_NAME')
    
    if not bucket_name:
        logger.error("Environment variable 'BUCKET_NAME' is not set.")
        raise ValueError("Missing 'BUCKET_NAME' environment variable configuration.")
        
    # 2. Initialize the Boto3 S3 client
    s3 = boto3.client('s3')
    
    # 3. Calculate the date threshold (30 days ago from now, timezone-aware in UTC)
    now = datetime.now(timezone.utc)
    cutoff_date = now - timedelta(days=30)
    logger.info(f"Target Bucket: {bucket_name}")
    logger.info(f"Cutoff Date (objects older than this will be deleted): {cutoff_date}")
    
    # 4. List all objects in the S3 bucket using a paginator to handle large buckets
    paginator = s3.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket=bucket_name)
    
    delete_keys = []
    
    # 5. Iterate through pagination pages and inspect each object's last modified time
    for page in pages:
        # Check if bucket contains any objects
        if 'Contents' in page:
            for obj in page['Contents']:
                last_modified = obj['LastModified']
                # If the object is older than the 30-day cutoff, add to deletion list
                if last_modified < cutoff_date:
                    delete_keys.append({'Key': obj['Key']})
                    logger.info(f"Marked for deletion: {obj['Key']} (Last Modified: {last_modified})")

    # 6. Delete objects in batches of up to 1000 objects if any were found
    deleted_objects_count = 0
    if delete_keys:
        logger.info(f"Found {len(delete_keys)} object(s) older than 30 days. Initiating deletion...")
        
        # S3 delete_objects API allows deleting up to 1000 keys per request
        for i in range(0, len(delete_keys), 1000):
            chunk = delete_keys[i:i+1000]
            try:
                response = s3.delete_objects(
                    Bucket=bucket_name,
                    Delete={'Objects': chunk}
                )
                # Print/log the names of deleted objects for logging/audit purposes
                for deleted in response.get('Deleted', []):
                    logger.info(f"Deleted successfully: {deleted['Key']}")
                    deleted_objects_count += 1
            except Exception as e:
                logger.error(f"Error occurred during batch deletion chunk: {str(e)}")
                raise e
    else:
        logger.info("No objects older than 30 days were found in the bucket.")

    # Return status and execution summary
    return {
        'statusCode': 200,
        'body': {
            'message': 'S3 bucket cleanup completed.',
            'bucket': bucket_name,
            'deleted_objects_count': deleted_objects_count
        }
    }
