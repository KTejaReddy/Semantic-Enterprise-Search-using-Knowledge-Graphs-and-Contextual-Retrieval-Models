"""Seed & demo data.

Creates system roles/permissions, the admin user, default settings, and —
when SEED_DEMO_DATA is enabled — a realistic enterprise document corpus
(security policies, HR docs, project docs, research) which flows through
the real ingestion pipeline (extraction -> graph -> embeddings), so the
platform demos with a populated knowledge graph out of the box.
"""

import logging
from typing import List

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.user import Permission, Role, User
from app.repositories.user_repo import PermissionRepository, RoleRepository, UserRepository

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# RBAC matrix: role -> permission codes
# ---------------------------------------------------------------------------
PERMISSION_DEFS = [
    # resource, code, name, action
    ("dashboard", "dashboard.read", "View Dashboard", "read"),
    ("documents", "documents.read", "View Documents", "read"),
    ("documents", "documents.write", "Upload Documents", "write"),
    ("documents", "documents.delete", "Delete Documents", "delete"),
    ("graph", "graph.read", "View Knowledge Graph", "read"),
    ("graph", "graph.write", "Edit Knowledge Graph", "write"),
    ("search", "search.read", "Semantic Search", "read"),
    ("assistant", "assistant.use", "Use AI Assistant", "use"),
    ("ai", "ai.providers.read", "View AI Providers", "read"),
    ("ai", "ai.providers.write", "Manage AI Providers", "write"),
    ("ai", "ai.providers.delete", "Delete AI Providers", "delete"),
    ("ai", "ai.prompts.write", "Manage Prompts", "write"),
    ("ai", "ai.models.read", "View Embedding Models", "read"),
    ("ai", "ai.models.write", "Manage Embedding Models", "write"),
    ("ai", "ai.logs.read", "View Inference Logs", "read"),
    ("users", "users.read", "View Users", "read"),
    ("users", "users.write", "Manage Users", "write"),
    ("users", "users.delete", "Delete Users", "delete"),
    ("analytics", "analytics.read", "View Analytics", "read"),
    ("reports", "reports.write", "Create Reports", "write"),
    ("settings", "settings.read", "View Settings", "read"),
    ("settings", "settings.write", "Manage Settings", "write"),
    ("admin", "admin.read", "Admin Overview", "read"),
    ("admin", "admin.audit.read", "View Audit Logs", "read"),
    ("lab", "lab.read", "Knowledge Graph Lab", "read"),
    ("lab", "lab.write", "Run Lab Experiments", "write"),
    ("collaboration", "collaboration.use", "Collaboration", "use"),
    ("timeline", "timeline.read", "Knowledge Timeline", "read"),
]

ROLE_DEFS = {
    "admin": {
        "name": "Administrator",
        "description": "Full platform control — users, settings, providers, graph, everything.",
        "permissions": [p[1] for p in PERMISSION_DEFS],
    },
    "knowledge_manager": {
        "name": "Knowledge Manager",
        "description": "Manages documents, knowledge graph, approvals and analytics.",
        "permissions": [
            "dashboard.read", "documents.read", "documents.write", "documents.delete",
            "graph.read", "graph.write", "search.read", "assistant.use",
            "ai.providers.read", "ai.prompts.write", "ai.models.read",
            "analytics.read", "reports.write", "timeline.read", "collaboration.use",
            "lab.read", "lab.write",
        ],
    },
    "analyst": {
        "name": "Research Analyst",
        "description": "Semantic search, knowledge exploration and reports.",
        "permissions": [
            "dashboard.read", "documents.read", "graph.read", "search.read",
            "assistant.use", "ai.prompts.read" if False else "analytics.read",
            "reports.write", "timeline.read", "collaboration.use", "lab.read",
        ],
    },
    "ai_engineer": {
        "name": "AI Engineer",
        "description": "Prompt studio, embedding models, retrieval settings, graph lab.",
        "permissions": [
            "dashboard.read", "documents.read", "documents.write", "graph.read", "graph.write",
            "search.read", "assistant.use", "ai.providers.read", "ai.providers.write",
            "ai.prompts.write", "ai.models.read", "ai.models.write", "ai.logs.read",
            "analytics.read", "lab.read", "lab.write", "timeline.read",
        ],
    },
}

