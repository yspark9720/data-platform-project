# 04. 공개 전에 지운 것들

회사 프로젝트 코드는 로직보다 설정값에서 문제가 생기기 쉽습니다. 변수명, bucket 이름, RDS endpoint, Jenkins credential ID 같은 데서 내부 정보가 그대로 드러날 수 있어서 GitHub에 올리기 전에 한 번 더 훑었습니다.

## 남기지 않은 값

- AWS Account ID
- Access Key, Secret Key, Session Token
- ECR Registry 전체 주소
- RDS Endpoint
- DB username/password
- S3 Bucket 실명
- Slack Webhook URL
- Salesforce auth URL, refresh token, access token
- GitHub organization/repository private URL
- 내부 시스템명이 들어간 Jenkins credential ID
- 회사명, 고객사명, 내부 시스템명
- 실제 고객 데이터 샘플
- 운영 장애 로그 원문
- `terraform.tfstate`, `.tfvars`, `.env`, kubeconfig

## 특히 확인한 위치

| 위치 | 확인한 것 | 공개용 처리 |
|---|---|---|
| Jenkinsfile | AWS Account ID, ECR, S3 URI, Git URL | placeholder로 변경 |
| Kubernetes values | ECR 주소, RDS endpoint, DB 계정/패스워드 | Secret 참조 방식으로 변경 |
| Terraform | backend bucket, TGW ID, 실제 CIDR | 변수 또는 샘플 값으로 변경 |
| Airflow config | 실제 S3 bucket, 외부 시스템명 | Airflow Variable/env 예시로 변경 |
| DAG/dbt | 내부 테이블명, 컬럼명 | `customer`, `orders`, `events` 같은 일반명으로 변경 |

## 치환 예시

| 원본에 있을 수 있는 값 | 공개용에서 사용한 형태 |
|---|---|
| 실제 회사명 | `sample-company` |
| 실제 AWS Account ID | `<AWS_ACCOUNT_ID>` |
| 실제 ECR 주소 | `<AWS_ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com` |
| 실제 S3 bucket | `sample-data-platform-bucket` |
| 실제 DB host | `sample-rds.cluster-xxxx.ap-northeast-2.rds.amazonaws.com` |
| 실제 업무 스키마 | `crm`, `orders`, `web`, `marketing` |
| 실제 고객 컬럼 | `customer_id`, `customer_name`, `phone`, `email` |
| 실제 Secret | Kubernetes Secret, Airflow Variable, AWS Secrets Manager 참조 |

## 로컬에서 돌려본 검사 명령어

```bash
# 민감 키워드
rg -n -i "password|secret|token|access_key|secret_key|webhook|credential|auth_url|private_key|AKIA|ASIA" .

# AWS 계정 ID처럼 보이는 12자리 숫자
rg -n "\b[0-9]{12}\b" .

# AWS 리소스 ID 형태
rg -n "\b(vpc|subnet|sg|i|tgw|rtb|igw|nat)-[0-9a-f]{8,}\b" .

# RDS endpoint
rg -n "rds\.amazonaws\.com" .

# S3/bucket 관련 문자열
rg -n "s3://|bucket|prod-|dev-|stg-" .
```

검사 결과가 나온다고 해서 전부 삭제 대상은 아닙니다. 예를 들어 `<AWS_ACCOUNT_ID>` 같은 placeholder나 샘플 host는 괜찮습니다. 다만 실제 계정, 실제 URL, 내부명처럼 보이는 값은 다시 확인했습니다.

## 공개 기준

원본 코드를 압축 해제해서 그대로 올리지 않았습니다. 먼저 구조를 보고, 설명에 필요한 부분만 샘플로 다시 만들었습니다.

```text
남긴 것: 구조, 처리 흐름, 실패 대응 방식, 설정 분리 방식
뺀 것: 회사명, 계정, endpoint, 실제 테이블명, 고객 데이터, secret, 내부 URL
```

마지막에는 GitHub 화면에서도 한 번 더 확인했습니다. 로컬 검색에서는 놓칠 수 있는 파일명, commit message, Mermaid label, 주석에도 내부명이 남을 수 있기 때문입니다.
