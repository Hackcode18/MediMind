What I built:
MediMind is a serverless medicine reminder system on AWS. Users set a 
reminder on a web page, and AWS emails them when it is due — even after 
the browser is closed. It uses API Gateway, Lambda, DynamoDB, EventBridge 
Scheduler and SNS, deployed with AWS SAM.

What the review skill found:
I ran the Agent Toolkit Well-Architected Review skill via Kiro CLI. The 
skill read my project files, fetched the live AWS Well-Architected Framework 
docs, and produced a full findings report across all six pillars.

The two most critical findings were directly related to the core purpose of 
the app — reliable medicine reminders:

1. The send Lambda was not idempotent. If it failed after sending the email 
but before updating DynamoDB, the retry would send a duplicate reminder. 
For a medicine reminder system, duplicate alerts are a real problem.

2. There was no dead-letter queue. If the Lambda failed all retries, the 
failure was silently dropped. The user would assume the reminder was sent 
when it was not.

Why I chose these fixes:
A medicine reminder that fails silently or sends duplicates is worse than 
no reminder at all. These were not polish issues — they were correctness 
bugs in the most important part of the system. The review gave me specific 
evidence and best practice IDs (REL04-BP04, REL05-BP04) that made the 
problem undeniable.

What I changed:
1. Added an idempotency guard to send/app.py — checks status before 
   publishing to SNS.
2. Added an SQS dead-letter queue to template.yaml as the OnFailure 
   destination for SendFunction.
3. Added two CloudWatch alarms — one on Lambda errors, one on DLQ depth.

The result is a system where failed reminders are captured and visible, 
duplicate sends are impossible, and errors trigger alerts within 1 minute.
