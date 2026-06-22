# Private AWS Data Platform

AWS Private Subnet 환경에 데이터 처리 워크로드를 올리고, 인프라 생성부터 애플리케이션 빌드, Kubernetes 배포, Airflow/dbt 기반 배치 운영, 모니터링까지 하나의 흐름으로 관리한 데이터 플랫폼 프로젝트입니다.

원본 프로젝트는 회사 업무 코드이므로 이 저장소에는 실제 회사명, 계정 ID, 엔드포인트, 테이블명, 고객 데이터, 시크릿을 제거한 재구현 예시만 포함했습니다. 다만 구조와 문제 해결 방식은 실제 운영 경험을 기준으로 정리했습니다.

---

## 배경

기존 데이터 처리 환경은 배치 코드, 인프라 설정, 이미지 빌드, Kubernetes 설정, 모니터링 구성이 서로 떨어져 있어 변경 추적과 장애 대응이 쉽지 않았습니다. 특히 Airflow DAG 수정, dbt 모델 변경, 컨테이너 이미지 재빌드, Helm values 반영, ArgoCD 동기화가 이어지는 과정에서 사람이 직접 확인해야 하는 구간이 많았습니다.

이 프로젝트에서는 아래 문제를 줄이는 데 초점을 맞췄습니다.

- 서버와 데이터베이스가 외부에 직접 노출되지 않도록 Private Network 중심으로 배치
- Terraform 모듈로 네트워크, DB, 스토리지, 레지스트리 구성을 코드화
- Jenkins에서 변경된 컴포넌트만 빌드하고 ECR 이미지 태그를 자동 반영
- Kubernetes 설정을 GitOps 방식으로 관리해 배포 이력을 남김
- Airflow/dbt 파이프라인에서 수집, 정제, 마트 생성을 계층화
- 원격 DB 동기화 실패 시 기존 운영 테이블이 깨지지 않도록 임시 테이블 기반 swap 구조 적용
- Grafana, Prometheus, Loki로 배치와 플랫폼 상태를 확인할 수 있게 구성

---

## 전체 구조

```text
Developer Commit
   ↓
Jenkins Pipeline
   ↓
Changed Component Detection
   ↓
Docker Build / ECR Push
   ↓
Helm values image tag update
   ↓
Manifest Git Push
   ↓
ArgoCD Sync
   ↓
k3s Runtime: Airflow / dbt Runner / Jenkins / Monitoring
   ↓
PostgreSQL RDS / S3 / External CRM & Data Cloud
```

```mermaid
flowchart LR
    subgraph AWS[Private AWS Network]
        VPC[VPC / Private Subnets]
        EC2[EC2 k3s Nodes]
        RDS[(PostgreSQL RDS)]
        S3[(S3 Buckets)]
        ECR[(ECR)]
    end

    subgraph K8S[k3s Cluster]
        AF[Airflow]
        DBT[dbt Runner]
        JK[Jenkins]
        ARGO[ArgoCD]
        MON[Prometheus / Grafana / Loki]
    end

    subgraph PIPE[Data Pipelines]
        FDW[FDW Sync]
        LV1[LV1 Cleansing Models]
        LV2[LV2 Customer Mart]
        EXT[External CRM / Data Cloud]
    end

    VPC --> EC2 --> K8S
    JK --> ECR
    JK --> ARGO --> K8S
    AF --> FDW --> RDS
    AF --> DBT
    DBT --> LV1 --> LV2 --> EXT
    AF --> S3
    MON --> K8S
    MON --> RDS
```

---

## Repository 구성

실제 프로젝트는 하나의 Git Repository에서 브랜치를 나누어 관리했습니다. 포트폴리오용 예시는 브랜치별 역할을 디렉터리로 나눠 재구성했습니다.

| 구분 | 실제 브랜치 역할 | 이 저장소의 예시 |
|---|---|---|
| Infrastructure | AWS 리소스 Terraform 관리 | `examples/terraform` |
| Kubernetes | k3s 위 플랫폼 컴포넌트 Helm values 관리 | `examples/kubernetes` |
| CI/CD | Dockerfile, Jenkinsfile, ECR Push, GitOps 업데이트 | `examples/cicd` |
| Data Pipeline | Airflow DAG, dbt 모델, FDW 동기화 | `examples/airflow`, `examples/dbt` |
| Documentation | 구조 분석, 보안 제거 기준, 면접 설명 자료 | `docs` |

