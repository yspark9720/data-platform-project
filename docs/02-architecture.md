# 02. 시스템 구성 기록

이 문서는 공개용 저장소 기준의 아키텍처 정리입니다. 원본 프로젝트의 회사명, 계정 ID, 엔드포인트, 내부 테이블명은 제거했고, 플랫폼을 구성하는 흐름만 남겼습니다.

## 전체 흐름

```mermaid
flowchart TD
    DEV[Developer Commit] --> GH[Git Repository]
    GH --> JK[Jenkins Pipeline]
    JK --> DETECT[Changed Path Detection]
    DETECT --> BUILD[Docker Build]
    BUILD --> ECR[ECR Push]
    JK --> VALUES[Update Helm values image tag]
    VALUES --> GITOPS[Push to Manifest Branch]
    GITOPS --> ARGO[ArgoCD Sync]
    ARGO --> K8S[k3s Cluster]

    subgraph Runtime
        K8S --> AF[Airflow]
        K8S --> DBT[dbt Runner]
        K8S --> MON[Monitoring Stack]
        K8S --> JENKINS[Jenkins Controller/Agent]
    end

    AF --> RDS[(PostgreSQL RDS)]
    AF --> S3[(S3 Buckets)]
    DBT --> RDS
    MON --> RDS
    MON --> K8S
```

커밋 이후의 흐름은 Jenkins가 먼저 받습니다. Jenkins는 변경 파일을 기준으로 빌드 대상 컴포넌트를 계산하고, 필요한 이미지만 ECR에 push합니다. 이후 Kubernetes manifest branch의 Helm values image tag를 변경하고, ArgoCD가 그 변경분을 클러스터에 반영합니다.

데이터 파이프라인은 Airflow가 실행합니다. Airflow는 PostgreSQL RDS, S3, 외부 시스템에서 데이터를 가져오고, dbt를 통해 계층별 모델을 생성합니다. 운영 지표와 로그는 Prometheus/Grafana/Loki 계열로 확인하는 구조입니다.

## AWS 구성

Terraform 코드는 기능별 모듈로 분리했습니다. 각 모듈은 독립적으로 설명하기보다, 데이터 플랫폼을 운영하기 위한 기반 리소스라는 관점에서 묶어 보았습니다.

| 모듈 | 맡은 역할 | 운영상 의미 |
|---|---|---|
| `network` | VPC, Subnet, IGW, NAT, VPC Endpoint, TGW Attachment | Private 중심 네트워크와 외부 연동 경로 구성 |
| `security` | Management, Hub, RDS 보안그룹 | 접근 포트와 출발지 제한 |
| `iam` | Admin/Developer/Viewer/Billing 권한 분리 | 운영자 권한 범위 분리 |
| `compute` | EC2 관리/허브 노드 | k3s 및 운영 도구 실행 기반 |
| `database` | RDS PostgreSQL, Secrets Manager | Airflow metadata 및 적재/분석 DB |
| `storage` | S3 bucket, versioning, encryption, lifecycle | 데이터 파일, 로그, 산출물 보관 |
| `ecr` | ECR repository, lifecycle policy | 내부 컨테이너 이미지 저장소 |

이 구조에서 신경 쓴 부분은 “리소스 생성” 자체보다 리소스 간 접근 경로였습니다. RDS는 외부 공개보다 내부 접근을 기본으로 두고, ECR/S3 사용을 위해 필요한 endpoint와 권한을 같이 고려해야 했습니다.

## Kubernetes 구성

k3s 클러스터에는 데이터 플랫폼 운영에 필요한 컴포넌트를 Helm values 중심으로 올렸습니다.

| 영역 | 구성요소 |
|---|---|
| Workflow | Airflow, dbt Runner |
| CI/CD | Jenkins Controller/Agent, ArgoCD |
| Monitoring | kube-prometheus-stack, Grafana, Prometheus, Alertmanager |
| Logging | Loki, Promtail |
| Metrics | PostgreSQL Exporter, node-exporter, kube-state-metrics |
| Utility | ECR token refresher CronJob |

운영 중 자주 문제가 되는 지점은 ECR 인증, 외부 RDS 연결, Secret 관리, NodePort 접근 방식이었습니다. 특히 Private ECR 이미지를 사용하는 경우 Kubernetes의 imagePullSecret이 만료될 수 있어 CronJob으로 주기 갱신하는 구성을 두었습니다.

Airflow는 Helm chart의 내장 PostgreSQL/Redis에 의존하지 않고 외부 RDS/Redis를 바라보도록 설정하는 방향이었습니다. 이렇게 하면 Pod 재시작이나 chart 재배포와 Airflow metadata DB 생명주기를 분리할 수 있습니다.

## CI/CD 구성

```mermaid
flowchart LR
    A[Commit] --> B[Changed files detect]
    B --> C[Map changed path to component]
    C --> D[Calculate image tag]
    D --> E[Docker build]
    E --> F[ECR push]
    F --> G[Clone manifest branch]
    G --> H[Update Helm values tag]
    H --> I[Git commit / push]
    I --> J[ArgoCD sync]
```

Jenkinsfile은 각 컴포넌트의 세부 정보를 직접 들고 있지 않고, `appConfigs.json`을 읽어 빌드 대상을 계산합니다. 이 파일에는 Dockerfile 경로, ECR repository, Helm values 파일, image tag를 변경할 yq path가 들어갑니다.

이 방식으로 가져간 이유는 컴포넌트가 늘어날 때 Jenkinsfile을 계속 수정하지 않기 위해서입니다. 새 이미지가 추가되면 설정 파일에 항목을 추가하고, Jenkins는 같은 규칙으로 빌드와 values 갱신을 처리합니다.

## 데이터 처리 구성

```mermaid
flowchart TD
    SRC[External DB / S3 / CRM] --> LV0[LV0 Raw or Staging]
    LV0 --> LV1[LV1 Standardized Models]
    LV1 --> LV2[LV2 Customer and Behavior Marts]
    LV2 --> EXPORT[S3 Export]
    EXPORT --> EXT[External CRM / Data Cloud]
```

Airflow DAG는 크게 네 종류로 나눌 수 있습니다.

| 구분 | 처리 내용 |
|---|---|
| FDW 동기화 | 외부 PostgreSQL/업무 DB 테이블을 LV0 영역으로 동기화 |
| S3 파일 처리 | gzip/CSV 파일 추출, 정규화, 적재 상태 기록 |
| dbt 변환 | LV1 표준화 모델과 LV2 마트 모델 생성 |
| 외부 연계 | CRM/Data Cloud refresh, Identity Resolution, segment export |

FDW 동기화는 처리 방식이 두 갈래로 나뉩니다. 복호화가 필요 없는 테이블은 DB 내부에서 CTAS로 빠르게 복제하고, 복호화 대상 테이블은 Python batch 처리로 분리합니다. 실패 시에는 기존 target table을 바로 덮지 않고 temp table을 사용해 영향 범위를 줄입니다.

## 운영 안정성을 위해 둔 장치

- Airflow DAG의 `max_active_runs=1` 설정으로 중복 실행 방지
- 소스 완료 상태를 확인한 뒤 동기화 시작
- 테이블별 sync 상태 기록
- 복호화 대상 테이블은 temp table 적재 후 성공 시 swap
- 복호화 실패 시 원문 값이 로그에 남지 않도록 처리
- Jenkins는 변경된 컴포넌트만 빌드해 불필요한 배포 축소
- ECR imagePullSecret 만료에 대비한 CronJob 구성
- PostgreSQL, Kubernetes, Airflow, Jenkins 지표를 Grafana에서 확인
