# Real-Time AIOps Incident Triage & Auto-Remediation Pipeline
### Reference Architecture — Azure Log Analytics × Event Hubs × AI Foundry Agent × Azure Functions × Grafana

> This is a sanitized, standalone reference implementation recreating enterprise AIOps patterns. No real ANZ Bank infrastructure, subscription IDs, logs, or credentials are included.

---

## 1. Executive Summary

**The operational problem.** Production cloud platforms emit continuous telemetry across hundreds of resources. Even minor, repetitive incidents (transient pod restarts, stalled workers, quota/disk pressure, or noisy threshold spikes) frequently page on-call SREs—creating alert fatigue and pulling engineers away from high-severity reliability work.

**The solution.** An event-driven **AIOps pipeline** that:
1. Streams real-time telemetry from **Azure Log Analytics Workspace** via **Azure Event Hubs** (diagnostic export).
2. Scans and enriches incoming log batches using an **AI Triage Agent** (Azure AI Foundry + Python) to classify routine noise, active incidents, major incidents, and emerging failure patterns.
3. Routes **routine, low-risk incidents** to a deterministic **Azure Function App** for allowlisted auto-remediation—resolving smaller issues automatically without paging on-call SREs.
4. Escalates **only high-impact or unresolved incidents** (with enriched context and triage summary) to the SRE/on-call team.
5. Visualizes ingestion, auto-remediation outcomes, and escalation trends in **Azure-integrated Grafana** dashboards.

---

## 2. Architecture

```mermaid
flowchart LR
    LA["Azure Log Analytics Workspace<br/>(Platform & App Telemetry)"] -->|Diagnostic Export| EH["Azure Event Hubs<br/>(Real-Time Stream)"]
    EH --> AG["AI Triage & Enrichment Agent<br/>(Azure AI Foundry + Python)"]
    AG -->|Routine / Allowlisted Issue| FN["Azure Function App<br/>(Deterministic Auto-Remediation)"]
    AG -->|High-Impact / Unresolved| SRE["On-Call SRE Escalation<br/>(Enriched Incident Context)"]
    FN -->|Execution Status & Audit| LA
    LA --> GRAF["Azure Managed Grafana<br/>(Live Health & Remediation Dashboards)"]
```

### Design & Safety Principles
- **Separation of Reasoning vs. Execution:** The AI agent never executes arbitrary shell commands or direct infrastructure mutations. It outputs a structured triage decision (`auto_remediate` vs. `escalate_sre`) referencing a strict **allowlisted remediation action ID**.
- **Deterministic Function App Guardrails:** The Azure Function App validates every action against an explicit allowlist (`ALLOWED_ACTIONS`), enforces cooldown/idempotency checks, and records every action in an audit log.
- **Least-Privilege Identity & Network Isolation:** Separate User-Assigned Managed Identities (`id-aiops-triage` vs. `id-aiops-remediator`), Private Endpoints for Event Hubs / AI Foundry / Key Vault, and zero static secrets in code.

---

## 3. Repository Structure

```text
aiops-incident-auto-remediation/
├── infra/
│   └── main.tf                         # Terraform: Event Hubs, Managed Identities, Function App, Managed Grafana
├── agent/
│   └── triage_agent.py                 # Event Hub consumer, context enrichment & AI Foundry triage classifier
├── remediation_function/
│   └── function_app.py                 # Azure Function App with allowlisted safe remediation handlers
└── README.md
```

---

## 4. How the Flow Works

| Stage | Component | Responsibility |
|---|---|---|
| **1. Telemetry Streaming** | Log Analytics → Event Hubs | Near real-time forwarding of filtered diagnostic/platform error logs |
| **2. Context Enrichment** | `triage_agent.py` | Groups burst events, enriches resource/environment metadata, and queries historical runbook context |
| **3. Classification & Risk** | Azure AI Foundry Model | Classifies severity (`minor_routine`, `incident`, `major_incident`, `predictive_risk`) and recommends action |
| **4. Safe Auto-Remediation** | `function_app.py` | Executes pre-approved, bounded actions for smaller issues so SREs are not paged unnecessarily |
| **5. Escalation & Dashboards** | Grafana + SRE Alerting | Escalates unresolved or high-impact issues with full root-cause context; tracks live trends in Grafana |

---

## 5. What This Doesn't Include
Real enterprise logs, production subscription IDs, tenant credentials, or internal runbook content—all endpoints, payloads, and resource names are synthetic placeholders for demonstration.