---

## 작업 범위

### 1. AWS 인프라 코드화

Terraform으로 VPC, Subnet, Security Group, RDS, S3, ECR 구성을 모듈화했습니다. 데이터 처리 서버와 RDS는 Private Subnet에 두고, 외부 접근은 제한된 운영 경로를 통해서만 가능하도록 설계했습니다.

신경 쓴 부분은 단순히 리소스를 만드는 것이 아니라, 운영자가 나중에 봤을 때 어떤 계층의 변경인지 구분할 수 있게 모듈 경계를 나눈 점입니다.

```text
network   : VPC, subnet, route, endpoint
security  : security group, inbound/outbound rule
database  : PostgreSQL RDS
storage   : S3 bucket
ecr       : container image registry
iam       : role/policy separation
```

### 2. k3s 기반 데이터 플랫폼 운영

EC2 위 k3s 클러스터에 Airflow, dbt Runner, Jenkins, ArgoCD, Prometheus, Grafana, Loki, Promtail, PostgreSQL Exporter를 구성했습니다. Airflow의 내장 PostgreSQL/Redis는 비활성화하고 외부 관리형 리소스를 바라보게 하여 운영 데이터와 Pod 생명주기를 분리했습니다.

Private ECR 이미지를 사용하면서 Kubernetes의 `imagePullSecret` 만료 문제가 발생할 수 있어, ECR 로그인 토큰을 주기적으로 갱신하는 CronJob 구조를 별도로 두었습니다.

### 3. Jenkins 기반 선택 빌드와 GitOps 배포

Jenkinsfile은 모든 이미지를 매번 빌드하지 않도록 작성했습니다. `appConfigs.json`에 컴포넌트별 Dockerfile 위치, ECR repository, Helm values 경로, image tag 위치를 정의하고, Git 변경 파일을 기준으로 필요한 컴포넌트만 빌드합니다.

배포 흐름은 아래와 같습니다.

```text
변경 파일 확인
→ 빌드 대상 계산
→ Docker image build
→ ECR push
→ Kubernetes manifest branch clone
→ Helm values image tag 변경
→ Git commit/push
→ ArgoCD가 변경분 반영
```

이 구조를 둔 이유는 Airflow DAG, dbt Runner, Grafana, Exporter처럼 변경 주기가 다른 컴포넌트를 같은 파이프라인에서 관리하면서도 불필요한 빌드를 줄이기 위해서입니다.

### 4. Airflow/dbt 데이터 파이프라인

Airflow는 배치 실행 순서와 외부 시스템 호출을 담당하고, dbt는 PostgreSQL 내부의 정제/마트 모델을 담당하도록 역할을 나눴습니다.

```text
LV0 : 원천 또는 적재 직후 데이터
LV1 : 정제, 타입 보정, 중복 제거, 기본 품질 검증
LV2 : 고객/세그먼트/캠페인 단위 분석 마트
```

DAG는 단순 스케줄러 역할만 하지 않고, 실패 시 재처리 범위가 어디인지 알 수 있도록 상태 테이블과 실행 로그를 남기는 방향으로 구성했습니다.

### 5. FDW 기반 원격 테이블 동기화

가장 많은 운영 이슈를 고려한 부분은 FDW 동기화입니다. 원격 PostgreSQL 테이블을 가져올 때 모든 테이블을 같은 방식으로 처리하지 않고, 복호화가 필요한 테이블과 일반 테이블을 분리했습니다.

일반 테이블은 `CREATE TABLE AS SELECT` 방식으로 빠르게 복제하고, 복호화가 필요한 테이블은 Python에서 batch 단위로 읽어 복호화 후 insert합니다. 이때 바로 운영 테이블에 쓰지 않고 임시 테이블에 먼저 적재한 뒤, 전체 batch가 성공했을 때만 최종 테이블로 교체합니다.

