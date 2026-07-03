# Task 4: Automatic EBS Snapshot and Cleanup Using AWS Lambda and Boto3

## Objective
This task implements an automated backup and retention system for Amazon Elastic Block Store (EBS) volumes. The AWS Lambda function creates a point-in-time snapshot for a specified EBS volume and automatically cleans up (deletes) any snapshots of that volume tagged with `CreatedBy=Lambda-Backup` that are older than 30 days, optimizing storage costs.

---

## Architecture & Flowchart

### High-Level Architecture Diagram
The workflow interaction between Amazon CloudWatch / EventBridge, AWS Lambda, IAM permissions, and EC2 EBS volumes:

```mermaid
graph TD
    Trigger([EventBridge Schedule / Test Event]) --> Lambda[AWS Lambda Function]
    Lambda -->|Reads| Env[Environment Variable: VOLUME_ID]
    Lambda -->|Assumes| Role[IAM Execution Role]
    Lambda -->|Creates & Deletes Snapshots| EC2[Amazon EBS Service]
    
    subgraph Amazon EBS
        V1[Target EBS Volume] -->|Generates| S_New[New Backup Snapshot<br>Tag: CreatedBy=Lambda-Backup]
        S_Old[Old Backup Snapshot<br>Age: >30 Days] -->|Deleted by Lambda| Trash[Deleted]
        S_Manual[Manual Snapshot<br>No Tag] -->|Ignored / Kept| EBS_Safe[Retained]
    end
    
    Role -->|Grants ec2:CreateSnapshot, ec2:DescribeSnapshots, ec2:DeleteSnapshot| EC2
```

### Control Flow Flowchart
The execution flow within the Lambda handler:

```mermaid
flowchart TD
    Start([1. Trigger Lambda]) --> RetrieveEnv[2. Retrieve VOLUME_ID from Environment]
    RetrieveEnv --> CheckEnv{3. Is VOLUME_ID set?}
    
    CheckEnv -->|No| RaiseError[4. Log Error & Raise ValueError]
    CheckEnv -->|Yes| InitClient[5. Initialize Boto3 EC2 Client]
    
    InitClient --> CreateSnap[6. Call EC2: create_snapshot for target Volume]
    CreateSnap --> TagSnap[7. Call EC2: create_tags with CreatedBy=Lambda-Backup]
    
    TagSnap --> CalcCutoff[8. Calculate 30-Day Cutoff Datetime in UTC]
    CalcCutoff --> QuerySnapshots[9. Call EC2: describe_snapshots for volume-id & tag]
    
    QuerySnapshots --> LoopSnapshots{10. Loop: For Each Snapshot}
    LoopSnapshots -->|Snapshot remaining| CheckAge{11. Snapshot StartTime < Cutoff?}
    LoopSnapshots -->|No more snapshots| LogSummary[12. Log Summary: Total deleted snapshots] --> ReturnResponse
    
    CheckAge -->|Yes| DeleteSnap[13. Call EC2: delete_snapshot]
    DeleteSnap -->|Success| AppendList[14. Log Success & Append ID to list] --> LoopSnapshots
    DeleteSnap -->|Failure| LogErr[15. Log deletion error & Continue] --> LoopSnapshots
    CheckAge -->|No| LoopSnapshots
    
    RaiseError --> End([16. End Execution])
    ReturnResponse[17. Return Success Status Response] --> End
```

---

## Code Explanation: Line-by-Line Breakdown

Here is a detailed line-by-line explanation of `Task-4/lambda_function.py`:

