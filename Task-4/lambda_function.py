import os
import boto3
import logging
from datetime import datetime, timezone, timedelta

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    AWS Lambda function to:
    1. Create a snapshot for a specified EBS volume.
    2. List and delete snapshots for that volume tagged with 'CreatedBy=Lambda-Backup' that are older than 30 days.
    """
    # 1. Retrieve the target EBS Volume ID from environment variables
    volume_id = os.environ.get('VOLUME_ID')
    
    if not volume_id:
        logger.error("Environment variable 'VOLUME_ID' is not set.")
        raise ValueError("Missing 'VOLUME_ID' environment variable configuration.")
        
    # 2. Initialize the Boto3 EC2 client
    ec2 = boto3.client('ec2')
    
    # ------------------ Step 1: Create EBS Snapshot ------------------
    logger.info(f"Initiating automated snapshot for EBS Volume: {volume_id}...")
    try:
        snapshot = ec2.create_snapshot(
            VolumeId=volume_id,
            Description=f"Automated backup of volume {volume_id} by Lambda EBS Backup Manager"
        )
        new_snapshot_id = snapshot['SnapshotId']
        logger.info(f"Successfully created Snapshot: {new_snapshot_id} for Volume: {volume_id}")
    except Exception as e:
        logger.error(f"Failed to create snapshot for volume {volume_id}: {str(e)}")
        raise e
        
    # Tag the snapshot to identify it as an automated backup during future cleanups
    try:
        ec2.create_tags(
            Resources=[new_snapshot_id],
            Tags=[
                {
                    'Key': 'CreatedBy',
                    'Value': 'Lambda-Backup'
                }
            ]
        )
        logger.info(f"Tagged snapshot {new_snapshot_id} with 'CreatedBy=Lambda-Backup'.")
    except Exception as e:
        logger.warning(f"Failed to tag snapshot {new_snapshot_id}: {str(e)}. Cleanup will still proceed.")

    # ------------------ Step 2: Clean Up Old Snapshots ------------------
    logger.info("Starting automated cleanup of snapshots older than 30 days...")
    now = datetime.now(timezone.utc)
    cutoff_date = now - timedelta(days=30)
    logger.info(f"Cutoff Date (snapshots older than this will be deleted): {cutoff_date}")
    
    try:
        # Retrieve all self-owned snapshots for the target volume tagged with CreatedBy=Lambda-Backup
        snapshots_response = ec2.describe_snapshots(
            Filters=[
                {
                    'Name': 'volume-id',
                    'Values': [volume_id]
                },
                {
                    'Name': 'tag:CreatedBy',
                    'Values': ['Lambda-Backup']
                }
            ],
            OwnerIds=['self']
        )
    except Exception as e:
        logger.error(f"Failed to describe snapshots for volume {volume_id}: {str(e)}")
        raise e
        
    deleted_snapshots = []
    
    for snap in snapshots_response.get('Snapshots', []):
        snapshot_id = snap['SnapshotId']
        start_time = snap['StartTime']
        
        # Check if the snapshot is older than the 30-day cutoff date
        if start_time < cutoff_date:
            logger.info(f"Found old snapshot {snapshot_id} (Created at: {start_time}). Initiating deletion...")
            try:
                ec2.delete_snapshot(SnapshotId=snapshot_id)
                logger.info(f"Successfully deleted old Snapshot: {snapshot_id}")
                deleted_snapshots.append(snapshot_id)
            except Exception as e:
                # Log error and continue loop to process other snapshots
                logger.error(f"Failed to delete old Snapshot {snapshot_id}: {str(e)}")
                
    logger.info(f"Snapshot cleanup complete. Total deleted: {len(deleted_snapshots)}")
    
    return {
        'statusCode': 200,
        'body': {
            'message': 'EBS volume backup and cleanup completed.',
            'volume_id': volume_id,
            'created_snapshot_id': new_snapshot_id,
            'deleted_snapshots_count': len(deleted_snapshots),
            'deleted_snapshots': deleted_snapshots
        }
    }