# ---------------------------------------------------------------------------
DEFAULT_SETTINGS = [
    ("platform.allow_registration", "true", "security", False, "Allow open self-registration"),
    ("platform.maintenance_mode", "false", "security", False, "Maintenance mode flag"),
    ("retrieval.default_mode", "hybrid", "retrieval", False, "Default search mode"),
    ("retrieval.context_expansion", "true", "retrieval", False, "Enable query context expansion"),
    ("retrieval.rrf_k", "60", "retrieval", False, "Reciprocal rank fusion constant"),
    ("ai.default_provider_id", "", "ai", False, "Default AI provider for assistant"),
    ("ai.enable_citations", "true", "ai", False, "Always show citations in answers"),
    ("notifications.document_processed", "true", "notifications", False, "Notify on document processed"),
    ("security.mfa_enforced", "false", "security", False, "Enforce MFA for all users"),
    ("storage.auto_cleanup_days", "90", "storage", False, "Days to retain deleted documents"),
]

# ---------------------------------------------------------------------------
# Demo corpus
# ---------------------------------------------------------------------------
DEMO_DOCUMENTS: List[dict] = [
    {
        "title": "Enterprise Cybersecurity Policy",
        "category": "policy",
        "doc_type": "md",
        "author": "Sarah Mitchell",
        "description": "Company-wide information security policy covering access control, incident response, and encryption standards.",
        "content": """
Enterprise Cybersecurity Policy
Effective: January 2025

1. Purpose
This policy establishes the information security standards for the organization. Every employee, contractor, and partner must comply with these guidelines.

2. Access Control
Access to systems and data is granted on a least-privilege basis. The Cybersecurity department, led by Chief Information Security Officer Sarah Mitchell, approves all privileged access requests. Multi-factor authentication is mandatory for all administrators.

3. Incident Response
The Incident Response Team follows the NIST framework. Cybersecurity Analyst David Chen coordinates triage, containment, and recovery. All security incidents must be reported to the Security Operations Center within one hour.

4. Data Protection
All sensitive data must be encrypted at rest using AES-256 and in transit using TLS 1.2 or higher. The Data Protection Officer Anna Kowalski oversees compliance with GDPR and data retention policies.

5. Remote Work Security
Remote employees must connect through the corporate VPN. The VPN uses zero-trust architecture and device attestation. Personal devices require approval from the IT department.

6. Compliance
This policy aligns with ISO 27001, SOC 2, and GDPR requirements. Annual audits are performed by the Internal Audit team. Violations are escalated to the Compliance Committee chaired by Legal Director Robert Hughes.
""",
    },
    {
        "title": "HR Remote Work Policy",
        "category": "hr",
        "doc_type": "md",
        "author": "Anna Kowalski",
        "description": "Human resources policy governing hybrid and remote work arrangements, equipment, and expectations.",
        "content": """
HR Remote Work Policy
Version 3.0 — Approved by Human Resources

1. Overview
The Human Resources department recognizes flexible work arrangements. Employees may work remotely up to three days per week with manager approval.

2. Eligibility
Remote work is available to employees whose roles are compatible with distributed work. Department heads in the Human Resources department evaluate requests. Research projects may require on-site presence in the Research Labs.

3. Equipment
The IT department provides laptops, monitors, and VPN access. All equipment remains company property. Employees are responsible for maintaining a secure home office environment.

4. Communication
Teams use the internal collaboration platform. Daily standups are mandatory for Engineering teams. Managers must hold weekly one-on-ones with each team member.

5. Reimbursement
The Finance department reimburses approved internet and equipment expenses up to $100 monthly. Claims are submitted through the procurement portal.

6. Performance
Performance is measured by output, not hours. The Product team uses quarterly OKRs. All reviews are documented in the performance management system.
""",
    },
    {
        "title": "Project Atlas — AI Knowledge Platform",
        "category": "project",
        "doc_type": "md",
        "author": "James Rodriguez",
        "description": "Project charter and architecture for Project Atlas, an enterprise AI knowledge platform.",
        "content": """
Project Atlas — AI Knowledge Platform
Project Sponsor: Chief Technology Officer

1. Vision
Project Atlas builds an enterprise knowledge platform combining Knowledge Graphs and Dense Retrieval. The system uses FastAPI for the API layer, PostgreSQL for relational data, and Neo4j for the knowledge graph.

2. Team
Project Lead James Rodriguez manages the Engineering team. Maria Santos leads the Machine Learning team working on sentence-transformers, BGE embeddings, and FAISS vector search. Thomas Wright owns the Frontend team building the React and TypeScript dashboard.

3. Architecture
The platform uses a hybrid retrieval engine: BM25 keyword search, dense vector similarity with FAISS, and graph-based reasoning over the Neo4j knowledge graph. Document ingestion pipelines use spaCy for entity extraction and LangChain for orchestration.

4. Timeline
The project follows a quarterly roadmap. Phase 1 delivered document ingestion. Phase 2 delivers semantic search. Phase 3 delivers the AI assistant with citations and knowledge graph visualization using React Flow.

5. Success Metrics
The platform targets a 40% improvement in search relevance and a 50% reduction in time-to-find-information across the organization.

6. Dependencies
Key technologies: Python, FastAPI, React, TypeScript, PostgreSQL, Redis, Neo4j, FAISS, Docker, Kubernetes, Celery.
""",
    },
    {
        "title": "Q3 Research Report — Graph-Based Retrieval",
        "category": "research",
        "doc_type": "md",
        "author": "Maria Santos",
        "description": "Research findings on graph-augmented retrieval showing improved relevance over pure vector search.",
        "content": """
Q3 Research Report: Graph-Augmented Retrieval
Author: Maria Santos, Machine Learning Research

1. Abstract
This report evaluates hybrid retrieval combining dense vectors with knowledge graph reasoning. We compare BM25, dense retrieval, and a fused hybrid approach on the enterprise corpus.

2. Methodology
We indexed 5,000 enterprise documents using sentence-transformers with the BGE and E5 embedding models. The knowledge graph contains 12,000 entities and 45,000 relationships. Evaluation used Recall@10 and MRR.

3. Findings
Hybrid retrieval with reciprocal rank fusion improved Recall@10 by 23% over pure dense retrieval and 41% over BM25 keyword search. Graph expansion of query entities contributed the largest gains on organizational questions such as "who works on Project Atlas".

4. Embedding Models
BGE-base and E5-large both outperformed MiniLM on domain vocabulary. Combining FAISS with graph personalization delivered the best latency/quality trade-off.

5. Future Work
We plan to integrate ChromaDB as an alternative vector store, explore query rewriting with large language models, and evaluate GraphRAG patterns on the full corpus.

6. References
Lewis et al., 2020 — Retrieval-Augmented Generation. Kipf & Welling — Graph Convolutional Networks. Hamilton et al. — Inductive Representation Learning.
""",
    },
    {
        "title": "Data Privacy Guidelines (GDPR)",
        "category": "policy",
        "doc_type": "md",
        "author": "Anna Kowalski",
        "description": "Data privacy guidelines for handling personal data under GDPR with roles and responsibilities.",
        "content": """
Data Privacy Guidelines — GDPR Compliance

1. Scope
These guidelines apply to all processing of personal data by the organization, including employee records, customer data, and research participant data.

2. Data Protection Officer
The Data Protection Officer is Anna Kowalski. The DPO oversees privacy impact assessments and reports to the Legal department. The Compliance Committee supports GDPR enforcement.

3. Data Subject Rights
Data subjects may request access, rectification, and erasure of their personal data. Requests are handled by the Privacy Team within 30 days. All requests are logged in the privacy management system.

4. Data Retention
Personal data is retained only as long as necessary. The Records Management Policy defines retention schedules. Deleted data is purged from production systems and backups within 90 days.

5. Breach Notification
Data breaches must be reported to the DPO within 24 hours and to supervisory authorities within 72 hours. The Incident Response Team, led by Sarah Mitchell, coordinates breach response.

6. Training
All employees complete annual privacy training developed by the Human Resources department and the Legal team. Completion is tracked by the Learning Management System.
""",
    },
    {
        "title": "Engineering Onboarding Playbook",
        "category": "hr",
        "doc_type": "md",
        "author": "Thomas Wright",
        "description": "Onboarding guide for new engineers covering tools, culture, and first 90 days.",
        "content": """
Engineering Onboarding Playbook
Author: Thomas Wright, Frontend Team Lead

1. First Week
New engineers are assigned a buddy from the Engineering team. Access is provisioned by the IT department for GitHub, the CI/CD pipeline, and the internal wiki. Every new engineer completes the security awareness module from the Cybersecurity department.

2. Tech Stack
The Engineering team uses Python with FastAPI for backend services, React with TypeScript for frontends, and PostgreSQL for storage. Code is reviewed by senior engineers. Deployment uses Docker and Kubernetes.

3. Team Rituals
Daily standups at 9:30 AM. Weekly demo day on Fridays. Monthly engineering all-hands. The Research team presents findings quarterly.

4. First 90 Days
By day 30, new engineers ship their first feature. By day 60, they lead a small improvement. By day 90, they own a component of the product.

5. Documentation
All engineers contribute to the internal knowledge base. Documentation is reviewed by the Knowledge Manager. Key documents are indexed in the semantic search platform.
""",
    },
    {
        "title": "Cloud Infrastructure Standards",
        "category": "engineering",
        "doc_type": "md",
        "author": "David Chen",
        "description": "Standards for cloud infrastructure: accounts, networking, monitoring, and cost controls.",
        "content": """
Cloud Infrastructure Standards
Author: David Chen, Infrastructure Team

1. Cloud Accounts
All workloads run in the primary cloud account managed by the Infrastructure team. Production and staging environments are isolated using separate VPCs. Each service declares its infrastructure as code using Terraform.

2. Networking
Services communicate over private networks. Public endpoints are proxied through NGINX. TLS certificates are managed centrally and rotate automatically.

3. Monitoring
Every service emits metrics to Prometheus and traces to OpenTelemetry. Dashboards are maintained in Grafana. The SRE team, part of Infrastructure, owns alerting with a 15-minute response target.

4. Container Platform
Applications are packaged as Docker images and orchestrated with Kubernetes. Helm charts define deployments. CI/CD runs in GitHub Actions.

5. Cost Controls
Budget alerts are configured per environment. The Finance department reviews monthly cloud spend. Idle resources are automatically flagged and removed.

6. Security
The Cybersecurity department reviews infrastructure changes. Secrets are stored in a vault and injected at runtime. All infrastructure must comply with the Enterprise Cybersecurity Policy.
""",
    },
    {
        "title": "Marketing Strategy 2025",
        "category": "marketing",
        "doc_type": "md",
        "author": "Priya Sharma",
        "description": "Annual marketing strategy covering positioning, campaigns, and success metrics.",
        "content": """
Marketing Strategy 2025
Author: Priya Sharma, Marketing Director

1. Positioning
We position the Knowledge Intelligence Platform as the enterprise search solution that understands context. Our differentiators are the knowledge graph, hybrid retrieval, and explainable AI answers.

2. Target Segments
Primary segments are large enterprises, financial institutions, legal firms, healthcare organizations, and research universities. The Sales team targets accounts above 2,000 employees.

3. Campaigns
Q1 launches the flagship "Find Anything" campaign featuring the semantic search demo. Q2 focuses on the AI assistant with citations. Q3 showcases the knowledge graph explorer at industry events.

4. Content
The Content team publishes white papers, case studies, and technical blog posts. The Research team supports with benchmark data from the Q3 graph retrieval study.

5. Success Metrics
The 2025 targets: 120 qualified leads per quarter, 35% demo-to-trial conversion, and 20 enterprise deals closed. Marketing ROI is reviewed monthly by the Finance department.
""",
    },
    {
        "title": "Employee Handbook 2025",
        "category": "hr",
        "doc_type": "md",
        "author": "Anna Kowalski",
        "description": "The employee handbook: culture, benefits, conduct, and company values.",
        "content": """
Employee Handbook 2025
Published by Human Resources

1. Company Culture
Our values are ownership, curiosity, and collaboration. Every employee is expected to contribute to the internal knowledge base and help teammates find information faster.

2. Benefits
Full-time employees receive health insurance, retirement matching, and learning stipends. The People Operations team administers benefits. Questions are answered within 48 hours.

3. Code of Conduct
The Code of Conduct applies to all employees. Harassment and discrimination are prohibited. Reports are investigated confidentially by Human Resources and Legal.

4. Leave Policy
Employees receive 25 days of annual leave. The HR portal manages requests. Approval flows through the direct manager.

5. Performance Reviews
Reviews happen twice a year. The Engineering team and Product team use 360-degree feedback. Promotions are reviewed by the Talent Committee chaired by the Chief People Officer.

6. Knowledge Sharing
The company runs monthly knowledge-sharing sessions. Presentations are recorded and indexed in the knowledge platform. The Knowledge Manager curates the top contributions.
""",
    },
    {
        "title": "Financial Controls Policy",
        "category": "finance",
        "doc_type": "md",
        "author": "Rachel Kim",
        "description": "Financial controls, approval workflows, and procurement standards.",
        "content": """
Financial Controls Policy
Author: Rachel Kim, Chief Financial Officer

1. Approval Authority
Expenses below $5,000 require manager approval. Expenses between $5,000 and $50,000 require department head approval. Expenses above $50,000 require CFO approval and board notification.

2. Procurement
All procurement must follow the vendor selection process managed by the Procurement team. Vendors are vetted for security compliance by the Cybersecurity department. Contracts are reviewed by Legal.

3. Budgeting
Annual budgets are set by each department in the planning cycle. The Finance department monitors actuals monthly. Variances above 10% trigger a review meeting.

4. Audits
Internal audits occur quarterly. The Internal Audit team reports findings to the Audit Committee. External audits are performed annually by an independent firm.

5. Expense Reports
Expense reports must be submitted within 30 days. Receipts are required for amounts above $25. Fraudulent claims result in disciplinary action per the Employee Handbook.

6. Revenue Recognition
The Finance department follows ASC 606 for revenue recognition. Customer contracts are reviewed by the Legal department before booking.
""",
    },
    {
        "title": "Product Roadmap — Knowledge Suite",
        "category": "product",
        "doc_type": "md",
        "author": "Thomas Wright",
        "description": "The 2025 product roadmap for the Knowledge Suite covering releases and milestones.",
        "content": """
Product Roadmap — Knowledge Suite 2025
Owner: Thomas Wright, Director of Product

1. Vision
The Knowledge Suite delivers context-aware enterprise search. It combines semantic retrieval, knowledge graphs, and AI assistants in a single platform.

2. Release 1 (Q1): Foundations
Document ingestion for PDF, DOCX, Excel, and email. Entity extraction pipeline. Initial knowledge graph with React Flow visualization.

3. Release 2 (Q2): Intelligence
Hybrid retrieval engine with explainable scores. AI assistant with citations. Prompt studio for custom workflows. Analytics dashboard with usage insights.

4. Release 3 (Q3): Scale
Multi-tenancy readiness, SSO, audit logging, and role-based access. Knowledge graph lab with community detection and path analysis.

5. Release 4 (Q4): Ecosystem
Public API, webhooks, marketplace integrations. Trainer mode for domain adaptation. On-premise deployment via Docker and Kubernetes.

6. Metrics
The roadmap targets 90% document processing success, sub-300ms retrieval latency, and 95% user satisfaction in search quality surveys. The Machine Learning team tracks retrieval quality via the Q3 research benchmarks.
""",
    },
    {
        "title": "Incident Response Runbook",
        "category": "security",
        "doc_type": "md",
        "author": "Sarah Mitchell",
        "description": "Operational runbook for security incidents: detection, containment, eradication, recovery.",
        "content": """
Incident Response Runbook
Owner: Sarah Mitchell, CISO

1. Detection
Incidents are detected by SIEM alerts, endpoint telemetry, and user reports. The Security Operations Center monitors 24/7. Suspicious activity triggers a severity assessment.

2. Classification
Incidents are classified as SEV-1 (critical), SEV-2 (high), SEV-3 (medium), or SEV-4 (low). SEV-1 incidents page the on-call responder immediately and the CISO within 15 minutes.

3. Containment
Containment isolates affected systems while preserving forensic evidence. Network segmentation limits lateral movement. The Infrastructure team executes containment actions.

4. Eradication & Recovery
Root causes are eliminated and systems restored from verified backups. Recovery is validated before returning to production. Post-incident reviews are documented in the knowledge base.

5. Communication
Internal communications follow the crisis communication plan approved by Marketing. Regulatory notifications follow GDPR breach rules coordinated by the Data Protection Officer.

6. Lessons Learned
Every SEV-1 and SEV-2 incident produces a lessons-learned document. The Cybersecurity department tracks key metrics: time-to-detect, time-to-respond, and time-to-recover.
""",
    },
]

