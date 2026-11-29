# MediMind: email medicine reminders on AWS
 
Set a reminder, close the page, and AWS emails you when it is due.
 
> **Demo only. This is not a medical device.** Do not rely on it for real medication, and use fake data.
 
**Live page:** https://hackcode18.github.io/MediMind/ (needs a private demo token)
 
## The problem
A reminder is only useful if it arrives. If sending fails and nobody notices, the user may assume all is well. MediMind is a small system for exploring that problem.
 
## How it works
![Workflow](medimind-workflow.png)
 
1. The browser sends a reminder to API Gateway.
2. The API Lambda checks the demo token and validates the input.
3. It saves the reminder in DynamoDB as `SCHEDULED`.
4. It creates a one-time EventBridge Scheduler schedule.
5. At the due time, Scheduler invokes the sender Lambda.
6. The sender publishes to SNS, which emails the subscribed address.
7. The sender marks the reminder `SENT`.
`SENT` means SNS accepted the message. It does not prove the email reached the inbox or was read.
 
## AWS services
| Service | Role | Why |
|---|---|---|
| API Gateway (HTTP API) | Public endpoint | Simple and serverless |
| Lambda (Python 3.13) | API and sender | No servers to run |
| DynamoDB | Reminder records | Simple key-value storage |
| EventBridge Scheduler | One-time schedules | No polling; schedules delete themselves after completion |
| SNS | Email delivery | Quick email setup |
| IAM | Permissions | Roles for each function and the scheduler |
| AWS SAM | Infrastructure as code | Repeatable deployment |
 
The web page is a single HTML file hosted on GitHub Pages.
 
## Project layout
![project webpage](p.png)

```
template.yaml   AWS resources
api/app.py      create and list reminders
send/app.py     send a due reminder
index.html      web page
```
 
## Deploy your own
Needs an AWS account. AWS CloudShell already includes the AWS CLI and SAM CLI.
 
```
git clone https://github.com/Hackcode18/MediMind.git
cd MediMind
sam deploy --guided
```
- Enter a stack name, region, your email and a token of 16 or more characters.
- Allow IAM role creation. Answer `y` to the "no authentication" prompts (see Security).
- Click the confirmation link SNS emails you.
- Open the page, enter your `ApiUrl` and token under **Connection**.
Remove everything with `sam delete`.
 
## API
Both calls need the header `x-demo-token`.
 
| Call | Body | Result |
|---|---|---|
| `POST /reminders` | `{"name","medicine","minutes"}` (2 to 1440) | `201` with the reminder |
| `GET /reminders` | none | up to 50 reminders |
 
Errors: `401` wrong token, `400` invalid input.
 
## Security
**In place:** shared token compared in constant time; token passed as a hidden deploy parameter and not stored in this repo; input length and range checks; page renders data as text; schedule creation limited to the `medimind-*` name prefix.
 
**Limits:** the authentication is one shared token checked inside Lambda, with no user accounts. The token is held in a Lambda environment variable. CORS allows any origin. No custom rate limits are set. The API endpoint is reachable from the internet.
 
## Pros
- Serverless, with usage-based pricing and no servers to patch
- Reminders run even when the browser is closed
- Small codebase, defined in one template
- Status is visible on the page
## Cons and known limitations
- No dead-letter queue or alarm, so a reminder that finally fails can go unnoticed
- Retry behaviour is left at AWS defaults
- If schedule creation fails after the record is saved, it stays `SCHEDULED`
- A retried send could email twice
- All emails go to one subscribed address
- One-time reminders only; no edit or cancel
- Listing uses a limited table scan, so with many records it may omit recent ones
- No automated tests in the repo yet
## Cost
Light demo use is expected to cost very little, but check current AWS pricing and your credits, and set a budget alert.
 
## Well-Architected review
**Status: not yet run.** This section will record the finding from the Agent Toolkit Well-Architected Review skill, why it was chosen, what changed, and measured before and after results.
 
## Future work
These are ideas, not existing features.
- Dead-letter queue, alarms and safe retries
- Sign-in with Amazon Cognito and per-user reminders
- Recurring reminders, edit and cancel
- "I took it" confirmation and caregiver escalation
- SMS or push notifications
- Query by user and time instead of scanning
- Automated tests and CI
## Built with
Built for the "Let the Agent Review you" hackathon, with help from an AI assistant (Claude).
 
