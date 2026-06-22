# 04. 보안·비식별화 체크리스트

회사 프로젝트를 포트폴리오로 만들 때 가장 중요한 문서입니다. GitHub 공개 전에 아래를 반드시 확인하세요.

## 1. 절대 공개 금지

- AWS Account ID
- Access Key / Secret Key / Session Token
- ECR Registry 전체 주소
- RDS Endpoint
- DB username/password
- S3 Bucket 실명
- Slack Webhook URL
- Salesforce auth URL, refresh token, access token
- GitHub organization/repository private URL
- Jenkins credential ID가 회사 내부 식별자로 쓰이는 경우
- 고객사명, 회사명, 내부 시스템명
- 실제 고객 데이터 샘플
- 운영 장애 로그 원문
- `terraform.tfstate`, `.tfvars`, `.env`, kubeconfig

---

## 2. 이번 코드에서 특히 조심할 부분

업로드 코드 기준으로 아래 유형이 보였습니다.

| 위치 유형 | 위험 | 공개용 처리 |
|---|---|---|
| Jenkinsfile environment | AWS Account ID, ECR, S3 URI, Git URL | `<AWS_ACCOUNT_ID>`, `<ECR_REGISTRY>`, `<S3_BUCKET>`로 치환 |
| Kubernetes values | ECR 주소, RDS endpoint, DB 계정/패스워드 | Secret 참조 방식으로 변경 |
| Terraform backend/network | 실제 state bucket, TGW ID | placeholder 변수화 |
| Airflow common config | 실제 S3 bucket | Airflow Variable 또는 환경변수 참조로 변경 |
| DAG SQL/dbt models | 내부 테이블명/컬럼명 | `customer`, `orders`, `events`, `marketing_consent` 같은 일반명으로 재구성 |

---

## 3. 공개용 치환 규칙

| 원본 유형 | 포트폴리오 치환 예시 |
|---|---|
| 실제 회사명 | `commerce-company`, `sample-company` |
| 실제 AWS Account ID | `123456789012` 또는 `<AWS_ACCOUNT_ID>` |
| 실제 ECR | `<AWS_ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com` |
| 실제 S3 Bucket | `sample-data-platform-bucket` |
| 실제 DB Host | `sample-rds.cluster-xxxx.ap-northeast-2.rds.amazonaws.com` |
| 실제 업무 스키마 | `crm`, `orders`, `web`, `marketing` |
| 실제 고객 컬럼 | `customer_id`, `customer_name`, `phone`, `email` |
| 실제 Secret | Kubernetes Secret / Airflow Variable / AWS Secrets Manager 참조 |

---

## 4. GitHub 올리기 전 로컬 검사 명령어

```bash
# 민감 키워드 검사
rg -n -i "password|secret|token|access_key|secret_key|webhook|credential|auth_url|private_key|AKIA|ASIA" .

# AWS 계정 ID 형태 검사
rg -n "\b[0-9]{12}\b" .

# AWS 리소스 ID 검사
rg -n "\b(vpc|subnet|sg|i|tgw|rtb|igw|nat)-[0-9a-f]{8,}\b" .

# RDS endpoint 검사
rg -n "rds\.amazonaws\.com" .

# S3 bucket 실명 검사
rg -n "s3://|bucket|prod-|dev-|stg-" .
```

---

## 5. 좋은 공개 방식

나쁜 방식:

```text
회사 GitHub에서 zip 받은 코드를 그대로 올림
```

좋은 방식:

```text
1. 원본 코드를 분석한다.
2. 문제 해결 구조를 문서화한다.
3. 테이블명/인프라명/계정/엔드포인트를 제거한다.
4. 핵심 로직만 샘플 코드로 재구현한다.
5. README에서 “비식별화된 재구현 프로젝트”라고 명시한다.
```
