# Private AWS 기반 데이터 플랫폼 구축·운영

회사에서 다룬 데이터 플랫폼 구조를 공개 가능한 수준으로 다시 정리한 저장소입니다. 원본 코드는 그대로 옮기지 않았고, 회사명, 계정 ID, 엔드포인트, 실제 테이블명, 고객 데이터, 시크릿은 모두 제거했습니다.

단순히 Airflow DAG만 있는 프로젝트는 아니었습니다. AWS 인프라, k3s/Kubernetes, Jenkins 배포, Airflow/dbt 배치, 모니터링 구성이 서로 물려 있었기 때문에 이 저장소도 그 흐름을 따라 나눠서 정리했습니다.

## 구조

```mermaid
flowchart LR
    subgraph AWS[Private AWS]
        VPC[VPC / Private Subnets]
        EC2[EC2 k3s Nodes]
        RDS[(PostgreSQL RDS)]
        S3[(S3)]
        ECR[(ECR)]
    end

    subgraph K8S[k3s Cluster]
        AF[Airflow]
        DBT[dbt Runner]
        JK[Jenkins]
        ARGO[ArgoCD]
        MON[Prometheus / Grafana / Loki]
    end

    subgraph PIPE[Data Pipeline]
        FDW[FDW Sync]
        LV1[dbt LV1]
        LV2[dbt LV2 Mart]
        EXT[CRM / Data Cloud]
    end

    VPC --> EC2
    EC2 --> K8S
    JK --> ECR
    JK --> ARGO
    ARGO --> K8S
    AF --> FDW
    FDW --> RDS
    AF --> DBT
    DBT --> LV1 --> LV2
    AF --> S3
    LV2 --> EXT
    MON --> K8S
    MON --> RDS
```

## 브랜치별로 맡고 있던 역할

| 영역 | 원본에서 맡던 역할 | 공개용으로 남긴 내용 |
|---|---|---|
| Terraform | AWS 네트워크, RDS, S3, ECR, IAM 구성 | 모듈 분리 구조와 변수 예시 |
| Kubernetes | Airflow, Jenkins, ArgoCD, 모니터링 구성 | Helm values와 Secret 참조 예시 |
| Main | Dockerfile, Jenkinsfile, 이미지 빌드/배포 | 변경 감지 기반 선택 빌드 예시 |
| Dags | Airflow DAG, dbt 모델, helper 코드 | FDW 동기화와 dbt mart 예시 |

## 내가 주로 정리한 부분

### 1. Terraform / AWS

VPC, Subnet, Security Group, RDS, S3, ECR, IAM을 기능별로 분리해서 봤습니다. 서버와 DB는 Private Subnet 중심으로 두고, 운영 접근은 SSM과 제한된 포트포워딩을 사용하는 구조였습니다.

공개용 예시에서는 실제 CIDR, 계정 ID, bucket 이름, endpoint를 제거하고 모듈이 어떻게 나뉘는지만 남겼습니다.

### 2. Kubernetes / k3s

EC2 위 k3s 클러스터에서 Airflow, dbt Runner, Jenkins, ArgoCD, Grafana/Prometheus/Loki 계열 컴포넌트가 같이 동작하는 구조였습니다.

Private ECR 이미지를 사용하다 보니 imagePullSecret 만료 처리가 필요했고, 이 부분은 CronJob 예시로 따로 남겼습니다. DB 접속 정보처럼 공개하면 안 되는 값은 values 파일에 직접 적지 않고 Secret을 참조하는 방식으로 바꿨습니다.

### 3. Jenkins / GitOps

Jenkinsfile은 모든 이미지를 매번 빌드하지 않고, 변경된 파일 기준으로 필요한 컴포넌트만 빌드하는 흐름이었습니다. `appConfigs.json`에 Dockerfile 경로, ECR repository, Helm values 경로, image tag 위치를 모아두고 Jenkins가 이 파일을 읽어 처리합니다.

빌드가 끝나면 ECR에 push하고, manifest branch의 Helm values image tag를 바꿉니다. 이후 ArgoCD가 Git 변경분을 보고 클러스터에 반영하는 구조입니다.

### 4. Airflow / dbt

Airflow는 FDW 동기화, S3 파일 처리, dbt 변환, 외부 시스템 refresh 작업을 실행했습니다. dbt는 LV0 Raw, LV1 Standardized, LV2 Mart 흐름으로 나뉘어 있었습니다.

FDW 동기화는 특히 신경 쓴 부분입니다. 복호화가 필요 없는 테이블은 CTAS로 빠르게 복제하고, 복호화가 필요한 테이블은 Python batch 경로로 분리했습니다. target table을 바로 덮지 않고 temp table에 먼저 적재한 뒤 성공했을 때만 swap하도록 해서 실패 시 기존 테이블이 깨지지 않게 했습니다.

## 저장소 구성

| 경로 | 내용 |
|---|---|
| `docs/01-project-direction.md` | 이 저장소를 어떤 기준으로 정리했는지 |
| `docs/02-architecture.md` | AWS, k3s, Jenkins, Airflow/dbt 흐름 |
| `docs/03-code-review-summary.md` | 원본 브랜치를 보면서 공개용으로 분리한 내용 |
| `docs/04-security-redaction-checklist.md` | 공개 전에 지운 값과 점검 명령어 |
| `docs/05-interview-answer-script.md` | 면접에서 설명할 때 참고할 메모 |
| `docs/06-resume-bullets.md` | 이력서/경력기술서에 옮겨 쓸 문장 |
| `examples/airflow` | FDW 동기화 DAG, dbt 실행 DAG, PostgreSQL helper |
| `examples/dbt` | 고객 mart 모델과 연락처 정규화 macro |
| `examples/cicd` | Jenkinsfile, appConfigs.json |
| `examples/terraform` | Terraform skeleton |
| `examples/kubernetes` | Helm values, ECR token refresher, Secret 참조 예시 |

## 공개하면서 뺀 것

- 회사명, 고객사명, 내부 시스템명
- AWS Account ID, ECR 주소, S3/RDS endpoint
- 실제 bucket, DB host, Git URL
- DB 계정, 패스워드, token, webhook
- 실제 테이블명, 컬럼명, 고객 데이터
- 운영 로그 원문, 장애 로그 원문
- `terraform.tfstate`, `.tfvars`, `.env`, kubeconfig

이 저장소는 원본 코드를 공개하기 위한 저장소가 아니라, 실제 운영 구조를 기반으로 다시 만든 샘플입니다. 완전히 동작하는 배포 세트를 목표로 하기보다는, 어떤 흐름으로 구성했고 어디를 조심해서 처리했는지를 남기는 데 맞췄습니다.
