# 04. 공개 전 비식별화 점검

이 문서는 GitHub 공개 전에 마지막으로 확인하기 위한 점검 기록입니다. 회사 프로젝트는 코드 자체보다 설정값과 리소스명에서 내부 정보가 드러나는 경우가 많기 때문에, 코드가 동작하지 않더라도 공개 전에 반드시 확인해야 합니다.

## 공개하지 않는 항목

아래 항목은 공개 저장소에 남기지 않습니다.

- AWS Account ID
- Access Key / Secret Key / Session Token
- ECR Registry 전체 주소
- RDS Endpoint
- DB username/password
- S3 Bucket 실명
- Slack Webhook URL
- Salesforce auth URL, refresh token, access token
- GitHub organization/repository private URL
- Jenkins credential ID가 내부 시스템명을 포함하는 경우
- 고객사명, 회사명, 내부 시스템명
- 실제 고객 데이터 샘플
- 운영 장애 로그 원문
- `terraform.tfstate`, `.tfvars`, `.env`, kubeconfig

## 원본에서 주의가 필요했던 위치

| 위치 유형 | 위험 내용 | 공개용 처리 |
|---|---|---|
| Jenkinsfile environment | AWS Account ID, ECR, S3 URI, Git URL | placeholder와 샘플 registry로 변경 |
| Kubernetes values | ECR 주소, RDS endpoint, DB 계정/패스워드 | Kubernetes Secret 참조 방식으로 변경 |
| Terraform backend/network | 실제 state bucket, TGW ID, CIDR 정책 | 변수화 또는 샘플 값으로 변경 |
| Airflow common config | 실제 S3 bucket, 외부 시스템명 | Airflow Variable 또는 환경변수 참조로 변경 |
| DAG SQL/dbt models | 내부 테이블명/컬럼명 | `customer`, `orders`, `events`, `marketing_consent` 같은 일반명으로 재구성 |

## 치환 기준

| 원본 유형 | 공개용 예시 |
|---|---|
| 실제 회사명 | `commerce-company`, `sample-company` |
| 실제 AWS Account ID | `<AWS_ACCOUNT_ID>` |
| 실제 ECR | `<AWS_ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com` |
| 실제 S3 Bucket | `sample-data-platform-bucket` |
| 실제 DB Host | `sample-rds.cluster-xxxx.ap-northeast-2.rds.amazonaws.com` |
| 실제 업무 스키마 | `crm`, `orders`, `web`, `marketing` |
| 실제 고객 컬럼 | `customer_id`, `customer_name`, `phone`, `email` |
| 실제 Secret | Kubernetes Secret / Airflow Variable / AWS Secrets Manager 참조 |

## 로컬 검사 명령어

`ripgrep(rg)`가 설치되어 있으면 아래 명령으로 1차 점검합니다.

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

명령 결과가 나온다고 해서 전부 위험한 것은 아닙니다. 예를 들어 `<AWS_ACCOUNT_ID>` 같은 placeholder는 괜찮습니다. 다만 실제 계정, URL, 내부명으로 보이는 값은 반드시 제거합니다.

## 공개 방식

나쁜 방식은 회사 GitHub에서 받은 코드를 그대로 올리는 것입니다. 좋은 방식은 아래 순서입니다.

```text
1. 원본 코드를 분석한다.
2. 문제 해결 구조를 문서화한다.
3. 회사명, 계정, 엔드포인트, 테이블명, 시크릿을 제거한다.
4. 핵심 로직만 샘플 코드로 재구현한다.
5. README에서 비식별화된 재구현 프로젝트임을 명시한다.
```

## 최종 확인

공개 전에는 GitHub 웹 화면에서 한 번 더 봅니다. 로컬에서는 보이지 않던 파일명, commit message, 이미지 alt text, Mermaid node label, 주석에서 내부명이 남아 있을 수 있습니다.
