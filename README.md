# AWS Serverless Architecture using AWS Lambda and Boto3

This repository contains serverless automation assignments utilizing AWS Lambda, Python 3, and Boto3 (the AWS SDK for Python). Each assignment is structured inside its own directory containing the code, local mock tests, and detailed setup guides.

---

## Table of Contents

- [Task 1: Automated EC2 Instance Management](#task-1-automated-ec2-instance-management)
- [Task 2: Automated S3 Bucket Cleanup](#task-2-automated-s3-bucket-cleanup)
- [Task 3: Monitor Unencrypted S3 Buckets](#task-3-monitor-unencrypted-s3-buckets)
- [Task 4: Automated EBS Snapshot and Cleanup](#task-4-automated-ebs-snapshot-and-cleanup)
- [Local Development and Testing](#local-development-and-testing)

---

## Task 1: Automated EC2 Instance Management

### Objective
Automate the stopping and starting of AWS EC2 instances based on their resource tags:
- **Stop**: Any running instance tagged with `Action = Auto-Stop` is stopped.
- **Start**: Any stopped instance tagged with `Action = Auto-Start` is started.

### Repository Links
* **Implementation Code**: [Task-1/lambda_function.py](./Task-1/lambda_function.py)
* **Unit Test Suite**: [Task-1/test_lambda_function.py](./Task-1/test_lambda_function.py)
* **Detailed Task Guide**: [Task-1/README.md](./Task-1/README.md)

### Key Boto3 Operations Used
- `boto3.client('ec2')`: Initializes connection to the EC2 service.
- `describe_instances(Filters=...)`: Queries instances using key-value filters for tags (`tag:Action`) and instance state (`instance-state-name`).
- `stop_instances(InstanceIds=[...])`: Shuts down the matching running instances.
- `start_instances(InstanceIds=[...])`: Powers on the matching stopped instances.

---

## Task 2: Automated S3 Bucket Cleanup

### Objective
Automatically delete objects (files) in a specific S3 bucket that were last modified more than 30 days ago, reducing storage costs.

### Repository Links
* **Implementation Code**: [Task-2/lambda_function.py](./Task-2/lambda_function.py)
* **Unit Test Suite**: [Task-2/test_lambda_function.py](./Task-2/test_lambda_function.py)
* **Detailed Task Guide & Code Explanations**: [Task-2/README.md](./Task-2/README.md)

### Key Boto3 Operations Used
- `boto3.client('s3')`: Initializes connection to the S3 service.
- `get_paginator('list_objects_v2')`: Retrieves objects in pages of up to 1000 items, handling large S3 buckets efficiently.
- `delete_objects(Bucket=..., Delete={'Objects': [...]})`: Deletes files in batches (up to 1000 items per request) to optimize API calls.

---

## Task 3: Monitor Unencrypted S3 Buckets

### Objective
Enhance AWS security posture by automatically auditing all S3 buckets and listing/logging any bucket that does not have Server-Side Encryption (SSE) enabled.

### Repository Links
* **Implementation Code**: [Task-3/lambda_function.py](./Task-3/lambda_function.py)
* **Unit Test Suite**: [Task-3/test_lambda_function.py](./Task-3/test_lambda_function.py)
* **Detailed Task Guide & Flowcharts**: [Task-3/README.md](./Task-3/README.md)

### Key Boto3 Operations Used
- `boto3.client('s3')`: Initializes connection to the S3 service.
- `list_buckets()`: Lists all S3 buckets belonging to the AWS account.
- `get_bucket_encryption(Bucket=...)`: Queries the server-side encryption status of a specific S3 bucket. Catches `ServerSideEncryptionConfigurationNotFoundError` to identify unencrypted buckets.

---

## Task 4: Automated EBS Snapshot and Cleanup

### Objective
Automate the backup process for EBS volumes by creating daily snapshots and deleting older snapshots that exceed a 30-day retention policy to optimize block storage costs.

### Repository Links
* **Implementation Code**: [Task-4/lambda_function.py](./Task-4/lambda_function.py)
* **Unit Test Suite**: [Task-4/test_lambda_function.py](./Task-4/test_lambda_function.py)
* **Detailed Task Guide & Flowcharts**: [Task-4/README.md](./Task-4/README.md)

### Key Boto3 Operations Used
- `boto3.client('ec2')`: Initializes connection to the EC2 service.
- `create_snapshot(VolumeId=...)`: Creates a new point-in-time snapshot backup for the specified EBS volume.
- `create_tags(Resources=..., Tags=...)`: Tags snapshots with `CreatedBy=Lambda-Backup` to track automated backups.
- `describe_snapshots(Filters=..., OwnerIds=['self'])`: Retrieves self-owned snapshots for the volume, filtered by our custom tag.
- `delete_snapshot(SnapshotId=...)`: Deletes older expired snapshots.

---

## Local Development and Testing

All tasks are equipped with local mock tests using Python's `unittest.mock` framework to test function logic without making real AWS API calls.

### Run Task 1 Tests:
```bash
python3 Task-1/test_lambda_function.py
```

### Run Task 2 Tests:
```bash
python3 Task-2/test_lambda_function.py
```

### Run Task 3 Tests:
```bash
python3 Task-3/test_lambda_function.py
```

### Run Task 4 Tests:
```bash
python3 Task-4/test_lambda_function.py
```