EXTRA_PROJECTS = [
    {
        "title": "Project Nexus — Data Platform Migration",
        "category": "project",
        "doc_type": "md",
        "author": "James Rodriguez",
        "description": "Migration of legacy data warehouses to the modern lakehouse platform.",
        "content": """
Project Nexus — Data Platform Migration
Sponsor: Chief Technology Officer

1. Overview
Project Nexus migrates the legacy data warehouse to a modern lakehouse architecture using Apache Spark and Kafka. The Infrastructure team owns the migration, led by David Chen.

2. Goals
The project targets a 3x reduction in data pipeline latency and a 50% reduction in infrastructure cost. Data quality standards are enforced by the Data Governance team.

3. Key People
James Rodriguez oversees the program. Maria Santos advises on ML feature stores. The Data Engineering team executes the migration in quarterly waves.

4. Data Catalog
All datasets are registered in the enterprise data catalog with lineage tracking. Compliance with the Data Privacy Guidelines is mandatory for all PII datasets, reviewed by Anna Kowalski.

5. Timeline
Wave 1 migrates sales data. Wave 2 migrates engineering and product analytics. Wave 3 enables real-time streaming use cases. The project concludes with a parallel-run validation period.

6. Related Initiatives
Project Nexus complements Project Atlas, sharing the Machine Learning team and infrastructure. Combined they form the company's AI infrastructure strategy.
""",
    },
    {
        "title": "Legal Contract Review Workflow",
        "category": "legal",
        "doc_type": "md",
        "author": "Robert Hughes",
        "description": "Standard workflow for reviewing and approving enterprise contracts.",
        "content": """
Legal Contract Review Workflow
Author: Robert Hughes, Director of Legal

1. Intake
All contracts are submitted through the contract management portal. Standard templates cover NDAs, MSAs, DPAs, and SOWs. The Legal Operations team triages requests within one business day.

2. Review
The assigned attorney reviews terms. The Cybersecurity department reviews security addendums. The Data Protection Officer reviews DPAs and data processing clauses under GDPR.

3. Approval
Contracts above the CFO threshold require Finance review by Rachel Kim. Contracts with revenue recognition impact follow ASC 606 guidance. Board-level contracts require committee approval.

4. Signatures
Approved contracts are executed with digital signatures through the e-signature platform. Executed copies are archived in the contract repository and indexed for search.

5. Renewals
The system tracks renewal dates and triggers alerts 60 days in advance. Renewal negotiation follows the same review workflow. The Sales team and Legal team coordinate enterprise renewals.

6. Related Policies
This workflow aligns with the Financial Controls Policy and the Procurement standards. All templates are maintained by the Legal department.
""",
    },
]

