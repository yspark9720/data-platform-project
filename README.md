# Private AWS Data Platform

AWS private network 위에서 Airflow/dbt 배치를 운영하기 위해 정리한 샘플 저장소입니다.

원본 프로젝트는 회사 업무 코드라 그대로 공개하지 않았습니다. 이 저장소에는 실제 회사명, 계정 ID, endpoint, bucket, 테이블명, secret 값을 제거하고 같은 구조를 설명할 수 있는 예시만 넣었습니다.

## 구성 흐름

```mermaid
flowchart LR
    DEV[Commit] --> JK[Jenkins]
    JK --> ECR[ECR]
    JK --> VALUES[Helm values update]
    VALUES --> ARGO[ArgoCD]
    ARGO --> K8S[k3s]

    subgraph AWS[Private AWS]
        VPC[VPC / Private Subnet]
        RDS[(PostgreSQL RDS)]
        S3[(S3)]
        ECR
    end

    subgraph K8S[k3s cluster]
        AF[Airflow]
        DBT[dbt Runner]
        MON[Prometheus / Grafana / Loki]
    end

    AF --> RDS
    AF --> S3
    AF --> DBT
    DBT --> RDS
    MON --> K8S
    MON --> RDS
```

## Repository layout

```text
docs/
  01-overview.md          프로젝트 범위
  02-architecture.md      AWS / k3s / Airflow 구성
  03-deployment-flow.md   Jenkins, ECR, ArgoCD 배포 흐름
  04-data-pipeline.md     Airflow, dbt, FDW 처리 방식
  05-operations.md        운영하면서 분리해 둔 설정과 상태 관리

examples/
  terraform/              VPC, RDS module skeleton
  kubernetes/             Airflow values, ECR token refresher, exporter values
  cicd/                   Jenkinsfile, appConfigs.json
  airflow/                FDW sync DAG, dbt 실행 DAG, PostgreSQL helper
  dbt/                    mart model, cleansing macro
```

## Branch 역할

| 원본 브랜치 성격 | 담당 영역 | 이 저장소에 남긴 예시 |
|---|---|---|
| Terraform | VPC, subnet, RDS, S3, ECR, IAM | `examples/terraform` |
| Kubernetes | Airflow, Jenkins, ArgoCD, monitoring | `examples/kubernetes` |
| Main | Dockerfile, Jenkinsfile, image build/deploy | `examples/cicd` |
| Dags | Airflow DAG, dbt model, helper code | `examples/airflow`, `examples/dbt` |

## 작업 범위

### Infrastructure

Terraform은 network, database 같은 단위로 모듈을 나눴습니다. private subnet 안에서 워크로드가 돌고, RDS/S3/ECR에 접근할 수 있도록 endpoint, security group, IAM 설정을 같이 맞추는 구조입니다.

이 저장소에는 실제 CIDR, TGW ID, bucket, DB endpoint를 넣지 않고 module skeleton만 남겼습니다.

### Kubernetes

EC2 위 k3s에 Airflow, dbt Runner, Jenkins, ArgoCD, monitoring stack을 올리는 구조입니다. private ECR 이미지를 사용하므로 imagePullSecret 갱신 CronJob도 같이 둡니다.

Airflow는 chart 내장 PostgreSQL에 묶이지 않도록 외부 RDS를 바라보는 형태로 정리했습니다.

### CI/CD

Jenkinsfile은 변경된 파일을 보고 필요한 컴포넌트만 빌드합니다. 컴포넌트별 Dockerfile, ECR repository, Helm values 경로는 `appConfigs.json`에 분리했습니다.

빌드가 끝나면 ECR에 이미지를 push하고, manifest 쪽 Helm values의 image tag를 변경합니다. 이후 ArgoCD가 변경된 manifest를 기준으로 클러스터에 반영합니다.

### Data pipeline

Airflow는 FDW 동기화, S3 파일 처리, dbt transform, 외부 시스템 refresh 작업을 실행합니다. dbt는 LV0 raw, LV1 standard, LV2 mart 흐름으로 정리했습니다.

FDW 동기화는 테이블 성격에 따라 두 가지로 나눴습니다.

- 일반 테이블: PostgreSQL `CREATE TABLE AS SELECT`로 복제
- 복호화 대상 테이블: Python batch fetch/insert 후 temp table swap

대상 테이블을 바로 덮지 않고 temp table에 먼저 넣은 뒤, 전체 적재가 끝났을 때만 swap하도록 했습니다.

## 실행 예시

```bash
# Jenkins 예시 파일 확인
cat examples/cicd/appConfigs.json

# Terraform skeleton 확인
terraform -chdir=examples/terraform init
terraform -chdir=examples/terraform validate

# dbt 예시 확인
cd examples/dbt
dbt parse
```

실제 배포용 값은 포함되어 있지 않기 때문에 그대로 apply하는 저장소는 아닙니다. 구조 확인과 코드 리뷰용 샘플에 가깝습니다.
