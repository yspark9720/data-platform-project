# 03. 원본 브랜치 점검 메모

업로드한 4개 브랜치를 보면서 공개용 저장소에 남길 수 있는 부분과 빼야 하는 부분을 나눴습니다. 원본 파일을 그대로 복사하지 않고, 구조를 이해할 수 있는 정도로만 다시 만들었습니다.

## 먼저 확인한 것

대략 아래 정도의 파일들이 있었습니다.

| 영역 | 확인한 내용 |
|---|---|
| Airflow DAG | Python DAG 30개 이상 |
| dbt | SQL model, macro 80개 이상 |
| Terraform | `.tf` 파일 30개 이상 |
| Kubernetes | Helm values/YAML 40개 이상 |
| Docker | Dockerfile 20개 수준 |
| Jenkins | Jenkinsfile 1개, 약 300라인 |

파일 수를 적은 이유는 규모를 부풀리려는 게 아니라, 이 코드가 한두 개 DAG만 있는 형태는 아니었기 때문입니다. Terraform, Kubernetes, Jenkins, Airflow/dbt가 같이 맞물려 돌아가는 구조였습니다.

## Terraform branch

확인한 내용입니다.

- VPC, Subnet, IGW, NAT
- Private Hub, Management, DB subnet 분리
- ECR/S3 VPC Endpoint
- Transit Gateway attachment
- Management/Hub/RDS Security Group
- EC2, RDS PostgreSQL, S3, ECR, IAM 모듈
- Terraform state bootstrap

공개용 예시에서는 실제 리소스명, CIDR, TGW ID, account ID, bucket 이름은 전부 제거했습니다. 대신 `network`, `database`, `ecr`처럼 모듈이 어떻게 나뉘는지만 남겼습니다.

## Kubernetes branch

확인한 내용입니다.

- Airflow Helm values
- dbt Runner Deployment
- Jenkins Controller/Agent values
- ArgoCD values
- Prometheus/Grafana/Loki/Promtail/OTel Collector
- PostgreSQL Exporter
- Grafana dashboard ConfigMap
- ECR token refresher CronJob

이 브랜치에서는 Secret 관리가 제일 조심스러웠습니다. values 파일에 DB 접속 정보처럼 보이는 값이 있었고, 공개용 예시에서는 전부 Secret 참조 방식으로 바꿨습니다.

ECR token refresher는 따로 남겼습니다. Private ECR을 쓰면 imagePullSecret 만료 처리를 해야 해서, 실제 운영에서 그냥 지나치기 어려운 부분이기 때문입니다.

## Main branch

확인한 내용입니다.

- Jenkinsfile
- `appConfigs.json`
- 컴포넌트별 Dockerfile
- ECR push
- Helm values image tag update
- manifest branch push

Jenkinsfile은 단순히 `docker build && push`만 하는 파일은 아니었습니다. 변경된 파일을 보고 어떤 컴포넌트를 빌드할지 계산한 다음, 결과 image tag를 manifest branch에 반영하는 흐름이 있었습니다.

공개용 예시에서는 실제 ECR 주소, Git URL, credential ID, S3 경로를 제거하고, 변경 감지와 values tag 갱신 구조만 남겼습니다.

## Dags branch

확인한 내용입니다.

- Airflow DAG 목록
- dbt project, models, macros
- PostgreSQL/S3/Salesforce helper
- FDW 기반 일 동기화
- S3 파일 ingestion/extract
- LV1/LV2 transform
- Data Cloud refresh, Identity Resolution
- segment 파일 변환/전달

DAG는 단순 스케줄 등록용 코드가 아니라, 소스 완료 확인, 상태 테이블 기록, 파일 변환, dbt 실행, 외부 시스템 refresh까지 같이 처리하고 있었습니다.

## 공개용으로 따로 만든 예시

### `examples/airflow/dags/daily_fdw_sync_sanitized.py`

원본의 핵심 흐름만 남겼습니다.

- 소스 완료 상태 확인
- 테이블별 sync status 기록
- CTAS 처리와 Python batch 처리 분리
- server-side cursor 사용
- `execute_values` 기반 batch insert
- temp table 적재 후 성공 시 swap
- 실패 시 기존 target table 유지

실제 테이블명, 컬럼명, 복호화 함수명은 일반명으로 바꿨습니다.

### `examples/cicd/Jenkinsfile`

배포 흐름을 설명할 수 있을 정도로만 다시 만들었습니다.

- 변경 파일 기준 빌드 대상 계산
- `appConfigs.json` 기반 매핑
- Docker build
- ECR push
- Helm values image tag 변경
- manifest branch push

실제 registry, Git URL, credential ID는 placeholder로 바꿨습니다.

### `examples/terraform`

전체 Terraform 원본을 옮기지 않고, 모듈 구조만 남겼습니다. 실제 CIDR, TGW ID, bucket, account ID는 넣지 않았습니다.

### `examples/dbt`

실제 업무 모델명은 사용하지 않고 customer mart 형태로 다시 만들었습니다. 이메일/전화번호 정규화 macro 정도만 구조를 보여줄 수 있게 남겼습니다.

## 공개용에서 뺀 것

- AWS Account ID
- ECR Registry 주소
- S3 Bucket 실명
- RDS Endpoint
- DB username/password
- 내부 Git URL
- 내부 이메일
- AWS Resource ID
- 회사명, 고객사명, 내부 시스템명
- 실제 테이블명과 컬럼명
- 고객 데이터 샘플
- 운영 로그 원문

## 정리 기준

원본 코드를 많이 보여주는 것보다, 내가 어떤 구조를 이해했고 어떤 부분을 조심해서 다뤘는지가 보이게 정리했습니다. 그래서 이 저장소에는 “전체 복사본”이 아니라, 공개해도 되는 수준으로 다시 만든 예시와 설명만 남겼습니다.
