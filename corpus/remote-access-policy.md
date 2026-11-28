# Remote Access Policy

| Field | Value |
|---|---|
| Document ID | ISP-004 |
| Version | 3.2 |
| Owner | Head of IT |
| Effective | 1 September 2025 |
| Supersedes | IT Guideline 2019 (IT-G-2019), Section 7 "Remote access" |
| Review cycle | Annual |
| Classification | Internal |

> Fictional company — synthetic test data.

## 1. Purpose and scope

1.1 This policy defines how employees and third parties may access Glarnor systems from outside company premises.

1.2 It applies to all remote access methods, including the zero-trust network access (ZTNA) client, the VPN, remote desktop gateways and web applications published to the internet.

## 2. Authentication

2.1 Multi-factor authentication (MFA) is mandatory for all remote access, including VPN, ZTNA and remote desktop access. There are no exceptions.

2.2 Approved MFA methods are defined in ISP-003, Section 3.

2.3 Remote sessions are disconnected after 12 hours and must be re-authenticated.

## 3. Devices

3.1 Remote access to company systems is permitted only from **company-managed devices** that meet the current compliance baseline (supported OS version, disk encryption, endpoint protection, current patches). Compliance is checked automatically at each connection.

3.2 **Personal devices** (BYOD) must not be used to access Confidential or Restricted data under any circumstances. Personal smartphones may be used only for company email and chat through the approved mobile app, which keeps company data in a protected container.

3.3 **Contractors** must use either a Glarnor-issued device or a device managed by their own employer that is registered with Glarnor IT and meets the compliance baseline in 3.1. Contractors must never use personal laptops to access Glarnor systems.

3.4 Lost or stolen devices must be reported to the Service Desk immediately so they can be blocked and wiped.

## 4. Access to the production network

4.1 Remote access to OT systems is permitted only through the OT jump host in line with ISP-010, Section 6.

4.2 Vendor remote maintenance sessions must be requested in advance and are enabled for the duration of the maintenance window only.

## 5. Working abroad

5.1 Remote work from outside Switzerland for more than 10 working days per year requires approval by the line manager and HR.

5.2 Access to export-controlled (Restricted) data from abroad requires prior approval by Trade Compliance, because access from another country can constitute an export (see ISP-011).

5.3 Remote access from countries under Swiss sanctions is blocked.

## 6. User obligations

6.1 Users must not connect from public computers (e.g. hotel business centres).

6.2 Users must ensure that screens cannot be viewed by others in public places.

6.3 Users must disconnect when remote access is no longer needed.
