# Security policy

## Reporting a vulnerability

Please report it privately. On GitHub, open this repository's **Security** tab and choose **Report a
vulnerability** to create a private security advisory. Do not open a public issue for a vulnerability.

A useful report has: what you found, the route or file, steps to reproduce, and what you think the impact is.
This is a solo, volunteer project built for a hackathon. There is no bounty and no guaranteed response time,
but reports are welcome and will be read.

## Scope

In scope:
- The code in this repository: the backend (`src/backend`, including `template.yaml`), the frontend
  (`src/frontend`) and the docs.
- Mistakes that could leak a secret, bypass the admin key, return a Step Functions task token, or make the
  triage rules return GREEN when a danger sign is present.

Out of scope:
- Denial-of-service or load testing against the live demo URL. Please do not run it.
- Social engineering, and anything that needs access to the author's accounts or devices.
- Third-party services (AWS, Telegram, Open-Meteo, OpenStreetMap). Report those to the vendor.
- Findings already listed as known limits in `docs/ORR.md`, `docs/WELL_ARCHITECTED.md` and `docs/AUDIT_LOG.md`.
  These include no authentication on the public write routes (`/checkin`, `/visit`, `/ack`, `/sweep`,
  `/replay`), no API throttling, and secrets held as Lambda environment variables. They are accepted for a
  demo with fictional data and would block a real deployment. A new detail on one of them is still welcome.

## The demo data is fictional

Every mother, baby, ASHA, ANM and village in Godi is fictional. No real person's data is stored or processed.
Please do not submit real personal or health data to the live demo or in a report.

Godi is not a medical device and does not give medical advice. It must not be used to make care decisions.

## Secrets

No key, token or credential should be in this repository. If you find one, report it privately as above so it
can be rotated (`docs/RUNBOOK.md`, RB-5).
