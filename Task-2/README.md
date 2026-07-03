# Task 2: Automated S3 Bucket Cleanup Using AWS Lambda and Boto3

## Objective
This task implements an automated S3 bucket cleanup system using AWS Lambda and Boto3. The function checks a specific S3 bucket and automatically deletes any objects (files) that were last modified more than 30 days ago.

---

## Architecture & Flowchart

### High-Level Architecture Diagram
The workflow interaction between the trigger, AWS Lambda, IAM permissions, and S3:

```mermaid
graph TD
    Trigger([EventBridge Schedule / Test Event]) --> Lambda[AWS Lambda Function]
    Lambda -->|Reads| Env[Environment Variable: BUCKET_NAME]
    Lambda -->|Assumes| Role[IAM Execution Role]
    Lambda -->|Paginate & Inspect| S3[Target S3 Bucket]
    
    subgraph Target S3 Bucket
        F1[Object 1<br>Age: >30 Days] -->|Deleted| Bin[Deleted Objects Logs]
        F2[Object 2<br>Age: <30 Days] -->|Retained| S3
    end
    
    Role -->|Grants s3:ListBucket & s3:DeleteObject| S3
```

### Control Flow Flowchart
The execution flow within the Lambda handler:

```mermaid
flowchart TD
    Start([1. Trigger Lambda]) --> RetrieveEnv[2. Retrieve BUCKET_NAME from Environment]
    RetrieveEnv --> CheckEnv{3. Is BUCKET_NAME set?}
    
    CheckEnv -->|No| RaiseError[4. Log Error & Raise ValueError]
    CheckEnv -->|Yes| InitClient[5. Initialize Boto3 S3 Client]
    
    InitClient --> CalcCutoff[6. Calculate 30-Day Cutoff Datetime in UTC]
    CalcCutoff --> GetPaginator[7. Get list_objects_v2 Paginator]
    GetPaginator --> PaginateBucket[8. Call: paginator.paginate]
    
    PaginateBucket --> LoopPages{9. Loop: For Each Page}
    LoopPages -->|Page remaining| CheckContents{10. Check if Contents in Page}
    
    CheckContents -->|Yes| LoopObjects{11. Loop: For Each Object}
    CheckContents -->|No| LoopPages
    
    LoopObjects -->|Object remaining| CheckAge{12. Object last modified < Cutoff?}
    LoopObjects -->|No more objects| LoopPages
    
    CheckAge -->|Yes| AppendKeys[13. Append Key to delete_keys & Log key] --> LoopObjects
    CheckAge -->|No| LoopObjects
    
    LoopPages -->|No more pages| CheckDeletes{14. Any objects in delete_keys?}
    
    CheckDeletes -->|Yes| ChunkDeletes{15. Loop: Slice keys in batches of 1000}
    CheckDeletes -->|No| LogNoOld[16. Log: No old objects found] --> ReturnResponse
    
    ChunkDeletes -->|Batch remaining| CallDelete[17. Call S3: delete_objects]
    CallDelete --> LogDeleted[18. Log: Successfully deleted keys] --> ChunkDeletes
    ChunkDeletes -->|No more batches| ReturnResponse[19. Return Success Summary Response]
    
    RaiseError --> End([20. End Execution])
    ReturnResponse --> End
```

---

## Code Explanation: Line-by-Line Breakdown

Here is a detailed line-by-line explanation of `Task-2/lambda_function.py`:

| Line No. | Code | Description |
|:---|:---|:---|
| **1** | `import os` | Imports the standard Python `os` module, used to interact with the operating system environment (e.g., retrieving environment variables). |
| **2** | `import boto3` | Imports the AWS SDK for Python (Boto3) to interact with AWS resources, specifically Amazon S3. |
| **3** | `import logging` | Imports Python's built-in `logging` module to output system diagnostics and record operational logs in AWS CloudWatch. |
| **4** | `from datetime import datetime, timezone, timedelta` | Imports time-handling classes. `datetime` represents dates/times, `timezone` handles timezones (like UTC), and `timedelta` represents differences between times (used to calculate 30 days). |
| **5** | *[Empty Line]* | Visual spacing between imports and operational configuration. |
| **6** | `# Set up logging` | Code comment indicating that the logging environment is being configured below. |
| **7** | `logger = logging.getLogger()` | Retrieves the root logger handler instance for the Lambda execution context. |
| **8** | `logger.setLevel(logging.INFO)` | Sets the logging severity threshold to `INFO`, meaning all informational, warning, and error events will be outputted. |
| **9** | *[Empty Line]* | Visual spacing. |
| **10** | `def lambda_handler(event, context):` | Defines the entrypoint handler function for AWS Lambda. `event` contains runtime payload data and `context` provides runtime environment details. |
| **11-13** | `""" ... """` | A multi-line docstring describing the purpose of the Lambda function for self-documentation. |
| **14** | `# 1. Retrieve...` | Comment outlining the retrieval of the target S3 bucket name. |
| **15** | `bucket_name = os.environ.get('BUCKET_NAME')` | Queries environment variables configured in the AWS Lambda console for key `'BUCKET_NAME'` and stores its string value in `bucket_name`. |
| **16** | *[Empty Line]* | Visual spacing. |
| **17** | `if not bucket_name:` | Checks if `bucket_name` is `None` or an empty string, indicating missing configuration. |
| **18** | `logger.error("...")` | Logs a high-priority error message to CloudWatch explaining that the environment variable is missing. |
| **19** | `raise ValueError("...")` | Raises a Python `ValueError` exception. This terminates function execution immediately and marks the Lambda execution as failed. |
| **20** | *[Empty Line]* | Visual spacing. |
| **21** | `# 2. Initialize...` | Comment indicating Boto3 S3 client initialization. |
| **22** | `s3 = boto3.client('s3')` | Creates an interface instance connecting to the S3 API services. |
| **23** | *[Empty Line]* | Visual spacing. |
| **24** | `# 3. Calculate...` | Comment explaining the threshold date computation. |
| **25** | `now = datetime.now(timezone.utc)` | Obtains the current system date and time, forced into the timezone-aware Universal Coordinated Time (UTC) zone. |
| **26** | `cutoff_date = now - timedelta(days=30)` | Subtracts exactly 30 calendar days from the current time to compute the age threshold. |
| **27** | `logger.info(f"...")` | Outputs the target S3 bucket name to the log stream. |
| **28** | `logger.info(f"...")` | Outputs the calculated UTC threshold datetime to the log stream. |
| **29** | *[Empty Line]* | Visual spacing. |
| **30** | `# 4. List all...` | Comment pointing out pagination logic. |
| **31** | `paginator = s3.get_paginator('list_objects_v2')` | Instantiates an S3 list object paginator wrapper. This is critical for buckets with >1,000 objects, automatically querying multiple pages. |
| **32** | `pages = paginator.paginate(Bucket=bucket_name)` | Initiates S3 queries for the target bucket, returning an iterable pagination stream. |
| **33** | *[Empty Line]* | Visual spacing. |
| **34** | `delete_keys = []` | Initializes an empty list (`delete_keys`) to store dictionary items formatted for the S3 bulk delete operation: `{'Key': 'object-path'}`. |
| **35** | *[Empty Line]* | Visual spacing. |
| **36** | `# 5. Iterate...` | Comment describing pagination loop logic. |
| **37** | `for page in pages:` | Loops through each page returned by S3 paginated results. |
| **38** | `# Check if...` | Comment checking bucket contents. |
| **39** | `if 'Contents' in page:` | Verifies if the current page contains any S3 object payloads (if the bucket or prefix is empty, this key will be absent). |
| **40** | `for obj in page['Contents']:` | Loops through the list of S3 objects in the page contents. |
| **41** | `last_modified = obj['LastModified']` | Extracts the last modification datetime (which is timezone-aware UTC) of the current object. |
| **42** | `# If the object...` | Comment detailing condition check. |
| **43** | `if last_modified < cutoff_date:` | Compares the object's modification date with the 30-day cutoff date. True means the object is older than 30 days. |
| **44** | `delete_keys.append({'Key': obj['Key']})` | Formats and appends the S3 object's key to the list of items to be deleted. |
| **45** | `logger.info(f"...")` | Logs the S3 object key and its mod date as scheduled for deletion. |
| **46** | *[Empty Line]* | Visual spacing. |
| **47** | `# 6. Delete...` | Comment explaining bulk batch deletion. |
| **48** | `deleted_objects_count = 0` | Initializes an integer counter to keep track of successfully deleted items. |
| **49** | `if delete_keys:` | Checks if the list of objects marked for deletion is non-empty. |
| **50** | `logger.info(f"...")` | Logs the count of identified old objects. |
| **51** | *[Empty Line]* | Visual spacing. |
| **52** | `# S3 delete...` | Comment about the 1,000 objects batch limit in the S3 API. |
| **53** | `for i in range(0, len(delete_keys), 1000):` | Iterates over the index range in chunks of 1000 to adhere to S3 API boundaries. |
| **54** | `chunk = delete_keys[i:i+1000]` | Slices the list to extract a subset of up to 1000 objects. |
| **55** | `try:` | Begins a try-except structure to gracefully handle network or permission errors. |
| **56** | `response = s3.delete_objects(` | Calls the Boto3 `delete_objects` method to perform batch deletion on S3. |
| **57** | `Bucket=bucket_name,` | Specifies the target S3 bucket. |
| **58** | `Delete={'Objects': chunk}` | Passes the chunk dictionary containing the array of object keys to delete. |
| **59** | `)` | Closes the Boto3 client method call. |
| **60** | `# Print/log...` | Comment regarding logging of deleted items. |
| **61** | `for deleted in response.get('Deleted', []):` | Iterates through the list of successfully deleted keys returned in the API response. |
| **62** | `logger.info(f"...")` | Logs each successfully deleted object key to CloudWatch. |
| **63** | `deleted_objects_count += 1` | Increments the successfully deleted object counter. |
| **64** | `except Exception as e:` | Catches any runtime exceptions during execution. |
| **65** | `logger.error(f"...")` | Logs details of the batch deletion failure to CloudWatch. |
| **66** | `raise e` | Re-raises the exception to crash the function and mark the execution as failed in Lambda metrics. |
| **67** | `else:` | Executes if the `delete_keys` list is empty. |
| **68** | `logger.info("...")` | Logs that no objects were older than 30 days. |
| **69** | *[Empty Line]* | Visual spacing. |
| **70** | `# Return status...` | Comment explaining the return statement. |
| **71-78** | `return { ... }` | Returns a dictionary status payload back to the Lambda caller indicating success (`statusCode: 200`) and the deletion statistics. |

