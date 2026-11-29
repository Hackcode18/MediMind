# 💊 MediMind — Serverless Medicine Reminder on AWS

> **Hackathon:** [Let the Agent Review You](https://builder.aws.com/build/hackathons/7a94862a-95ea-37c2-9644-710d158a1316) · AWS Builder · Nov 25–30 2026

---
![html](mainpage.png)
## 📌 What I Built

MediMind is a fully serverless medicine reminder system. A user opens a web page, sets a reminder (name, medicine, time), and AWS sends them an email at the right moment — **even after the browser is closed**.

No servers to manage. No polling. Pure event-driven architecture.

**Core AWS services:**

| Service | Role |
|---|---|
| API Gateway (HTTP) | REST endpoints for the web UI |
| AWS Lambda (Python) | Business logic — create reminders, send emails |
| DynamoDB | Reminder storage |
| EventBridge Scheduler | Fires the send Lambda at the exact scheduled time |
| SNS | Delivers the email notification |
| AWS SAM | Infrastructure as code — one `sam deploy` and it's live |

<!-- SCREENSHOT: Add a screenshot of the web UI here -->
<!-- ![MediMind Web UI](./screenshots/ui.png) -->

---
![Workflow](medimind-workflow.png)
## 🏗️ Architecture

```
Browser → API Gateway → ApiFunction (Lambda)
                               ↓
                           DynamoDB  ←────────────────────┐
                               ↓                           │
                    EventBridge Scheduler                  │
                               ↓                           │
                        SendFunction (Lambda) ─── SNS ─→ Email
                               ↓
                       (on failure) → SQS Dead-Letter Queue
                                              ↓
                                    CloudWatch Alarm
```

<!-- SCREENSHOT: Add the architecture diagram here -->
<!-- ![Architecture](./medimind-workflow.png) -->

---

## 🔍 The Well-Architected Review

I ran the **Agent Toolkit Well-Architected Review skill** via the Kiro CLI against this project.

```
"Use the Well-Architected Review skill of Agent Toolkit to review this project."
```

The skill read my project files, fetched the live AWS Well-Architected Framework docs, and produced a full findings report across all six pillars.

<!-- SCREENSHOT: Add a screenshot of the review output / skill running in Kiro -->
<!-- ![Well-Architected Review Output](./screenshots/review-output.png) -->

### Two Critical Findings

The review surfaced two findings that cut directly at the core job of this app — **reliable delivery of medicine reminders**.

---

#### ❌ Finding 1 — Send Lambda Was Not Idempotent (`REL04-BP04`)

**The bug:**
If the Lambda successfully published to SNS (sent the email) but then crashed *before* updating DynamoDB to `SENT`, EventBridge would retry it. The user would receive a **duplicate reminder**.

```python
# BEFORE — no idempotency guard
def handler(event, context):
    item = table.get_item(Key={"id": event["id"]})["Item"]
    sns.publish(...)          # ← email sent
    table.update_item(...)    # ← if this crashes, retry sends a second email
```

**Why it matters:** A duplicate medicine reminder can cause someone to double-dose. This is not a polish issue — it is a correctness bug.

---

#### ❌ Finding 2 — No Dead-Letter Queue (`REL05-BP04`)

**The bug:**
If the Lambda failed all retries (network blip, DynamoDB throttle, any exception), the failure was silently dropped. The user would *assume* their reminder was sent. It was not.

**Why it matters:** A reminder that fails silently is worse than no reminder at all. The user has no way to know they missed their medication.

---

## ✅ What I Changed

### Fix 1 — Idempotency Guard in `send/app.py`

Check the current status *before* publishing to SNS. If it's already `SENT`, do nothing.

```python
# AFTER — idempotency guard
def handler(event, context):
    key = {"id": event["id"]}
    item = table.get_item(Key=key)["Item"]

    if item.get("status") == "SENT":          # ← guard added
        return {"already": "sent"}

    sns.publish(TopicArn=os.environ["TOPIC"],
                Subject="MediMind reminder",
                Message=f"{item['name']}: time for {item['medicine']}")

    table.update_item(Key=key,
                      UpdateExpression="SET #s = :s",
                      ExpressionAttributeNames={"#s": "status"},
                      ExpressionAttributeValues={":s": "SENT"})
```

Now, any retry after a partial failure is a safe no-op. Duplicate sends are impossible.

---
![mail](firstmail.png)
### Fix 2 — SQS Dead-Letter Queue in `template.yaml`

Added an SQS queue as the `OnFailure` destination for `SendFunction`. Every failed invocation lands here instead of disappearing.

```yaml
# AFTER — DLQ added to template.yaml
DeadLetterQueue:
  Type: AWS::SQS::Queue
  Properties:
    MessageRetentionPeriod: 1209600   # 14 days

SendFunction:
  Type: AWS::Serverless::Function
  Properties:
    ...
    EventInvokeConfig:
      OnFailure:
        Type: SQS
        Destination: !GetAtt DeadLetterQueue.Arn
```

---

### Fix 3 — CloudWatch Alarms

Two alarms were added so failures don't hide in silence:

| Alarm | Triggers when |
|---|---|
| `SendFunctionErrors` | Lambda errors > 0 in a 1-minute window |
| `DLQDepthAlarm` | DLQ has ≥ 1 message (a failed reminder) |

<!-- SCREENSHOT: Add a screenshot of the CloudWatch alarms in the AWS Console -->
<!-- ![CloudWatch Alarms](./screenshots/cloudwatch-alarms.png) -->

---

## 📊 Before vs After

| | Before | After |
|---|---|---|
| Duplicate sends | ❌ Possible on retry | ✅ Impossible (idempotency guard) |
| Silent failures | ❌ Dropped silently | ✅ Captured in SQS DLQ |
| Failure visibility | ❌ None | ✅ CloudWatch alarms within 1 min |
| Well-Architected pillars addressed | — | Reliability (REL04-BP04, REL05-BP04) |

---
![Dlq](DLQ.png)
![error](sendfunction.png)
## 🚀 Deploy It Yourself

**Prerequisites:** AWS CLI, AWS SAM CLI, Python 3.13

```bash
git clone https://github.com/Hackcode18/MediMind
cd MediMind

sam build
sam deploy --guided
# → Enter your email address when prompted
# → Check your inbox and confirm the SNS subscription
```

Once deployed, the SAM output prints your API URL. Open `index.html` locally (or host it anywhere) and point it at that URL.

---

## 📁 Project Structure

```
MediMind/
├── template.yaml          # SAM infrastructure (Lambda, DynamoDB, SNS, SQS, alarms)
├── api/
│   └── app.py             # ApiFunction — create & list reminders
├── send/
│   └── app.py             # SendFunction — idempotent email sender
├── index.html             # Frontend (single HTML file, no build step)
└── medimind-workflow.png  # Architecture diagram
```

---

## 🎥 Demo Video

<!-- Add your video link here -->
> _3-minute walkthrough: the state the review flagged → the fix → the improved result._

---

## 📎 Submission Links

- **Hackathon:** [Let the Agent Review You](https://builder.aws.com/build/hackathons/7a94862a-95ea-87c2-9644-710d158a1316/let-the-agent-review-you)
- **Code:** [github.com/Hackcode18/MediMind](https://github.com/Hackcode18/MediMind)

---

*Built with AWS SAM · Python 3.13 · Reviewed with the Agent Toolkit Well-Architected Review skill*
