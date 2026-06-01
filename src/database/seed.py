from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.domain.finops import models
from src.domain.rag.chunker import chunk_document_by_sections
from src.domain.rag.prompt_manager import DEFAULT_PROMPTS, PromptManager

RAG_DOCS_DIR = Path(__file__).resolve().parents[2] / "data" / "rag_documents"


def seed_prompts(db: Session) -> None:
    pm = PromptManager(db)
    for name, content in DEFAULT_PROMPTS.items():
        existing = db.scalar(
            select(models.PromptVersion).where(
                models.PromptVersion.prompt_name == name,
                models.PromptVersion.is_active.is_(True),
            )
        )
        if not existing:
            pm.save_prompt(name, content, version="1.0.0", activate=True)


def seed_finops_data(db: Session) -> None:
    if db.scalar(select(models.CloudAccount).limit(1)):
        return

    aws = models.CloudAccount(provider="aws", account_id="111122223333", name="Production AWS")
    azure = models.CloudAccount(provider="azure", account_id="sub-prod-001", name="Production Azure")
    db.add_all([aws, azure])
    db.flush()

    services = [
        models.CloudService(provider="aws", service_name="Amazon EC2", category="compute"),
        models.CloudService(provider="aws", service_name="Amazon RDS", category="database"),
        models.CloudService(provider="aws", service_name="Amazon S3", category="storage"),
        models.CloudService(provider="aws", service_name="AWS Lambda", category="compute"),
        models.CloudService(provider="azure", service_name="Virtual Machines", category="compute"),
    ]
    db.add_all(services)
    db.flush()

    ec2, rds, s3, lambda_svc, vm = services

    resources = [
        models.CloudResource(
            resource_id="i-0abc123",
            provider="aws",
            service_id=ec2.id,
            account_id=aws.id,
            region="us-east-1",
            tags={"team": "platform", "env": "prod"},
            is_idle=False,
        ),
        models.CloudResource(
            resource_id="i-idle999",
            provider="aws",
            service_id=ec2.id,
            account_id=aws.id,
            region="us-east-1",
            tags={"team": "data"},
            is_idle=True,
        ),
        models.CloudResource(
            resource_id="i-untagged01",
            provider="aws",
            service_id=ec2.id,
            account_id=aws.id,
            region="eu-west-1",
            tags={},
            is_idle=False,
        ),
        models.CloudResource(
            resource_id="vm-prod-01",
            provider="azure",
            service_id=vm.id,
            account_id=azure.id,
            region="eastus",
            tags={"team": "finance"},
        ),
    ]
    db.add_all(resources)

    owners = [
        models.ResourceOwner(
            resource_id="i-0abc123", owner_email="platform-lead@company.com", team="platform"
        ),
        models.ResourceOwner(
            resource_id="i-idle999", owner_email="data-lead@company.com", team="data"
        ),
        models.ResourceOwner(
            resource_id="i-untagged01", owner_email="unknown@company.com", team="unassigned"
        ),
        models.ResourceOwner(
            resource_id="vm-prod-01", owner_email="finance-lead@company.com", team="finance"
        ),
    ]
    db.add_all(owners)

    months = [date(2025, 4, 1), date(2025, 5, 1)]
    cost_rows = []
    for month in months:
        multiplier = 1.15 if month.month == 5 else 1.0
        cost_rows.extend(
            [
                models.CostRecord(
                    provider="aws",
                    service_id=ec2.id,
                    account_id=aws.id,
                    month=month,
                    amount_usd=42000 * multiplier,
                ),
                models.CostRecord(
                    provider="aws",
                    service_id=rds.id,
                    account_id=aws.id,
                    month=month,
                    amount_usd=18000 * multiplier,
                ),
                models.CostRecord(
                    provider="aws",
                    service_id=s3.id,
                    account_id=aws.id,
                    month=month,
                    amount_usd=9000 * multiplier,
                ),
                models.CostRecord(
                    provider="aws",
                    service_id=lambda_svc.id,
                    account_id=aws.id,
                    month=month,
                    amount_usd=6000 * multiplier,
                ),
                models.CostRecord(
                    provider="azure",
                    service_id=vm.id,
                    account_id=azure.id,
                    month=month,
                    amount_usd=22000,
                ),
            ]
        )
    db.add_all(cost_rows)

    budgets = [
        models.Budget(provider="aws", service_name="Amazon EC2", month=date(2025, 5, 1), budget_usd=38000, team="platform"),
        models.Budget(provider="aws", service_name="Amazon RDS", month=date(2025, 5, 1), budget_usd=15000, team="data"),
        models.Budget(provider="aws", service_name="Amazon S3", month=date(2025, 5, 1), budget_usd=8000, team="platform"),
        models.Budget(provider="aws", service_name=None, month=date(2025, 5, 1), budget_usd=70000, team=None),
    ]
    db.add_all(budgets)
    db.commit()


def seed_rag_documents(db: Session) -> None:
    if db.scalar(select(models.RagDocument).limit(1)):
        return

    doc_files = {
        "cloud_tagging_policy.md": ("tagging", "aws", None),
        "budget_policy.md": ("budget", "aws", None),
        "cost_anomaly_policy.md": ("anomaly", "aws", None),
        "reserved_instances_guide.md": ("optimization", "aws", "Amazon EC2"),
        "idle_resource_policy.md": ("idle", "aws", "Amazon EC2"),
        "kubernetes_cost_allocation.md": ("allocation", "aws", "Amazon EKS"),
    }

    for filename, (policy_type, provider, service) in doc_files.items():
        path = RAG_DOCS_DIR / filename
        if not path.exists():
            continue
        content = path.read_text(encoding="utf-8")
        doc_id = filename.replace(".md", "")
        doc = models.RagDocument(
            doc_id=doc_id,
            title=doc_id.replace("_", " ").title(),
            policy_type=policy_type,
            provider=provider,
            service=service,
            content=content,
        )
        db.add(doc)
        db.flush()
        chunks = chunk_document_by_sections(content)
        for idx, chunk in enumerate(chunks):
            db.add(
                models.RagChunk(
                    doc_id=doc_id,
                    chunk_index=idx,
                    content=chunk,
                    chunk_metadata={
                        "policy_type": policy_type,
                        "provider": provider,
                        "service": service,
                        "doc_id": doc_id,
                    },
                )
            )
    db.commit()


def run_seed(db: Session) -> None:
    seed_finops_data(db)
    seed_rag_documents(db)
    seed_prompts(db)