# ---------------------------------------------------------------------------
# Seed functions
# ---------------------------------------------------------------------------
def ensure_permissions(db: Session) -> None:
    perm_repo = PermissionRepository(db)
    existing = {p.code for p in perm_repo.list_all()}
    for resource, code, name, action in PERMISSION_DEFS:
        if code not in existing:
            db.add(Permission(code=code, name=name, resource=resource, action=action))
    db.commit()


def ensure_roles(db: Session) -> None:
    ensure_permissions(db)
    perm_repo = PermissionRepository(db)
    role_repo = RoleRepository(db)
    for code, defn in ROLE_DEFS.items():
        role = role_repo.get_by_code(code)
        if role is None:
            role = Role(code=code, name=defn["name"], description=defn["description"], is_system=True)
            db.add(role)
            db.flush()
        perms = [p for p in perm_repo.list_all() if p.code in defn["permissions"]]
        role.permissions = perms
    db.commit()


def ensure_admin(db: Session) -> None:
    if not settings.CREATE_ADMIN_ON_START:
        return
    repo = UserRepository(db)
    if repo.get_by_email(settings.ADMIN_EMAIL):
        return
    role = RoleRepository(db).get_by_code("admin")
    admin = User(
        email=settings.ADMIN_EMAIL,
        full_name="Platform Administrator",
        department="IT",
        title="System Administrator",
        role_id=role.id if role else 1,
        is_verified=True,
    )
    admin.set_password(settings.ADMIN_PASSWORD)
    db.add(admin)
    db.commit()
    logger.info("Created admin user %s", settings.ADMIN_EMAIL)


