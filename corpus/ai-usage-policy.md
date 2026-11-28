# Artificial Intelligence (AI) Usage Policy

| Field | Value |
|---|---|
| Document ID | ISP-008 |
| Version | 1.2 |
| Owner | CISO |
| Effective | 1 October 2025 |
| Review cycle | Every 6 months |
| Classification | Internal |

> Fictional company — synthetic test data.

## 1. Purpose

Glarnor supports the use of AI tools to improve productivity. This policy defines how AI tools may be used safely, protecting company data, customer data and export-controlled information.

## 2. Approved and non-approved AI tools

2.1 **Approved enterprise AI tools** are tools that IT and the CISO have assessed and contracted under an enterprise agreement, which ensures that company data is not used to train models, is retained for limited periods and is protected by company identity (SSO) and logging. The current list is published on the intranet. At the time of this version it includes:
- **Glarnor Assist**, the company AI assistant (enterprise subscription with SSO),
- the AI features built into the company office suite.

2.2 **Non-approved AI tools** are all other AI services, including free or personal accounts of public AI chatbots, browser extensions with AI features and AI-based translation or transcription websites.

2.3 Requests to approve a new AI tool are submitted to IT through the Service Desk.

## 3. Data that may be used with AI tools

| Classification | Approved enterprise AI tools | Non-approved AI tools |
|---|---|---|
| Public | Permitted | Permitted |
| Internal | Permitted | **Not permitted** |
| Confidential (e.g. customer data, customer contracts, pricing) | Permitted | **Not permitted** |
| Restricted (e.g. export-controlled technical data, formulas, process recipes) | **Not permitted** | **Not permitted** |

3.1 Pasting customer contracts, customer data or pricing into a public or personal AI chatbot is not permitted. Use an approved enterprise AI tool instead.

3.2 Restricted data must not be entered into any AI tool, including approved ones, because AI services may process data outside Switzerland, which can constitute an export of controlled technology (see ISP-011).

3.3 The company web gateway detects the use of non-approved AI services and applies DLP controls to block uploads of labelled Confidential or Restricted content.

## 4. Responsible use

4.1 Users remain responsible for all output they use. AI output must be checked for accuracy before it is used in decisions, customer communication or technical documents.

4.2 AI must not be used to make final decisions about individuals (e.g. hiring, performance assessment) without human review.

4.3 AI-generated content in customer-facing documents must be reviewed by a responsible employee.

## 5. AI agents and integrations

5.1 AI agents or integrations that can act on company systems (e.g. send emails, change records, run scripts) require a security review by IT Security before use.

5.2 Each agent uses its own identity with least-privilege permissions. Agents must not use a user's personal credentials.

5.3 Connections between AI tools and company data sources (e.g. MCP servers, connectors, plugins) must be approved by IT and are logged in line with ISP-006.

## 6. AI in production (OT)

AI tools must not be connected to the production network or used to control production processes without approval by the Head of Production Engineering and the CISO.

## 7. Incidents

Accidental input of Confidential or Restricted data into a non-approved AI tool is a security incident and must be reported to the Service Desk immediately (see ISP-007).