| Line No. | Code | Description |
|:---|:---|:---|
| **1** | `import os` | Imports the standard Python `os` module to interact with operating system environments (e.g., retrieving the environment variables). |
| **2** | `import boto3` | Imports the AWS SDK for Python (Boto3) to interact with EC2 APIs. |
| **3** | `import logging` | Imports Python's built-in `logging` module to output system diagnostics and record execution warnings/errors. |
| **4** | `from datetime import datetime, timezone, timedelta` | Imports time-handling classes. `datetime` represents dates/times, `timezone` handles timezones (like UTC), and `timedelta` calculates 30-day offsets. |
| **5** | *[Empty Line]* | Visual spacing. |
| **6** | `# Set up logging` | Code comment indicating that logging configuration details follow. |
| **7** | `logger = logging.getLogger()` | Retrieves the logger instance for the Lambda execution process. |
| **8** | `logger.setLevel(logging.INFO)` | Sets the logging severity limit to `INFO`, enabling diagnostic logs. |
| **9** | *[Empty Line]* | Spacing. |
| **10** | `def lambda_handler(event, context):` | Defines the entry point function invoked by the Lambda service. |
| **11-16** | `""" ... """` | A multi-line docstring explaining S3 snapshot creation and cleanup. |
| **17** | `# 1. Retrieve the...` | Code comment indicating environment variable lookup. |
| **18** | `volume_id = os.environ.get('VOLUME_ID')` | Queries environment variables configured in Lambda for key `'VOLUME_ID'` and stores the result. |
| **19** | *[Empty Line]* | Spacing. |
| **20** | `if not volume_id:` | Checks if the `volume_id` variable is `None` or an empty string, indicating a lack of configuration. |
| **21** | `logger.error("...")` | Logs a high-priority error message to CloudWatch explaining the configuration is missing. |
| **22** | `raise ValueError("...")` | Raises a `ValueError` exception, aborting the process run immediately and marking the function execution as failed. |
| **23** | *[Empty Line]* | Spacing. |
| **24** | `# 2. Initialize the...` | Code comment. |
| **25** | `ec2 = boto3.client('ec2')` | Instantiates a low-level Boto3 client interface to communicate with Amazon EC2. |
| **26** | *[Empty Line]* | Spacing. |
| **27** | `# ------------------ Step 1: Create...` | Divider comment highlighting the snapshot creation step. |
| **28** | `logger.info(f"...")` | Outputs a log showing that snapshot creation has begun. |
| **29** | `try:` | Starts a try block to handle snapshot creation errors. |
| **30** | `snapshot = ec2.create_snapshot(` | Calls the EC2 Boto3 client method `create_snapshot`. |
| **31** | `VolumeId=volume_id,` | Specifies the target EBS volume ID to back up. |
| **32** | `Description=f"..."` | Attaches a clear description referencing the volume ID and automated process. |
| **33** | `)` | Closes the Boto3 client method call. |
| **34** | `new_snapshot_id = snapshot['SnapshotId']` | Extracts the new `SnapshotId` from the dictionary returned by EC2. |
| **35** | `logger.info(f"...")` | Logs the successful snapshot creation with its unique ID. |
| **36** | `except Exception as e:` | Catches generic system exceptions during snapshot creation. |
| **37** | `logger.error(f"...")` | Logs snapshot creation failure details to CloudWatch. |
| **38** | `raise e` | Re-raises the exception to crash the function run, marking it as failed. |
| **39** | *[Empty Line]* | Spacing. |
| **40** | `# Tag the snapshot...` | Code comment. |
| **41** | `try:` | Starts a try block to tag the newly created snapshot. |
| **42** | `ec2.create_tags(` | Calls the EC2 Boto3 client method `create_tags`. |
| **43** | `Resources=[new_snapshot_id],` | Specifies the resource ID (the new snapshot ID) to tag. |
| **44-49** | `Tags=[{ ... }]` | Assigns tag key `CreatedBy` with value `Lambda-Backup` to separate automated backups from manual snapshots. |
| **50** | `)` | Closes Boto3 method. |
| **51** | `logger.info(f"...")` | Logs that tagging was successful. |
| **52** | `except Exception as e:` | Catches exceptions if tagging fails. |
| **53** | `logger.warning(f"...")` | Logs a warning, but lets execution continue since the snapshot was successfully created. |
| **54** | *[Empty Line]* | Spacing. |
| **55** | `# ------------------ Step 2: Clean Up...` | Divider comment highlighting the snapshot cleanup step. |
| **56** | `logger.info("...")` | Logs that the cleanup of old snapshots has started. |
| **57** | `now = datetime.now(timezone.utc)` | Obtains current system datetime in timezone-aware UTC. |
| **58** | `cutoff_date = now - timedelta(days=30)` | Subtracts exactly 30 calendar days to compute the retention age cutoff. |
| **59** | `logger.info(f"...")` | Outputs the cutoff date to logs. |
| **60** | *[Empty Line]* | Spacing. |
| **61** | `try:` | Starts a try block for listing old snapshots. |
| **62** | `snapshots_response = ec2.describe_snapshots(` | Calls the EC2 Boto3 client method `describe_snapshots` to list snapshots. |
| **63-74** | `Filters=[ ... ],` | Uses API filters to restrict results: only snapshots matching target volume ID, and containing tag `CreatedBy=Lambda-Backup`. |
| **75** | `OwnerIds=['self']` | Restricts results to snapshots owned by this AWS account (excluding public snapshots). |
| **76** | `)` | Closes Boto3 method call. |
| **77** | `except Exception as e:` | Catches generic errors during lookup. |
| **78** | `logger.error(f"...")` | Logs the list description failure. |
| **79** | `raise e` | Re-raises exception, terminating execution. |
| **80** | *[Empty Line]* | Spacing. |
| **81** | `deleted_snapshots = []` | Initializes an empty array to track the IDs of deleted old snapshots. |
| **82** | *[Empty Line]* | Spacing. |
| **83** | `for snap in snapshots_response.get('Snapshots', []):` | Iterates over the array of snapshot records returned. |
| **84** | `snapshot_id = snap['SnapshotId']` | Extracts the snapshot ID. |
| **85** | `start_time = snap['StartTime']` | Extracts the creation timestamp (timezone-aware UTC). |
| **86** | *[Empty Line]* | Spacing. |
| **87** | `# Check if the snapshot...` | Code comment. |
| **88** | `if start_time < cutoff_date:` | Compares creation timestamp with the 30-day cutoff. True means it is older than 30 days. |
| **89** | `logger.info(f"...")` | Logs that an expired snapshot has been detected. |
| **90** | `try:` | Starts a try block for deleting the individual snapshot. |
| **91** | `ec2.delete_snapshot(SnapshotId=snapshot_id)` | Invokes Boto3's `delete_snapshot` method. |
| **92** | `logger.info(f"...")` | Logs successful deletion of the expired snapshot. |
| **93** | `deleted_snapshots.append(snapshot_id)` | Appends the ID to the tracking array. |
| **94** | `except Exception as e:` | Catches exceptions (e.g. if the snapshot is in use by an AMI). |
| **95** | `# Log error...` | Code comment explaining error isolation. |
| **96** | `logger.error(f"...")` | Logs deletion failure to CloudWatch, allowing the loop to continue and process other items. |
| **97** | *[Empty Line]* | Spacing. |
| **98** | `logger.info(f"...")` | Logs total snapshot deletion count. |
| **99** | *[Empty Line]* | Spacing. |
| **100** | `return {` | Begins the return statement. |
| **101-109** | `'body': { ... }` | Returns statusCode 200 and a JSON-compatible body listing volume ID, created snapshot ID, and deleted snapshot statistics. |
| **110** | `}` | Closes handler return. |

