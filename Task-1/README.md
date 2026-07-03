# Assignment 1: Automated Instance Management Using AWS Lambda and Boto3

## Objective
This task implements an automated EC2 instance state management system using AWS Lambda and Boto3 (the AWS SDK for Python). The function inspects the tags of EC2 instances and automatically stops or starts them based on their tag configurations.

- **Auto-Stop**: Any running EC2 instance tagged with `Action = Auto-Stop` will be stopped.
- **Auto-Start**: Any stopped EC2 instance tagged with `Action = Auto-Start` will be started.

---

## Architecture & Flowchart

### High-Level Architecture Diagram
The workflow interaction between the user, AWS Lambda, IAM permissions, and EC2:

```mermaid
graph TD
    User([User]) -->|Manually Invokes| Lambda[AWS Lambda Function]
    Lambda -->|Uses Boto3| EC2[AWS EC2 API]
    Lambda -.->|Assumes| Role[IAM Execution Role]
    Role -->|Grants permissions to| EC2
    
    subgraph EC2 Instances
        I1[EC2 Instance 1<br>Tag: Action=Auto-Stop<br>State: Running] -->|Stopped by Lambda| I1_Stop[State: Stopped]
        I2[EC2 Instance 2<br>Tag: Action=Auto-Start<br>State: Stopped] -->|Started by Lambda| I2_Start[State: Running]
    end

    EC2 -->|Applies action to| I1
    EC2 -->|Applies action to| I2
```

### Control Flow Flowchart
The execution flow within the Lambda handler:

```mermaid
flowchart TD
    Start([1. Trigger Lambda]) --> InitClient[2. Initialize Boto3 EC2 Client]
    InitClient --> DefineStopFilters[3. Define Auto-Stop Filters: tag:Action=Auto-Stop & state=running]
    DefineStopFilters --> QueryStop[4. Query EC2: describe_instances for Auto-Stop]
    QueryStop --> ParseStop[5. Extract Instance IDs for Stop]
    ParseStop --> CheckStopList{6. Any instances to stop?}
    
    CheckStopList -->|Yes| StopEC2[7. Call: stop_instances] --> DefineStartFilters
    CheckStopList -->|No| DefineStartFilters[8. Define Auto-Start Filters: tag:Action=Auto-Start & state=stopped]
    
    DefineStartFilters --> QueryStart[9. Query EC2: describe_instances for Auto-Start]
    QueryStart --> ParseStart[10. Extract Instance IDs for Start]
    ParseStart --> CheckStartList{11. Any instances to start?}
    
    CheckStartList -->|Yes| StartEC2[12. Call: start_instances] --> ReturnResult
    CheckStartList -->|No| ReturnResult[13. Return Status Summary]
    
    ReturnResult --> End([14. End Execution])
```

---

## Code Explanation: Line-by-Line Breakdown

Here is a detailed line-by-line explanation of `Task-1/lambda_function.py`:

