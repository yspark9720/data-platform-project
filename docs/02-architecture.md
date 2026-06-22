# 02. 시스템 구성

회사명과 실제 리소스명은 모두 제거하고, 구성 흐름만 다시 그렸습니다. 원본은 여러 브랜치에 나뉘어 있었지만 실제 실행 흐름은 아래처럼 이어집니다.

## 전체 흐름

```mermaid
flowchart TD
    DEV[Commit] --> GH[Git Repository]
    GH --> JK[Jenkins]
    JK --> DETECT[Changed files]
    DETECT --> BUILD[Docker build]
    BUILD --> ECR[ECR push]
    JK --> VALUES[Update Helm values]
    VALUES --> MANIFEST[Manifest branch]
    MANIFEST --> ARGO[ArgoCD]
    ARGO --> K8S[k3s]

    subgraph Runtime
        K8S --> AF[Airflow]
        K8S --> DBT[dbt Runner]
        K8S --> MON[Monitoring]
        K8S --> JENKINS[Jenkins Controller/Agent]
    end

    AF --> RDS[(PostgreSQL RDS)]
    AF --> S3[(S3)]
    DBT --> RDS
    MON --> RDS
    MON --> K8S
```

커밋이 들어오면 Jenkins가 변경된 파일을 확인합니다. 변경된 경로와 `appConfigs.json`을 비교해서 빌드할 컴포넌트를 정하고, 이미지를 ECR에 올립니다. 그다음 manifest branch의 Helm values에서 image tag를 바꾸고, ArgoCD가 그 변경분을 k3s 클러스터에 반영합니다.

Airflow와 dbt는 이 위에서 실제 데이터 처리를 담당합니다. 원격 DB/외부 시스템/S3에서 데이터를 가져와 PostgreSQL에 적재하고, dbt 모델로 LV1/LV2 데이터를 만듭니다.

## AWS

Terraform은 기능별로 나뉘어 있었습니다.

| 모듈 | 내용 |
|---|---|
| `network` | VPC, Subnet, NAT, VPC Endpoint, TGW Attachment |
| `security` | Management, Hub, RDS Security Group |
| `iam` | 운영자/개발자/조회 권한 분리 |
| `compute` | k3s 노드와 운영용 EC2 |
| `database` | PostgreSQL RDS, Secret 관련 구성 |
| `storage` | S3 bucket, versioning, encryption, lifecycle |
| `ecr` | 컨테이너 이미지 저장소 |

AWS 쪽에서 핵심은 “무엇을 만들었는지”보다 “어디서 어디로 접근할 수 있는지”였습니다. RDS는 외부 공개가 아니라 내부 접근을 기본으로 두고, ECR/S3 접근을 위해 필요한 endpoint, IAM, 보안그룹을 같이 맞춰야 했습니다.

## Kubernetes / k3s

k3s에는 Airflow만 올라간 것이 아니라 운영 도구들이 같이 올라가 있었습니다.

| 영역 | 구성요소 |
|---|---|
| Workflow | Airflow, dbt Runner |
| CI/CD | Jenkins Controller/Agent, ArgoCD |
| Monitoring | Prometheus, Grafana, Alertmanager |
| Logging | Loki, Promtail |
| Metrics | PostgreSQL Exporter, node-exporter, kube-state-metrics |
| Utility | ECR token refresher CronJob |

Private ECR 이미지를 쓰면 imagePullSecret 만료가 계속 문제가 될 수 있습니다. 그래서 Secret을 주기적으로 갱신하는 CronJob 구성을 따로 두었습니다.

Airflow는 chart에 포함된 PostgreSQL/Redis를 그대로 쓰는 방식이 아니라, 외부 RDS/Redis를 바라보도록 구성했습니다. Pod가 재시작되거나 chart가 다시 배포되어도 metadata DB는 따로 유지되도록 하기 위해서입니다.

## Jenkins / GitOps

```mermaid
flowchart LR
    A[Commit] --> B[Changed files]
    B --> C[Find component]
    C --> D[Build image]
    D --> E[Push ECR]
    E --> F[Update image tag]
    F --> G[Push manifest]
    G --> H[ArgoCD sync]
```

Jenkinsfile은 컴포넌트 정보를 직접 많이 들고 있지 않고, `appConfigs.json`을 읽습니다. 이 파일에는 Dockerfile 위치, ECR repository, Helm values 파일, image tag를 바꿀 yq path가 들어 있습니다.

이렇게 해둔 이유는 이미지가 늘어날 때 Jenkinsfile을 계속 고치지 않기 위해서입니다. 새 컴포넌트가 생기면 설정 파일에 항목을 추가하고, Jenkins는 같은 방식으로 빌드와 tag 갱신을 처리합니다.

## Airflow / dbt

```mermaid
flowchart TD
    SRC[External DB / S3 / CRM] --> LV0[LV0 Raw]
    LV0 --> LV1[LV1 Standardized]
    LV1 --> LV2[LV2 Mart]
    LV2 --> EXPORT[S3 Export]
    EXPORT --> EXT[CRM / Data Cloud]
```

DAG는 크게 네 부류로 나뉩니다.

| 구분 | 내용 |
|---|---|
| FDW 동기화 | 외부 DB 테이블을 LV0 영역으로 동기화 |
| S3 파일 처리 | gzip/CSV 파일 추출, 정규화, 적재 상태 기록 |
| dbt 변환 | LV1 표준화 모델, LV2 mart 생성 |
| 외부 연계 | CRM/Data Cloud refresh, segment export |

FDW 동기화는 테이블 성격에 따라 처리 방식을 나눴습니다. 복호화가 필요 없는 테이블은 PostgreSQL의 CTAS로 빠르게 복제하고, 복호화 대상 테이블은 Python batch 처리로 분리했습니다. target table을 바로 건드리지 않고 temp table에 먼저 넣은 뒤 성공 시 swap하는 식으로 처리했습니다.

## 운영상 신경 쓴 지점

- DAG 중복 실행 방지를 위한 `max_active_runs=1`
- 소스 완료 상태 확인 후 동기화 시작
- 테이블별 sync 상태 기록
- 복호화 대상 테이블 temp table swap
- 복호화 실패 시 원문 값 로그 제외
- 변경된 컴포넌트만 이미지 빌드
- ECR imagePullSecret 주기 갱신
- Airflow, Jenkins, ArgoCD, PostgreSQL, Node 지표 확인
