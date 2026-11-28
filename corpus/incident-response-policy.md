# Incident Response Policy

| Field | Value |
|---|---|
| Document ID | ISP-007 |
| Version | 3.1 |
| Owner | CISO |
| Effective | 1 May 2025 |
| Review cycle | Annual and after each major incident |
| Classification | Internal |

> Fictional company — synthetic test data. Based on NIST SP 800-61.

## 1. Purpose

This policy defines how Glarnor detects, reports, handles and learns from information security incidents.

## 2. Definitions

2.1 **Security event:** an observable occurrence that may affect security (e.g. a failed login).

2.2 **Security incident:** an event that has compromised, or is likely to compromise, confidentiality, integrity or availability.

2.3 **Data breach:** a security incident that leads to loss, unauthorised disclosure or modification of personal data or Restricted data.

## 3. Roles

| Role | Responsibility |
|---|---|
| Service Desk (Brisk IT Solutions AG) | Receives reports 24/7, opens the ticket, escalates |
| IT Security on-call | Triage, initial containment |
| Incident Manager (CISO or deputy) | Leads the response for severity High and Critical |
| Crisis team | Executive Board members, Legal, Communications, Data Protection Advisor; convened for Critical incidents |

## 4. Severity levels

| Severity | Example |
|---|---|
| Low | Single malware detection, cleaned automatically |
| Medium | Compromised standard user account, no data access confirmed |
| High | Confirmed access to Confidential data, ransomware on a single system |
| Critical | Data breach, production stoppage, ransomware spreading, compromise of OT systems |

## 5. Phases

5.1 Preparation, 5.2 Detection and analysis, 5.3 Containment, 5.4 Eradication, 5.5 Recovery, 5.6 Lessons learned. Playbooks for ransomware, phishing, data breach and OT incidents are maintained by IT Security.

## 6. Reporting

### 6.1 Internal reporting by users

Any user who notices a suspected incident must report it to the Service Desk **immediately, at the latest within 1 hour** of noticing it. Users must not investigate on their own or delete evidence.

### 6.2 Escalation to the CISO

A **confirmed data breach** must be reported to the CISO **within 24 hours** of confirmation. Incidents rated Critical must be reported to the CISO immediately by phone, regardless of the time of day.

### 6.3 External notification

6.3.1 Where a breach of personal data is likely to result in a high risk for the persons affected, Glarnor notifies the Federal Data Protection and Information Commissioner (FDPIC) as soon as possible, as required by the nDSG. Glarnor's internal target for this notification is **72 hours** after confirmation.

6.3.2 Affected individuals are informed where required by law or where it helps protect them.

6.3.3 Customers are notified in line with contractual obligations. Contract terms may require shorter deadlines.

6.3.4 Cyberattacks on critical infrastructure are reported to the Federal Office for Cybersecurity (BACS) where legally required. External notifications are decided by the crisis team.

## 7. Third parties

Fabrikon Services GmbH and Brisk IT Solutions AG must report incidents affecting Glarnor to the Service Desk within 1 hour of detection (see ISP-009).

## 8. Evidence and documentation

8.1 Evidence is preserved in line with forensic best practice (chain of custody).

8.2 Every incident rated High or Critical is followed by a lessons-learned review within 10 working days.