| Line No. | Code | Description |
|:---|:---|:---|
| **1** | `import boto3` | Imports the AWS SDK for Python (Boto3) to interact with EC2 APIs. |
| **2** | `import logging` | Imports Python's built-in `logging` module to output details to Amazon CloudWatch logs. |
| **3** | *[Empty Line]* | Spacing. |
| **4** | `# Set up logging` | Code comment indicating logging setup. |
| **5** | `logger = logging.getLogger()` | Retrieves the logger instance for the Lambda execution process. |
| **6** | `logger.setLevel(logging.INFO)` | Sets logging level to `INFO`, allowing logging of success, warning, and error logs. |
| **7** | *[Empty Line]* | Spacing. |
| **8** | `def lambda_handler(event, context):` | Defines the entry point handler function for the AWS Lambda trigger. |
| **9-13** | `""" ... """` | A multi-line docstring explaining the function's tagging logic. |
| **14** | `# Initialize...` | Code comment. |
| **15** | `ec2 = boto3.client('ec2')` | Instantiates a low-level Boto3 client interface to communicate with Amazon EC2. |
| **16** | *[Empty Line]* | Spacing. |
| **17** | `logger.info("...")` | Logs the start of automated instance management to CloudWatch logs. |
| **18** | *[Empty Line]* | Spacing. |
| **19** | `# ---------- Process Auto-Stop...` | Divider comment highlighting the stopping phase. |
| **20** | `# Filter for...` | Comment detailing stop filter logic. |
| **21-30** | `stop_filters = [ ... ]` | Defines filtering parameters: tags with Key `Action` equal to `Auto-Stop`, and instance state matching `running`. |
| **31** | *[Empty Line]* | Spacing. |
| **32** | `logger.info("...")` | Logs that the search for active Auto-Stop targets has begun. |
| **33** | `stop_response = ec2.describe_instances(Filters=stop_filters)` | Calls the EC2 API to describe all instances matching the stop filters. |
| **34** | *[Empty Line]* | Spacing. |
| **35** | `instances_to_stop = []` | Initializes an empty list to record instances qualifying to be stopped. |
| **36-38** | `for reservation in...` | Iterates overreservations and instances in the response to extract `InstanceId` values. |
| **39** | *[Empty Line]* | Spacing. |
| **40** | `if instances_to_stop:` | Checks if the list of identified running Auto-Stop instances is non-empty. |
| **41** | `logger.info(f"...")` | Logs the list of instances that will be stopped. |
| **42** | `try:` | Starts a try block to execute S3/EC2 status transitions safely. |
| **43** | `stop_result = ec2.stop_instances(InstanceIds=instances_to_stop)` | Invokes the Boto3 EC2 client's stop method on all matched instances. |
| **44** | `stopping_instances = [...]` | Slices output details from `stop_result` to map affected instance IDs. |
| **45** | `logger.info(f"...")` | Logs that the shut down command has been accepted. |
| **46** | `except Exception as e:` | Catches any API exception raised during the stop operations. |
| **47** | `logger.error(f"...")` | Logs details of the exception. |
| **48** | `raise e` | Re-raises the exception to let Lambda handle it as a failure. |
| **49** | `else:` | Executes if no matching running instances were found. |
| **50** | `logger.info("...")` | Logs that no active Auto-Stop instances were found. |
| **51** | *[Empty Line]* | Spacing. |
| **52** | `# ---------- Process Auto-Start...` | Divider comment highlighting the starting phase. |
| **53** | `# Filter for...` | Comment detailing start filter logic. |
| **54-63** | `start_filters = [ ... ]` | Defines filtering parameters: tags with Key `Action` equal to `Auto-Start`, and instance state matching `stopped`. |
| **64** | *[Empty Line]* | Spacing. |
| **65** | `logger.info("...")` | Logs that the search for stopped Auto-Start targets has begun. |
| **66** | `start_response = ec2.describe_instances(Filters=start_filters)` | Calls the EC2 API to describe all instances matching the start filters. |
| **67** | *[Empty Line]* | Spacing. |
| **68** | `instances_to_start = []` | Initializes an empty list to record instances qualifying to be started. |
| **69-71** | `for reservation in...` | Iterates overreservations and instances in the response to extract `InstanceId` values. |
| **72** | *[Empty Line]* | Spacing. |
| **73** | `if instances_to_start:` | Checks if the list of identified stopped Auto-Start instances is non-empty. |
| **74** | `logger.info(f"...")` | Logs the list of instances that will be started. |
| **75** | `try:` | Starts a try block to handle starting. |
| **76** | `start_result = ec2.start_instances(InstanceIds=instances_to_start)` | Invokes the Boto3 EC2 client's start method on all matched instances. |
| **77** | `starting_instances = [...]` | Slices output details from `start_result` to map affected instance IDs. |
| **78** | `logger.info(f"...")` | Logs that the startup command has been accepted. |
| **79** | `except Exception as e:` | Catches any API exception raised during the start operations. |
| **80** | `logger.error(f"...")` | Logs details of the exception. |
| **81** | `raise e` | Re-raises the exception. |
| **82** | `else:` | Executes if no matching stopped instances were found. |
| **83** | `logger.info("...")` | Logs that no stopped Auto-Start instances were found. |
| **84** | *[Empty Line]* | Spacing. |
| **85-92** | `return { ... }` | Returns a JSON response dict containing final success metadata and list arrays. |

