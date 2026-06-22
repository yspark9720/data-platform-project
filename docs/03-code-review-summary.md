# 03. 코드 구조 점검 기록

업로드된 4개 브랜치를 기준으로 구조를 확인하고, 공개용 저장소에 남길 수 있는 부분과 제거해야 할 부분을 분리했습니다. 원본 코드 자체를 공개하지 않고, 작업 방식과 구조를 재구현하는 쪽으로 정리했습니다.

## 저장소 규모

확인한 범위는 단일 스크립트 수준이 아니라 운영 저장소에 가까웠습니다.

| 영역 | 확인된 구성 |
|---|---|
| Airflow DAG Python | 약 30개 이상 |
| dbt SQL models/macros | 약 80개 이상 |
| Terraform `.tf` | 약 30개 이상 |
| Kubernetes/Helm YAML | 약 40개 이상 |
| Dockerfile | 약 20개 |
| Jenkins Pipeline | 1개, 약 300라인 |

파일 수보다 중요한 점은 각 영역이 따로 존재하는 것이 아니라 서로 연결되어 있다는 점입니다. Terraform은 실행 기반을 만들고, Kubernetes는 운영 컴포넌트를 올리며, Jenkins는 이미지를 배포하고, Airflow/dbt는 실제 데이터 처리를 담당합니다.

## Branch별 확인 내용

### Terraform branch

확인된 작업 범위입니다.

- VPC/Subnet/IGW/NAT 구성
- Private Hub, Management, DB subnet 분리
- ECR/S3 VPC Endpoint 구성
- Transit Gateway attachment 구성
- Management/Hub/RDS 보안그룹 구성
- EC2, RDS PostgreSQL, S3, ECR, IAM 모듈화
- Terraform state bootstrap 구성

공개용 문서에서는 실제 리소스명과 계정 정보를 제거하고, 모듈 분리 방식과 Private 중심 네트워크 설계를 남겼습니다.

### Kubernetes branch

확인된 작업 범위입니다.

- Airflow Helm values
- dbt Runner Deployment
- Jenkins Controller/Agent Helm values
- ArgoCD values
- Prometheus/Grafana/Loki/Promtail/OTel Collector/Postgres Exporter 구성
- Grafana dashboard ConfigMap
- ECR token refresher CronJob

이 브랜치는 운영 흔적이 많이 남아 있었습니다. 특히 Airflow, Jenkins, ArgoCD, Monitoring을 각각 Helm values로 관리하고, ECR token 만료를 CronJob으로 처리한 부분은 공개용 예시로 남길 가치가 있었습니다.

다만 원본 values에는 일부 접속 정보성 값이 포함되어 있어 공개용에서는 Secret 참조 방식으로 바꿨습니다.

### Main branch

확인된 작업 범위입니다.

- Jenkinsfile 기반 CI/CD
- `appConfigs.json` 기반 컴포넌트 매핑
- Dockerfile 모음
- Airflow/dbt/Jenkins/ArgoCD/Monitoring 이미지 빌드
- ECR push
- Helm values image tag update
- Manifest branch push

여기서 중요한 부분은 Jenkinsfile이 단순 빌드 스크립트가 아니라는 점입니다. 변경된 파일을 기준으로 빌드 대상을 계산하고, 빌드 결과를 Kubernetes manifest branch에 반영하는 구조였습니다.

### Dags branch

확인된 작업 범위입니다.

- Airflow DAG 목록
- dbt project/models/macros
- PostgreSQL helper, Salesforce helper, S3 helper
- FDW 기반 일 동기화
- S3 파일 ingestion/extract
- LV1/LV2 transform
- Salesforce Data Stream refresh
- Identity Resolution 실행
- Braze segment 변환/전달

DAG는 단순 스케줄러 역할만 하는 것이 아니라, 소스 완료 확인, 상태 테이블 기록, 파일 처리, dbt 실행, 외부 시스템 refresh까지 포함하고 있었습니다.

## 공개용 예시로 남긴 핵심 코드

### `daily_fdw_sync_sanitized.py`

이 코드는 운영 중 고려해야 하는 조건이 많이 포함되어 있어 공개용 예시로 분리했습니다.

- 소스 완료 상태 확인 후 동기화 시작
- 복호화 필요 여부에 따라 CTAS 경로와 Python batch 경로 분리
- server-side cursor와 `execute_values` 기반 batch insert
- temp table 적재 후 성공 시 target table swap
- 테이블별 sync status 기록
- 실패 시 기존 target table 보호

공개용 예시는 실제 테이블명과 복호화 대상 컬럼을 일반명으로 바꿨습니다.

### `Jenkinsfile` + `appConfigs.json`

이 코드는 배포 자동화 흐름을 설명하기 위해 공개용 예시로 분리했습니다.

- 변경 파일 기반 빌드 대상 계산
- 컴포넌트별 Dockerfile/ECR/Helm values 경로 매핑
- 여러 대상 병렬 빌드
- ECR push 이후 manifest branch의 image tag 갱신
- ArgoCD가 바라보는 Git 상태 변경

공개용 예시는 실제 ECR registry, Git URL, credential ID를 placeholder로 바꿨습니다.

### Terraform module skeleton

Terraform 쪽은 전체 원본을 공개하기보다 모듈 분리 방식만 남겼습니다.

- network
- security
- database
- ecr

실제 CIDR, TGW ID, bucket 이름, account ID는 제거했습니다.

### dbt model example

dbt 쪽은 실제 업무 테이블명을 그대로 쓰지 않고, 고객 프로필 마트 예시로 재구성했습니다.

- 고객 기본 정보
- 이벤트 집계
- 주문 집계
- 마케팅 수신 동의
- 이메일/전화번호 정규화 macro

## 공개 전에 제거한 항목

원본에서 아래 유형은 공개용 저장소에 남기지 않았습니다.

- AWS Account ID
- ECR Registry 주소
- S3 Bucket 실명
- RDS Endpoint
- DB username/password 성격의 값
- GitHub organization/repository private URL
- 내부 이메일
- Transit Gateway, VPC, Subnet, Security Group 등 실제 resource ID
- 회사명/고객사명/내부 시스템명
- 실제 업무 테이블명과 직접 식별 가능한 컬럼명
- 운영 장애 로그 원문

## 정리

이 저장소는 회사 원본 코드를 공개하기 위한 저장소가 아닙니다. 원본 프로젝트에서 다뤘던 구조를 기준으로, 공개 가능한 수준의 샘플 코드와 문서만 다시 구성했습니다.
