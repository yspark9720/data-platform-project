# 02. 시스템 구성

전체 흐름은 commit에서 시작해서 Airflow/dbt runtime까지 이어진다.

```mermaid
flowchart TD
    COMMIT[Commit] --> JENKINS[Jenkins]
    JENKINS --> DETECT[changed file detect]
    DETECT --> BUILD[Docker build]
    BUILD --> ECR[ECR push]
    JENKINS --> VALUES[Helm values tag update]
    VALUES --> MANIFEST[manifest branch]
    MANIFEST --> ARGO[ArgoCD sync]
    ARGO --> K3S[k3s cluster]

    subgraph runtime
        K3S --> AIRFLOW[Airflow]
        K3S --> DBT[dbt Runner]
        K3S --> MON[Prometheus / Grafana / Loki]
    end

    AIRFLOW --> RDS[(PostgreSQL RDS)]
    DBT --> RDS
    AIRFLOW --> S3[(S3)]
    MON --> RDS
    MON --> K3S
```

## AWS layer

Terraform은 대략 아래 단위로 나뉜다.

| module | role |
|---|---|
| `network` | VPC, subnet, NAT, endpoint, routing |
| `security` | security group, inbound/outbound rule |
| `iam` | role, policy, access boundary |
| `compute` | EC2, k3s node |
| `database` | PostgreSQL RDS |
| `storage` | S3 bucket |
| `ecr` | container registry |

private subnet 중심으로 runtime을 두고, RDS는 외부에 직접 열지 않는 구조다. ECR/S3/RDS 접근이 막히면 배포와 배치가 바로 영향을 받기 때문에 network, endpoint, IAM, security group을 같이 봐야 한다.

## Kubernetes layer

k3s에는 Airflow만 있는 것이 아니라 배포와 관측성 컴포넌트가 같이 올라간다.

| area | component |
|---|---|
| workflow | Airflow, dbt Runner |
| deploy | Jenkins, ArgoCD |
| monitoring | Prometheus, Grafana, Alertmanager |
| logging | Loki, Promtail |
| metric | PostgreSQL Exporter, node-exporter, kube-state-metrics |
| utility | ECR token refresher |

private ECR image를 쓰면 imagePullSecret이 만료된다. 그래서 CronJob으로 secret을 갱신하는 구성을 따로 둔다.

Airflow metadata DB는 Pod 내부 DB가 아니라 외부 RDS를 바라보게 했다. Pod 재시작이나 chart 재배포와 metadata 보관 주기를 분리하기 위해서다.

## Data layer

```mermaid
flowchart TD
    SOURCE[External DB / S3 / CRM] --> LV0[LV0 raw]
    LV0 --> LV1[LV1 standard]
    LV1 --> LV2[LV2 mart]
    LV2 --> EXPORT[S3 / external refresh]
```

DAG는 크게 네 종류로 나뉜다.

| type | job |
|---|---|
| FDW sync | 외부 DB 테이블을 LV0 영역으로 동기화 |
| S3 ingest | gzip/CSV 파일 처리, status 기록 |
| dbt transform | LV1/LV2 model 실행 |
| external refresh | CRM/Data Cloud refresh, segment export |

FDW sync는 소스 완료 상태를 확인한 뒤 시작한다. 일반 테이블은 CTAS로 복제하고, 복호화 대상 테이블은 Python batch로 처리한다. batch 처리는 temp table에 먼저 적재한 뒤 마지막에 swap한다.
