# Logging and Monitoring Policy

| Field | Value |
|---|---|
| Document ID | ISP-006 |
| Version | 2.0 |
| Owner | Head of IT |
| Effective | 1 January 2025 |
| Review cycle | Annual |
| Classification | Internal |

> Fictional company — synthetic test data.

## 1. Purpose

This policy defines which events are logged, how logs are protected and monitored, and how long they are retained, to detect and investigate security incidents.

## 2. Events to be logged

2.1 At minimum, the following events are logged:
- successful and failed logins, including MFA events,
- use of privileged accounts and changes to permissions,
- changes to security configurations (firewalls, endpoint protection, identity systems),
- access to Restricted repositories,
- remote access and vendor remote maintenance sessions,
- alerts from endpoint protection, DLP and network security systems,
- OT events from the industrial security monitoring system.

2.2 All systems synchronise time with the company NTP servers.

## 3. Collection and protection

3.1 Security logs are forwarded to the central security information and event management (SIEM) system, operated by Brisk IT Solutions AG under Glarnor supervision.

3.2 Logs are protected against modification and deletion. Administrators of a system must not be able to delete that system's logs.

3.3 Access to logs is limited to IT Security, the SIEM operations team and authorised investigators.

## 4. Retention

| Log type | Retention |
|---|---|
| Security logs (authentication, privileged activity, security alerts, remote access) | 12 months, of which the last 90 days are searchable online in the SIEM |
| Network flow data | 90 days |
| OT historian process data | 5 years (quality and product liability requirements) |
| Export transaction and licence records | 10 years (see ISP-011) |
| Video recordings of entrances | 30 days |

After the retention period, logs are deleted automatically unless they are subject to a legal hold or an ongoing investigation.

## 5. Monitoring

5.1 The SIEM is monitored 24/7 by the managed security operations service.

5.2 Critical alerts are escalated to the on-call IT Security engineer within 15 minutes.

5.3 Use cases and detection rules are reviewed quarterly by IT Security.

## 6. Privacy

6.1 Logs may contain personal data and are processed in line with the nDSG.

6.2 Logs are used for security, compliance and troubleshooting. They are not used for performance monitoring of individual employees.
