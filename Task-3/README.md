# Task 3: Monitor Unencrypted S3 Buckets Using AWS Lambda and Boto3

## Objective
This task implements an automated server-side security audit system for AWS S3 buckets. The Lambda function queries the AWS account, lists all S3 buckets, checks if each bucket has Server-Side Encryption (SSE) enabled, and logs all unencrypted buckets for monitoring and remediation.

---

## Architecture & Flowchart

### High-Level Architecture Diagram
The workflow interaction between the trigger, AWS Lambda, IAM permissions, and S3:

```mermaid
graph TD
    Trigger([EventBridge Schedule / Test Event]) --> Lambda[AWS Lambda Function]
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
    Start([1. Trigger Lambda]) --> InitClient[2. Initialize Boto3 S3 Client]
    InitClient --> QueryList[3. Query S3: list_buckets]
    
    QueryList --> CheckList{4. list_buckets successful?}
    CheckList -->|No| RaiseListError[5. Log Error & Raise Exception]
    CheckList -->|Yes| LoopBuckets{6. Loop: For Each Bucket in Buckets}
    
    LoopBuckets -->|Bucket remaining| GetName[7. Get bucket_name]
    LoopBuckets -->|No more buckets| CheckResults{8. Any unencrypted buckets found?}
    
    GetName --> CallGetEncryption[9. Call S3: get_bucket_encryption]
    CallGetEncryption --> CheckEncryption{10. Has encryption configuration?}
    
    CheckEncryption -->|Yes| LogEncrypted[11. Log: SSE configured] --> LoopBuckets
    CheckEncryption -->|No - raises ClientError| CatchClientError{12. Catch ClientError}
    
    CatchClientError --> Match404{13. Error Code == ServerSideEncryptionConfigurationNotFoundError?}
    Match404 -->|Yes| MarkUnencrypted[14. Log Warning & Append bucket_name to unencrypted_buckets] --> LoopBuckets
    Match404 -->|No - e.g. AccessDenied| LogOtherError[15. Log Error details] --> LoopBuckets
    
    CheckResults -->|Yes| LogSummaryWarning[16. Log warning summary with count & list] --> ReturnStatus
    CheckResults -->|No| LogSummaryInfo[17. Log info: All buckets encrypted] --> ReturnStatus
    
    RaiseListError --> End([18. End Execution])
    ReturnStatus[19. Return statusCode 200 & Audit Summary Body] --> End
```

---

## Code Explanation: Line-by-Line Breakdown

Here is a detailed line-by-line explanation of `Task-3/lambda_function.py`:

| Line No. | Code | Description |
|:---|:---|:---|
| **1** | `import boto3` | Imports the AWS SDK for Python (Boto3) to interact with AWS services, including listing buckets and querying their encryption states. |
| **2** | `import logging` | Imports Python's built-in `logging` module to output system diagnostics and record warnings/errors in AWS CloudWatch. |
| **3** | `from botocore.exceptions import ClientError` | Imports Boto3's core exception wrapper (`ClientError`), allowing the code to intercept specific S3 API errors like missing configurations. |
| **4** | *[Empty Line]* | Spacing. |
| **5** | `# Set up logging` | Code comment indicating that the logging configuration details follow. |
| **6** | `logger = logging.getLogger()` | Obtains the logger instance for the Lambda execution process. |
| **7** | `logger.setLevel(logging.INFO)` | Sets the logging severity limit to `INFO`, enabling the output of informational statements, warnings, and error messages. |
| **8** | *[Empty Line]* | Spacing. |
| **9** | `def lambda_handler(event, context):` | Defines the default entry point function for the Lambda service. `event` holds trigger metadata and `context` contains AWS environment context. |
| **10-12** | `""" ... """` | A multi-line docstring explaining the function's purpose (auditing S3 encryption settings). |
| **13** | `# 1. Initialize...` | Code comment describing client configuration. |
| **14** | `s3 = boto3.client('s3')` | Instantiates a low-level Boto3 client interface to communicate with Amazon S3. |
| **15** | *[Empty Line]* | Spacing. |
| **16** | `logger.info("Starting S3 bucket encryption auditing...")` | Outputs a diagnostic status message to logs, indicating the audit scan has started. |
| **17** | *[Empty Line]* | Spacing. |
| **18** | `try:` | Starts a try block to handle any connection, account, or permissions failures during bucket listing. |
| **19** | `# 2. List all...` | Code comment. |
| **20** | `response = s3.list_buckets()` | Calls the S3 API `list_buckets()` method, which returns details of all S3 buckets owned by the calling AWS account. |
| **21** | `except Exception as e:` | Catches generic system exceptions during the bucket list operation. |
| **22** | `logger.error(f"Failed to list S3 buckets: {str(e)}")` | Logs details of the failure to CloudWatch for debugging. |
| **23** | `raise e` | Re-raises the exception to crash the function run, marking the execution metric as failed. |
| **24** | *[Empty Line]* | Spacing. |
| **25** | `buckets = response.get('Buckets', [])` | Safely extracts the list of bucket records from the Boto3 response dictionary (defaulting to an empty list if none exist). |
| **26** | `logger.info(f"Total buckets found to audit: {len(buckets)}")` | Logs the number of identified buckets to audit. |
| **27** | *[Empty Line]* | Spacing. |
| **28** | `unencrypted_buckets = []` | Initializes an empty array to track the names of buckets identified as unencrypted. |
| **29** | *[Empty Line]* | Spacing. |
| **30** | `# 3. Iterate...` | Code comment indicating the audit loop. |
| **31** | `for bucket in buckets:` | Iterates through each bucket record returned by the S3 API. |
| **32** | `bucket_name = bucket['Name']` | Extracts the bucket name string from the dictionary. |
| **33** | `try:` | Starts a nested try-except block to query and catch errors for this individual bucket. |
| **34** | `# Check for...` | Code comment. |
| **35** | `s3.get_bucket_encryption(Bucket=bucket_name)` | Queries the S3 API for the bucket's encryption settings. If SSE is enabled, this completes successfully. |
| **36** | `logger.info(f"Bucket '{bucket_name}' has Server-Side Encryption (SSE) configured.")` | Logs that the bucket is encrypted. |
| **37** | `except ClientError as e:` | Intercepts Boto3 S3 API-specific error exceptions. |
| **38** | `# If encryption...` | Code comment explaining S3 API error responses. |
| **39** | `error_code = e.response['Error']['Code']` | Extracts the alphanumeric error code string from S3 (e.g., `'AccessDenied'` or `'ServerSideEncryptionConfigurationNotFoundError'`). |
| **40** | `if error_code == 'ServerSideEncryptionConfigurationNotFoundError':` | Checks if the error code matches the S3 indicator for missing encryption configuration. |
| **41** | `logger.warning(f"Unencrypted S3 Bucket Detected: '{bucket_name}' (No SSE configuration)")` | Logs a warning identifying this bucket as unencrypted. |
| **42** | `unencrypted_buckets.append(bucket_name)` | Appends the bucket's name to the unencrypted tracker list. |
| **43** | `else:` | Executes if the S3 ClientError was due to another reason (such as Access Denied in regions where permissions differ). |
| **44** | `# Log other...` | Code comment explaining handling of permissions errors. |
| **45** | `logger.error(f"Could not retrieve encryption status for bucket '{bucket_name}': {str(e)}")` | Logs the detailed error details for administrator review. |
| **46** | *[Empty Line]* | Spacing. |
| **47** | `# 4. Print...` | Code comment explaining the summary logging. |
| **48** | `if unencrypted_buckets:` | Checks if any unencrypted buckets were recorded during the scan loop. |
| **49** | `logger.warning(f"Audit Complete. Found {len(unencrypted_buckets)} unencrypted bucket(s): {unencrypted_buckets}")` | Logs the full array of unencrypted bucket names for review. |
| **50** | `else:` | Executes if no unencrypted buckets were found. |
| **51** | `logger.info("Audit Complete. All S3 buckets are successfully encrypted!")` | Logs that the entire S3 environment passed the encryption check. |
| **52** | *[Empty Line]* | Spacing. |
| **53** | `return {` | Begins the return statement returning status data to the Lambda environment. |
| **54** | `'statusCode': 200,` | Sets the response status to HTTP 200 (Success). |
| **55-60** | `'body': { ... }` | Returns a JSON-compatible body listing audit statistics, total bucket count, and list of unencrypted bucket names. |
| **61** | `}` | Closes the handler return dictionary. |