---

## Step-by-Step Setup Guide

### Step 1: Create an S3 Bucket and Upload Files
1. Open the **Amazon S3 Console**.
2. Click **Create bucket**. Name it uniquely (e.g., `my-lambda-cleanup-bucket-<your-name>`) and pick your preferred region. Leave defaults and click **Create bucket**.
3. Upload multiple files into this bucket.
4. *Important (For testing older files)*: S3 modification dates are set by AWS at upload time and cannot be backdated. To test files older than 30 days:
   - **Method A (Wait or Use Lifecycle)**: Wait 30 days.
   - **Method B (Temporary Threshold Adjustment)**: Set the threshold in code temporarily to `days=0` (or hours/minutes) so that *all* existing files in your bucket qualify as "old" and get deleted instantly during execution.

---

### Step 2: Configure Lambda IAM Execution Role
Before creating the Lambda function, configure the IAM role that grants permissions to interact with S3.

1. Open the **IAM Console**.
2. Click **Roles** > **Create role**. Choose **Lambda** as the trusted entity.
3. On permissions page:
   - *Option A (Recommended Least Privilege)*: Click **Create policy**, paste the following JSON, name it `LambdaS3CleanupPolicy`, and attach it to the role.
     ```json
     {
         "Version": "2012-10-17",
         "Statement": [
             {
                 "Effect": "Allow",
                 "Action": [
                     "s3:ListBucket",
                     "s3:DeleteObject"
                 ],
                 "Resource": [
                     "arn:aws:s3:::*",
                     "arn:aws:s3:::*/*"
                 ]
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
   - *Option B (Assignment Default)*: Attach standard managed policies `AmazonS3FullAccess` and `AWSLambdaBasicExecutionRole`.
4. Name the role `LambdaS3CleanupRole` and click **Create role**.

---

### Step 3: Create and Deploy the AWS Lambda Function
1. Navigate to the **AWS Lambda Console**.
2. Click **Create function**.
   - **Function name**: `S3-Cleanup-Manager`
   - **Runtime**: Select **Python 3.12** (or latest Python 3.x).
   - **Execution role**: Select **Use an existing role** and choose the `LambdaS3CleanupRole`.
3. Click **Create function**.
4. Paste the script from [lambda_function.py](./lambda_function.py) into the Code editor.
5. **Configure Environment Variables**:
   - Go to the **Configuration** tab > **Environment variables**.
   - Click **Edit** > **Add environment variable**:
     - **Key**: `BUCKET_NAME`
     - **Value**: Name of the S3 bucket you created in Step 1.
   - Click **Save**.
6. Click **Deploy**.

---

### Step 4: Verification and Manual Invocation

#### Local Dry-Run Verification
To verify the python code flow locally without deploying to AWS:
1. Ensure Python 3 is installed.
2. Run the mock test script from the root of the project:
   ```bash
   python3 Task-2/test_lambda_function.py
   ```
3. All tests should pass, showing successful handling of S3 client mocks.

#### Manual Invocation in AWS Console
1. Navigate to the Lambda console and open your `S3-Cleanup-Manager` function.
2. Go to the **Test** tab, create a new test event `{}` and save it as `TestS3Cleanup`.
3. Click **Test**.
4. Check the logs:
   - Verify that objects older than 30 days were successfully matched, deleted, and logged.
5. Go to the S3 bucket console and confirm those files are removed while newer files remain.
