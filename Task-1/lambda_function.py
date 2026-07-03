import boto3
import logging

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    AWS Lambda function to manage EC2 instances based on Action tags.
    - Instances tagged with key 'Action' and value 'Auto-Stop' will be stopped.
    - Instances tagged with key 'Action' and value 'Auto-Start' will be started.
    """
    # Initialize the Boto3 EC2 client
    ec2 = boto3.client('ec2')
    
    logger.info("Starting automated EC2 instance management based on tags...")
    
    # ------------------ Process Auto-Stop Instances ------------------
    # Filter for instances tagged with Action=Auto-Stop that are currently running
    stop_filters = [
        {
            'Name': 'tag:Action',
            'Values': ['Auto-Stop']
        },
        {
            'Name': 'instance-state-name',
            'Values': ['running']
        }
    ]
    
    logger.info("Searching for running instances tagged with 'Action=Auto-Stop'...")
    stop_response = ec2.describe_instances(Filters=stop_filters)
    
    instances_to_stop = []
    for reservation in stop_response.get('Reservations', []):
        for instance in reservation.get('Instances', []):
            instances_to_stop.append(instance['InstanceId'])
            
    if instances_to_stop:
        logger.info(f"Found {len(instances_to_stop)} running instance(s) to stop: {instances_to_stop}")
        try:
            stop_result = ec2.stop_instances(InstanceIds=instances_to_stop)
            stopping_instances = [inst['InstanceId'] for inst in stop_result.get('StoppingInstances', [])]
            logger.info(f"Successfully initiated stop for instances: {stopping_instances}")
        except Exception as e:
            logger.error(f"Error stopping instances {instances_to_stop}: {str(e)}")
            raise e
    else:
        logger.info("No running instances found with tag 'Action=Auto-Stop'.")

    # ------------------ Process Auto-Start Instances ------------------
    # Filter for instances tagged with Action=Auto-Start that are currently stopped
    start_filters = [
        {
            'Name': 'tag:Action',
            'Values': ['Auto-Start']
        },
        {
            'Name': 'instance-state-name',
            'Values': ['stopped']
        }
    ]
    
    logger.info("Searching for stopped instances tagged with 'Action=Auto-Start'...")
    start_response = ec2.describe_instances(Filters=start_filters)
    
    instances_to_start = []
    for reservation in start_response.get('Reservations', []):
        for instance in reservation.get('Instances', []):
            instances_to_start.append(instance['InstanceId'])
            
    if instances_to_start:
        logger.info(f"Found {len(instances_to_start)} stopped instance(s) to start: {instances_to_start}")
        try:
            start_result = ec2.start_instances(InstanceIds=instances_to_start)
            starting_instances = [inst['InstanceId'] for inst in start_result.get('StartingInstances', [])]
            logger.info(f"Successfully initiated start for instances: {starting_instances}")
        except Exception as e:
            logger.error(f"Error starting instances {instances_to_start}: {str(e)}")
            raise e
    else:
        logger.info("No stopped instances found with tag 'Action=Auto-Start'.")

    return {
        'statusCode': 200,
        'body': {
            'message': 'Automated instance management execution completed.',
            'stopped_instances': instances_to_stop,
            'started_instances': instances_to_start
        }
    }