---

## Step-by-Step Setup Guide

### Step 1: Create S3 Buckets
1. Open the **Amazon S3 Console**.
2. Click **Create bucket**.
3. Create at least three test buckets:
   - **Bucket 1** (Encrypted): Leave S3 default SSE enabled (`SSE-S3` or `SSE-KMS`).
   - **Bucket 2** (Unencrypted): Set the Server-side encryption configuration toggle to **Disable** (under bucket settings).
   - **Bucket 3** (Unencrypted): Set the encryption toggle to **Disable**.

---

### Step 2: Configure Lambda IAM Execution Role
Before creating the Lambda function, configure the IAM role that grants read-only permissions to inspect S3 bucket configurations.

1. Open the **IAM Console**.
2. Click **Roles** > **Create role**.
3. Choose **Lambda** as the trusted entity.
4. On the permissions attachment page:
   - Search for and attach `AmazonS3ReadOnlyAccess` (which grants `s3:ListAllMyBuckets` and `s3:GetEncryptionConfiguration` permissions).
   - Search for and attach `AWSLambdaBasicExecutionRole` (to grant logging permissions).
5. Name the role `LambdaS3EncryptionAuditRole` and click **Create role**.

---

### Step 3: Create and Deploy the AWS Lambda Function
1. Navigate to the **AWS Lambda Console**.
2. Click **Create function**.
   - **Function name**: `S3-Encryption-Auditor`
   - **Runtime**: Select **Python 3.12** (or latest Python 3.x).
   - **Execution role**: Select **Use an existing role** and choose the `LambdaS3EncryptionAuditRole`.
3. Click **Create function**.
4. Paste the script from [lambda_function.py](./lambda_function.py) into the editor.
5. Click **Deploy**.

---

### Step 4: Verification and Manual Invocation

#### Local Dry-Run Verification
To verify the python code flow locally without deploying to AWS:
1. Ensure Python 3 is installed.
2. Run the mock test script from the root of the project:
   ```bash
   python3 Task-3/test_lambda_function.py
   ```
3. All tests should pass, showing successful handling of S3 client mocks.

#### Manual Invocation in AWS Console
1. In the Lambda function page, navigate to the **Test** tab.
2. Create a test event with an empty JSON payload `{}` and save it as `TestAudit`.
3. Click **Test**.
4. Review the **Execution result**:
   - The status should display **Succeeded**.
   - Under details, review logs:
     - You should see logs indicating `Bucket '<bucket-1>' has Server-Side Encryption (SSE) configured.`
     - You should see warnings indicating `Unencrypted S3 Bucket Detected: '<bucket-2>'` and `Unencrypted S3 Bucket Detected: '<bucket-3>'`.
     - The final audit log list should report: `Found 2 unencrypted bucket(s): ['<bucket-2>', '<bucket-3>']`.
