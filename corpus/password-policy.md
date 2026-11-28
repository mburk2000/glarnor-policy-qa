# Password and Authentication Policy

| Field | Value |
|---|---|
| Document ID | ISP-003 |
| Version | 4.0 |
| Owner | Head of IT |
| Effective | 1 June 2025 |
| Review cycle | Annual |
| Classification | Internal |

> Fictional company — synthetic test data. Based on NIST SP 800-63B guidance.

## 1. Purpose

This policy defines requirements for passwords and other authentication methods to protect Glarnor accounts against unauthorised access.

## 2. Password requirements

### 2.1 Minimum length

| Account type | Minimum length |
|---|---|
| Standard user accounts | 14 characters |
| Privileged accounts (administrators, domain admins, OT engineering accounts) | 20 characters |
| Service accounts | 25 characters, randomly generated |

Passphrases of several words are recommended. There are no mandatory complexity rules (e.g. special characters), but passwords must not appear on the company block list.

### 2.2 Prohibited passwords

2.2.1 Passwords must not contain the company name, the user's name, or common words such as "Glarnor", "Summer2025" or "Password".

2.2.2 New passwords are checked against a list of known breached passwords.

2.2.3 The same password must not be used for company and private accounts.

### 2.3 Password changes

| Account type | Change interval |
|---|---|
| Standard user accounts | No scheduled change. Change immediately if compromise is suspected or on request by IT Security. |
| Privileged accounts | Every 90 days, and immediately after use of a break-glass account |
| Service accounts | At least every 365 days, or managed automatically by the privileged access management (PAM) system |

### 2.4 Account lockout

Accounts are locked for 15 minutes after 10 consecutive failed login attempts.

## 3. Multi-factor authentication (MFA)

3.1 MFA is mandatory for:
- all remote access (see ISP-004),
- all privileged accounts,
- all cloud services holding Internal or higher classified data,
- all access to OT systems from outside the production zone.

3.2 Approved MFA methods are phishing-resistant FIDO2 security keys and the company authenticator app with number matching. SMS codes are not permitted.

## 4. Privileged accounts

4.1 Administrators use a separate privileged account, which must not be used for email or internet browsing.

4.2 Privileged credentials are stored and checked out through the PAM system. Sessions on critical systems are recorded.

## 5. Storage and sharing

5.1 Passwords must be stored only in the company password manager.

5.2 Passwords must never be shared, including with colleagues, IT staff or contractors. IT staff will never ask for a user's password.

5.3 Shared accounts are prohibited except for documented OT operator panels where a technical limitation exists; such accounts require CISO approval.
