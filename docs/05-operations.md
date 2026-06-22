# 05. 운영 메모

이 저장소의 예시는 실제 값을 포함하지 않는다. 배포에 필요한 값은 Secret, Airflow Variable, Terraform variable 형태로 주입하는 전제로 작성했다.

## 설정 분리

| 영역 | 파일에 남기는 값 | 외부에서 주입하는 값 |
|---|---|---|
| Terraform | module, variable name, resource 관계 | account, CIDR, endpoint, secret |
| Kubernetes | chart values 구조, Secret key reference | DB password, token, registry auth |
| Jenkins | stage 흐름, config path | credential id, registry URL |
| Airflow | DAG 흐름, variable key | bucket, connection, API token |
| dbt | model 구조, macro | 실제 schema/table 이름 |

## Airflow

- `max_active_runs=1`로 같은 DAG가 겹쳐 돌지 않게 둔다.
- 소스 완료 상태를 확인한 뒤 동기화를 시작한다.
- 테이블별 처리 결과는 status table에 남긴다.
- 복호화 대상 값은 로그에 직접 남기지 않는다.

## Kubernetes

- Airflow metadata DB는 외부 RDS를 사용한다.
- private ECR image pull을 위해 imagePullSecret을 사용한다.
- imagePullSecret은 CronJob으로 주기 갱신한다.
- DB 접속 정보는 values에 직접 쓰지 않고 Secret을 참조한다.

## Monitoring

Prometheus/Grafana/Loki 계열로 아래를 본다.

- Airflow scheduler/webserver/worker 상태
- Jenkins build 상태
- ArgoCD sync 상태
- PostgreSQL connection, table size, query 지표
- node CPU/memory/disk
- pod restart, pending, crash loop

## 공개 저장소 기준

GitHub에는 아래 파일을 넣지 않는다.

```text
.env
*.tfvars
terraform.tfstate
kubeconfig
credentials.json
private key
raw log
company dump file
```

샘플 코드에 남는 이름도 실제 내부명과 겹치지 않게 `sample`, `customer`, `orders`, `events` 같은 일반명으로 맞춘다.