---

## Step-by-Step Setup Guide

### Step 1: EC2 Instances Setup
1. Open the **Amazon EC2 Console**.
2. Click **Launch Instances** and create two instances using the free-tier eligible `t2.micro` instance type (or similar).
3. Assign tags to the instances during or after creation:
   - For **Instance 1**:
     - **Key**: `Action`
     - **Value**: `Auto-Stop`
   - For **Instance 2**:
     - **Key**: `Action`
     - **Value**: `Auto-Start`
4. Ensure **Instance 1** is in a **Running** state and **Instance 2** is in a **Stopped** state before executing the Lambda function.

---

### Step 2: Configure Lambda IAM Execution Role
Before creating the Lambda function, configure the IAM role that grants permissions to interact with EC2.

1. Open the **IAM Console**.
2. Click **Roles** > **Create role**.
3. Select **AWS Service** as the trusted entity type, and choose **Lambda** as the service.
4. On the permissions page:
   - *Option A (Recommended Least Privilege)*: Click **Create policy**, select the **JSON** editor, paste the policy below, name it `LambdaEC2ManagementPolicy`, and attach it to the role.
     ```json
     {
         "Version": "2012-10-17",
         "Statement": [
             {
                 "Effect": "Allow",
                 "Action": [
                     "ec2:DescribeInstances",
                     "ec2:StartInstances",
                     "ec2:StopInstances"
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
   - *Option B (Assignment Default)*: Search for and attach the managed policy `AmazonEC2FullAccess` along with `AWSLambdaBasicExecutionRole` (for CloudWatch logging).
5. Name the role `LambdaEC2AutoManagementRole` and click **Create role**.

---

### Step 3: Create and Deploy the AWS Lambda Function
1. Navigate to the **AWS Lambda Console**.
2. Click **Create function**.
3. Choose **Author from scratch**:
   - **Function name**: `EC2-Auto-Manager`
   - **Runtime**: Select **Python 3.12** (or the latest Python 3.x available).
   - **Change default execution role**: Expand this section, choose **Use an existing role**, and select the `LambdaEC2AutoManagementRole` created in Step 2.
4. Click **Create function**.
5. In the **Code source** editor, replace the default template with the code located in [lambda_function.py](./lambda_function.py).
6. Click **Deploy** to save and apply the changes.

---

### Step 4: Verification and Manual Invocation

#### Local Dry-Run Verification
To verify the python code flow locally without deploying to AWS:
1. Ensure Python 3 is installed.
2. Run the mock test script from the root of the project:
   ```bash
   python3 Task-1/test_lambda_function.py
   ```
3. All tests should pass, showing successful handling of EC2 client mocks.

#### Manual Invocation in AWS Console
1. Inside the Lambda function console, navigate to the **Test** tab.
2. Create a new test event (the event body can be a simple empty JSON `{}` as our function doesn't read event input).
3. Name the event `TestEC2AutoManagement` and save it.
4. Click the **Test** button to run the function.
5. Review the **Execution result**:
   - The status should show **Succeeded**.
   - The log output will display details of instances found, which instances were stopped, and which were started.
6. Open the **EC2 Dashboard** and refresh the instances page:
   - Confirm that the instance tagged with `Action=Auto-Stop` is now in a `Stopping` or `Stopped` state.
   - Confirm that the instance tagged with `Action=Auto-Start` is now in a `Pending` or `Running` state.
