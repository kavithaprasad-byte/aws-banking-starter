# Cloud‑Native Banking (AWS ECS Fargate Starter)

This is a **production‑leaning starter** for a containerized banking-style microservice app deployable on **AWS ECS on Fargate** with an **ALB**, **Amazon Aurora PostgreSQL**, **ECR**, **CloudWatch Logs**, and **AWS Secrets Manager**.

> ⚠️ This is a **starter**: edit names, CIDRs, and variables, then `terraform plan` before any deploys. It includes sane defaults and placeholders, not a fully complete bank.

---

## Architecture (high level)

```mermaid
flowchart LR
  A[Client (Web/Mobile)] -- HTTPS --> ALB[Application Load Balancer]
  subgraph VPC[App VPC]
    ALB -- /accounts* --> ACC[Accounts Service (ECS/Fargate)]
    ALB -- /payments* --> PAY[Payments Service (ECS/Fargate)]
    ACC <---> SQS[(SQS)]
    PAY <---> SQS
    ACC <---> EVB[(EventBridge Bus)]
    PAY <---> EVB
    ACC <-- Secrets --> SM[(Secrets Manager)]
    PAY <-- Logs/Traces --> CW[(CloudWatch + X-Ray)]
  end
  RDS[(Aurora PostgreSQL Serverless v2)] --- ACC
  RDS --- PAY
```

### Services
- `accounts` — sample FastAPI service (create/list account stubs)
- `payments` — sample FastAPI service (idempotent payment stub)
- `gateway` — NGINX for local dev routing; on AWS we use **ALB path-based routing**

### Infra (Terraform, opinionated)
- VPC with 2 public + 2 private subnets
- ECS cluster (Fargate) + task exec roles
- ECR repos for each service
- ALB + listeners + target groups for `/accounts*` and `/payments*`
- Aurora PostgreSQL (serverless v2) in private subnets
- Secrets Manager for DB creds & app config
- CloudWatch log groups per service

---

## Local development

```bash
# 1) build + start
docker compose up --build

# 2) open services
#   Accounts:  http://localhost:8080/accounts/healthz
#   Payments:  http://localhost:8080/payments/healthz
```

## Deploy (outline)
1. **Bootstrap**: create an S3 backend + DynamoDB table for Terraform state (or use local first).
2. `cd infra/terraform && terraform init && terraform apply`
3. Build & push images to **ECR**; update task defs to point to the new image tags.
4. Verify ALB DNS; attach **AWS WAF** if needed; add **ACM** cert and HTTPS.
5. Add CI/CD using the provided GitHub Actions example.

---

## Security notes
- Store all secrets in **AWS Secrets Manager** and reference via task env at runtime.
- Use **AWS WAF** on ALB, **GuardDuty**, **CloudTrail**, CloudWatch alarms; enable **X‑Ray** tracing.
- Consider **PCI DSS** scope reduction: isolate payments/ledger; strict SGs; minimize PII; tokenization.
- Add image scanning (ECR scan), SAST/DAST, SBOMs, and runtime rules (e.g., Falco).

---

## What’s included
- Two FastAPI services with health checks and stub endpoints
- Dockerfiles for each service
- `docker-compose.yml` for local dev (PostgreSQL included)
- Terraform skeleton to stand up ECS + ALB + Aurora + ECR + logs + secrets
- GitHub Actions workflow to build/push and run Terraform

---

## Next steps (you)
- Replace CIDRs, names, domains; wire your own VPC/state backends.
- Add real schema/migrations (Alembic) and business logic (double‑entry ledger).
- Add idempotency keys + outbox pattern for payments; DLQs for SQS consumers.
- Introduce canaries and chaos testing before production.
