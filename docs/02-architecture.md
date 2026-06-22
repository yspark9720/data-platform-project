# 02. 상세 아키텍처

## 1. 전체 흐름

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

---

## 2. AWS 계층

원본 Terraform branch는 다음 모듈로 나뉘어 있었습니다.

| 모듈 | 역할 | 포트폴리오 설명 포인트 |
|---|---|---|
| `network` | VPC, Subnet, IGW, NAT, VPC Endpoint, TGW Attachment | Private 중심 네트워크와 외부 연동 경로 구성 |
| `security` | Management, Hub, RDS 보안그룹 | 포트 단위 최소 허용 정책 |
| `iam` | Admin/Developer/Viewer/Billing 권한 분리 | 역할 기반 접근 제어 |
| `compute` | EC2 관리/허브 노드 | k3s 운영 노드 구성 |
| `database` | RDS PostgreSQL, Secrets Manager | 데이터 플랫폼 메타/적재 DB 구성 |
| `storage` | S3 버킷, 버전관리, 암호화, lifecycle | 데이터 레이크 및 로그 보관 |
| `ecr` | ECR Repository, lifecycle policy | 사내 이미지 레지스트리 |

포트폴리오에서는 “리소스를 만들었다”보다 아래처럼 말하는 게 좋습니다.

> 네트워크, 보안, 컴퓨트, 데이터베이스, 스토리지, 레지스트리를 Terraform 모듈로 분리해 변경 범위를 낮추고, 재사용 가능한 구조로 구성했습니다.

---

## 3. Kubernetes 계층

원본 k8s branch는 Helm chart/values 중심으로 구성되어 있었습니다.

| 영역 | 구성요소 |
|---|---|
| Workflow | Airflow, dbt Runner |
| CI/CD | Jenkins Controller/Agent, ArgoCD |
| Monitoring | kube-prometheus-stack, Grafana, Prometheus, Alertmanager |
| Logging | Loki, Promtail |
| Metrics | PostgreSQL Exporter, node-exporter, kube-state-metrics |
| Utility | ECR token refresher CronJob |

설명 포인트:

- 모든 주요 서비스는 ECR private image를 사용합니다.
- ECR 인증 토큰은 만료되므로 CronJob으로 ImagePullSecret을 주기 갱신합니다.
- 내부 서비스는 NodePort로 노출하고, 실제 접근은 SSM 포트포워딩으로 제한합니다.
- Airflow는 외부 PostgreSQL/Redis를 사용하도록 Helm chart의 built-in component를 비활성화합니다.

---

## 4. CI/CD 계층

원본 main branch의 Jenkinsfile은 아래 흐름입니다.

```mermaid
flowchart LR
    A[Commit] --> B[Changed files detect]
    B --> C[Map changed path to component]
    C --> D[Calculate next semver tag]
    D --> E[Docker build]
    E --> F[ECR push]
    F --> G[Clone manifest branch]
    G --> H[Update Helm values tag]
    H --> I[Git commit / push]
    I --> J[ArgoCD apply]
```

핵심 설계:

- `appConfigs.json`이 컴포넌트별 Dockerfile 경로, ECR repo, Helm values 경로, yq path를 관리합니다.
- Jenkinsfile은 이 매핑을 읽어서 변경된 컴포넌트만 빌드합니다.
- 여러 컴포넌트가 바뀌면 Jenkins `parallel`로 병렬 처리합니다.
- 이미지 태그는 SemVer 방식으로 자동 증가합니다.

면접 설명 문장:

> Jenkinsfile에 컴포넌트별 로직을 하드코딩하지 않고, appConfigs.json을 기준으로 빌드·배포 대상을 계산하도록 만들어 신규 컴포넌트 추가 시 설정 파일만 확장하면 되도록 했습니다.

---

## 5. Data Pipeline 계층

원본 dags branch는 아래 데이터 레이어를 가집니다.

```mermaid
flowchart TD
    SRC[On-prem / External Systems / S3] --> LV0[LV0 Raw/Staging]
    LV0 --> LV1[LV1 Standardized Models]
    LV1 --> LV2[LV2 Customer/Behavior Marts]
    LV2 --> EXPORT[S3 Export]
    EXPORT --> CRM[CRM / Data Cloud Refresh]
```

대표 DAG:

| DAG | 역할 |
|---|---|
| `daily_fdw_sync` | 원격 FDW 테이블을 LV0 스키마로 일 동기화 |
| `hourly_events_extract` | S3 gzip 이벤트 파일 압축 해제 및 추출 영역으로 이동 |
| `hourly_cohorts_ingest` | S3 코호트 CSV를 PostgreSQL로 적재 |
| `lv1_*_transform` | dbt 기반 LV1 정제 모델 실행 |
| `lv2_*_transform` | 고객/행동/마케팅 목적의 LV2 마트 생성 |
| `daily_amplitude_sfdc_refresh` | Salesforce Data Stream refresh |
| `run_ir` | Salesforce Data Cloud Identity Resolution 실행 |
| `braze_segment_s3_sync` | Data Cloud segment CSV를 Braze 적재 형식으로 변환/전달 |

---

## 6. 운영 안정성 설계

원본 코드에서 확인되는 운영 안정성 요소:

- `max_active_runs=1`로 DAG 중복 실행 방지
- Airflow callback 기반 Slack 성공/실패 알림
- 상태 테이블을 일자 파티션으로 생성
- 테이블별 sync 상태 기록
- FDW 소스 완료 여부를 센서로 확인 후 동기화
- 복호화 실패 시 실제 개인정보/암호문 값을 로그에 남기지 않음
- 복호화 대상 테이블은 임시 테이블 적재 후 성공 시 swap
- 일반 테이블은 CTAS로 빠른 복제
- ECR image pull secret 자동 갱신
- PostgreSQL/RDS/Kubernetes/CI/CD 모니터링 대시보드 구성