```text
source table check
→ temporary table create
→ batch copy or decrypting insert
→ validation
→ atomic swap
→ sync status update
```

이렇게 한 이유는 중간 실패가 발생해도 기존 운영 테이블을 보존하기 위해서입니다.

---

## 운영 중 고려한 문제들

| 문제 | 대응 |
|---|---|
| ECR 인증 토큰 만료 | `imagePullSecret` 갱신 CronJob 구성 |
| 전체 이미지 재빌드로 인한 배포 시간 증가 | 변경 파일 기반 선택 빌드 적용 |
| Helm values 수동 수정 누락 | Jenkins에서 image tag 자동 수정 후 Git push |
| Airflow 내장 DB 사용 시 Pod 재생성 영향 | 외부 PostgreSQL/Redis 사용 구조로 분리 |
| FDW 동기화 중 실패 시 운영 테이블 손상 가능성 | 임시 테이블 적재 후 성공 시 swap |
| 개인정보성 컬럼 처리 경로 혼재 | 복호화 대상 테이블만 별도 batch 처리 |
| DB 접속 정보 노출 위험 | values.yaml 평문 제거, Secret 참조 방식 적용 |
| 장애 원인 확인 지연 | Airflow 로그, sync status table, Grafana 지표 기준 정리 |

---

## 주요 예시 코드

| 경로 | 내용 |
|---|---|
| `examples/airflow/dags/daily_fdw_sync_sanitized.py` | FDW 원격 테이블 동기화, 복호화 대상 분기, 임시 테이블 swap 예시 |
| `examples/airflow/dags/customer_mart_transform.py` | Airflow에서 dbt 모델을 실행하는 DAG 예시 |
| `examples/dbt/models/lv2_customer/customer_profile.sql` | 고객 프로필 마트 모델 예시 |
| `examples/cicd/Jenkinsfile` | 변경 감지 기반 선택 빌드, ECR Push, Helm values tag 업데이트 예시 |
| `examples/cicd/appConfigs.json` | 컴포넌트별 빌드/배포 명세 |
| `examples/kubernetes/ecr-token-refresher.yaml` | ECR token 갱신 CronJob 예시 |
| `examples/kubernetes/postgres-exporter-values.yaml` | DB 접속 정보를 Secret으로 참조하는 exporter values 예시 |
| `examples/terraform` | VPC/RDS 모듈화 예시 |

---

## 회고

이 프로젝트에서 가장 어려웠던 부분은 특정 기술 하나를 붙이는 것이 아니라, 인프라·배포·배치·모니터링이 서로 영향을 주는 지점을 맞추는 일이었습니다.

예를 들어 Airflow 이미지를 새로 빌드하면 ECR 태그가 바뀌고, 그 태그가 Helm values에 반영되어야 하며, ArgoCD가 이를 감지해 Pod를 교체합니다. Pod가 교체되는 동안에도 DAG 설정, DB 연결, Secret, imagePullSecret, 로그 수집이 같이 맞아야 합니다. 단순히 “배포가 된다”가 아니라, 반복 가능한 방식으로 배포되고 문제가 났을 때 어느 계층을 확인해야 하는지 남기는 것이 중요했습니다.

또한 데이터 파이프라인에서는 속도만 보면 CTAS가 유리하지만, 개인정보 복호화나 예외 로직이 들어가면 Python batch 처리가 필요했습니다. 그래서 테이블 성격에 따라 처리 방식을 나누고, 실패 시 기존 데이터를 보존하는 구조로 정리했습니다.

---

## 보안 처리 기준

이 저장소는 공개 포트폴리오를 전제로 아래 값을 모두 제거하거나 일반화했습니다.

- 회사명, 고객사명, 사내 서비스명
- AWS Account ID, ECR registry, RDS endpoint, S3 bucket
- DB username/password, API token, private key
- 실제 테이블명, 컬럼명, 고객 데이터
- 사내 Git URL, Jenkins credential ID, 내부 이메일

원본 업무 구조와 문제 해결 방식은 설명하되, 운영 정보와 식별 가능한 값은 공개하지 않는 것을 원칙으로 했습니다.