def ensure_demo_users(db: Session) -> None:
    if not settings.SEED_DEMO_DATA:
        return
    repo = UserRepository(db)
    role_repo = RoleRepository(db)
    demos = [
        ("knowledge.manager@enterprise.com", "Olivia Bennett", "knowledge_manager", "Knowledge Management", "Knowledge Manager"),
        ("analyst@enterprise.com", "Ethan Walker", "analyst", "Research", "Research Analyst"),
        ("ai.engineer@enterprise.com", "Sofia Reyes", "ai_engineer", "Machine Learning", "AI Engineer"),
    ]
    for email, name, role_code, dept, title in demos:
        if repo.get_by_email(email):
            continue
        role = role_repo.get_by_code(role_code)
        u = User(email=email, full_name=name, department=dept, title=title,
                 role_id=role.id if role else 3, is_verified=True)
        u.set_password("Demo@12345")
        db.add(u)
    db.commit()


def ensure_default_settings(db: Session) -> None:
    from app.repositories.system_repo import SettingRepository
    repo = SettingRepository(db)
    for key, value, category, is_secret, description in DEFAULT_SETTINGS:
        if repo.get_by_key(key) is None:
            repo.set_value(key, value, category, is_secret, description)


def seed_demo_documents(db: Session) -> None:
    """Seed the corpus through the real ingestion pipeline."""
    if not settings.SEED_DEMO_DATA:
        return
    from app.models.document import Document
    from app.repositories.document_repo import DocumentRepository
    from app.services.document_service import document_service

    repo = DocumentRepository(db)
    count = db.query(Document).count()
    if count > 0:
        logger.info("Documents already seeded (%d); skipping corpus", count)
        return

    admin = UserRepository(db).get_by_email(settings.ADMIN_EMAIL)
    created = 0
    for spec in DEMO_DOCUMENTS + EXTRA_PROJECTS:
        doc = Document(
            title=spec["title"],
            description=spec["description"],
            category=spec["category"],
            doc_type=spec["doc_type"],
            content=spec["content"],
            author=spec["author"],
            source="seed",
            status="uploaded",
            created_by=admin.id if admin else None,
        )
        db.add(doc)
        created += 1
    db.commit()
    logger.info("Seeded %d demo documents; processing...", created)
    # Process synchronously so first boot has a fully built knowledge graph
    docs = repo.search_meta(limit=200)
    for doc in docs:
        if doc.status != "processed":
            document_service.process_document(doc.id, user_id=admin.id if admin else None)


def seed_all() -> None:
    from app.db.session import SessionLocal
    db = SessionLocal()
    try:
        ensure_roles(db)
        ensure_admin(db)
        ensure_demo_users(db)
        ensure_default_settings(db)
        if settings.SEED_DEMO_DATA:
            seed_demo_documents(db)
        db.commit()
    finally:
        db.close()
