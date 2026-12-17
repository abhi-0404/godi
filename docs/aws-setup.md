# Setup steps for Abhishek (about 15 minutes)

You do these yourself, so passwords and keys never pass through Claude. Region for everything: **Asia Pacific (Mumbai) ap-south-1**.

## 1. AWS deploy credentials
1. Sign in to the AWS console in Chrome: https://console.aws.amazon.com (top-right region: Mumbai).
2. Protect your credits first: Billing and Cost Management > Budgets > Create budget > "Zero spend" or a monthly cost budget of $10, with an email alert.
3. IAM > Users > Create user, name `godi-deployer`. Permissions: Attach policies directly > `AdministratorAccess` (hackathon only; delete the user after Dec 20).
4. Open the user > Security credentials > Create access key > "Command Line Interface (CLI)" > create. Keep this page open.
5. In **your own** PowerShell terminal (not in the Claude chat), run:
   ```
   uvx --from awscli aws configure --profile godi
   ```
   Paste the Access key ID and Secret access key when asked. Region: `ap-south-1`. Output: `json`.
6. Tell Claude "AWS done". Claude checks it with `aws sts get-caller-identity --profile godi`, which shows only the account id and user name, not the keys.

Bedrock Nova needs no access form; it turns on at the first call.

## 2. Telegram bot (the alert that buzzes on your phone in the video)
1. In Telegram, open **@BotFather**, send `/newbot`, name it e.g. `Godi Demo`, username e.g. `godi_demo_<something>_bot`.
2. BotFather replies with a token. Create the file `D:\personal\hackathons\WINTER HACKS\.env` (it is gitignored, so it never gets committed) containing one line:
   ```
   TELEGRAM_BOT_TOKEN=<paste token here>
   ```
3. Open your new bot in Telegram and send it `hi` (so it is allowed to message you).
4. Tell Claude "Telegram done". Claude passes the token to the deploy without printing it, then finds your chat id so the demo ASHA and ANM alerts go to your phone.

## 3. Student verification (for the Amazon fast-track)
If still pending: https://bit.ly/abc-verify