---

## Step-by-Step Setup Guide

### Step 1: Create or Select an EBS Volume
1. Open the **Amazon EC2 Console**.
2. Click **Volumes** under the **Elastic Block Store** section in the left navigation pane.
3. Select an existing volume, or click **Create volume** (e.g., a tiny 1 GiB gp3 volume for testing) and create one.
4. Copy the **Volume ID** (e.g., `vol-0123456789abcdef0`).

---

### Step 2: Configure Lambda IAM Execution Role
The auditing function requires permissions to create, describe, and delete snapshots.

1. Open the **IAM Console**.
2. Click **Roles** > **Create role**. Choose **Lambda** as the trusted entity.
3. On permissions page:
   - *Option A (Recommended Least Privilege)*: Click **Create policy**, paste the following JSON, name it `LambdaEBSSnapshotPolicy`, and attach it to the role.
     ```json
     {
         "Version": "2012-10-17",
         "Statement": [
             {
                 "Effect": "Allow",
                 "Action": [
                     "ec2:CreateSnapshot",
                     "ec2:CreateTags",
                     "ec2:DescribeSnapshots",
                     "ec2:DeleteSnapshot"
                 ],
                 "Resource": "*"
             },
             {
                 "Effect": "Allow",
                 "Action": [
                     "logs:CreateLogGroup",
                     "logs:CreateLogStream",
                     "logs:PutLogEvents"
                 ],
                 "Resource": "arn:aws:logs:*:*:*"
             }
         ]
     }
     ```
   - *Option B (Assignment Default)*: Attach standard managed policies `AmazonEC2FullAccess` and `AWSLambdaBasicExecutionRole`.
4. Name the role `LambdaEBSSnapshotRole` and click **Create role**.

---

### Step 3: Create and Deploy the AWS Lambda Function
1. Navigate to the **AWS Lambda Console**.
2. Click **Create function**.
   - **Function name**: `EBS-Backup-Manager`
   - **Runtime**: Select **Python 3.12** (or latest Python 3.x).
   - **Execution role**: Select **Use an existing role** and choose the `LambdaEBSSnapshotRole`.
3. Click **Create function**.
4. Paste the script from [lambda_function.py](./lambda_function.py) into the Code editor.
5. **Configure Environment Variables**:
   - Go to the **Configuration** tab > **Environment variables**.
   - Click **Edit** > **Add environment variable**:
     - **Key**: `VOLUME_ID`
     - **Value**: The EBS Volume ID copied in Step 1 (e.g., `vol-0123456789abcdef0`).
   - Click **Save**.
6. Click **Deploy**.

---

### Step 4: Verification and Manual Invocation

#### Local Dry-Run Verification
To verify the python code flow locally without deploying to AWS:
1. Ensure Python 3 is installed.
2. Run the mock test script from the root of the project:
   ```bash
   python3 Task-4/test_lambda_function.py
   ```
3. All tests should pass, showing successful handling of EC2 client mocks.

#### Manual Invocation in AWS Console
1. Navigate to the Lambda console and open your `EBS-Backup-Manager` function.
2. Go to the **Test** tab, create a new test event `{}` and save it as `TestEBSBackup`.
3. Click **Test**.
4. Check the logs:
   - Verify that snapshot creation was successful and a new snapshot ID is logged.
   - Verify that the cleanup list was parsed and logs report snapshot statistics.
5. Go to the **EC2 Console** under **Snapshots**:
   - Confirm that a new snapshot is created with the tag `CreatedBy=Lambda-Backup`.
   - To verify cleanup: temporarily set the cutoff in code to `days=0` (or `minutes=0`) so that your newly created snapshot immediately qualifies as "old", execute the Lambda again, and verify the snapshot gets deleted.
