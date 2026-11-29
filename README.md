# MediMind (demo only, not a medical device)

Needs: AWS CLI (signed in), AWS SAM CLI, Python 3.13.

1. `sam build`
2. `sam deploy --guided`  (stack name: medimind; enter your email and a 16+ character token)
3. Click the confirmation link SNS emails you.
4. Open index.html, paste the ApiUrl output and your token, add a reminder (2 minutes).
5. Check your email, then press Refresh: status should be SENT.

Do not commit samconfig.toml, .aws-sam/ or your token.
Remove everything afterwards: `sam delete`
