# 03. 업로드 코드 분석 요약

## 1. 전체 코드 규모

업로드된 4개 zip을 기준으로 확인한 주요 파일 구성입니다.

| 영역 | 주요 파일 수/내용 |
|---|---|
| Airflow DAG Python | 약 30개 이상 |
| dbt SQL models/macros | 약 80개 이상 |
| Terraform `.tf` | 약 30개 이상 |
| Kubernetes/Helm YAML | 약 40개 이상 |
| Dockerfile | 약 20개 |
| Jenkins Pipeline | 1개, 약 300라인 |

이 정도면 “단일 배치 코드”가 아니라 **운영 중인 데이터 플랫폼 레포지토리**로 보는 것이 맞습니다.

---

## 2. Branch별 역할

### `terraform` branch 계열

확인된 역할:

- AWS VPC/Subnet/IGW/NAT 구성
- Private Hub, Management, DB subnet 분리
- ECR/S3 VPC Endpoint 구성
- Transit Gateway attachment 구성
- Management/Hub/RDS 보안그룹 구성
- EC2, RDS PostgreSQL, S3, ECR, IAM 모듈화
- Terraform state bootstrap 구성

포트폴리오 포인트:

> 네트워크, 보안, 컴퓨트, DB, 스토리지, 레지스트리를 Terraform 모듈로 분리한 IaC 구조를 설계했습니다.

---

### `k8s` branch 계열

확인된 역할:

- Airflow Helm values
- dbt Runner Deployment
- Jenkins Controller/Agent Helm values
- ArgoCD values
- Prometheus/Grafana/Loki/Promtail/OTel Collector/Postgres Exporter 구성
- Grafana dashboard ConfigMap
- ECR token refresher CronJob

포트폴리오 포인트:

> k3s 위에 데이터 플랫폼 운영에 필요한 Workflow, CI/CD, GitOps, Observability 컴포넌트를 Helm 기반으로 선언적으로 관리했습니다.

주의할 점:

- Postgres exporter values 쪽에서 DB 접속 정보가 평문으로 들어간 부분이 보였습니다.
- 포트폴리오에서는 반드시 Kubernetes Secret 참조 방식으로 바꿔야 합니다.

---

### `main` branch 계열

확인된 역할:

- Jenkinsfile 기반 CI/CD
- `appConfigs.json` 기반 컴포넌트 매핑
- Dockerfile 모음
- Airflow/dbt/Jenkins/ArgoCD/Monitoring 이미지 빌드
- ECR push
- Helm values image tag update
- Manifest branch push

포트폴리오 포인트:

> 변경 경로를 감지해 필요한 이미지만 빌드하고, 빌드 결과를 Kubernetes manifest branch에 반영하는 GitOps형 CI/CD를 구현했습니다.

---

### `dags` branch 계열

확인된 역할:

- Airflow DAG 목록
- dbt project/models/macros
- PostgreSQL helper, Salesforce helper, S3 helper
- FDW 기반 일 동기화
- S3 파일 ingestion/extract
- LV1/LV2 transform
- Salesforce Data Stream refresh
- Identity Resolution 실행
- Braze segment 변환/전달

포트폴리오 포인트:

> Airflow Dataset과 dbt 모델을 활용해 LV0 Raw → LV1 Standardization → LV2 Mart 흐름을 구성하고, 외부 CRM/Data Cloud 갱신까지 자동화했습니다.

---

## 3. 특히 강하게 어필할 코드

### 1순위: `daily_fdw_sync.py`

좋은 이유:

- 운영 난이도가 높습니다.
- 단순 복사와 복호화 대상 복사를 분기합니다.
- 대용량 처리를 고려한 batch fetch/insert가 있습니다.
- 실패 시 기존 target 보호를 위해 temp table swap 구조를 사용합니다.
- 상태 테이블 기반으로 동기화 완료 여부를 관리합니다.
- 특정 테이블 예외 처리까지 반영되어 있습니다.

포트폴리오 설명:

> FDW 소스 테이블 완료 여부를 확인한 뒤, 일반 테이블은 CTAS로 빠르게 복제하고, 개인정보 복호화가 필요한 테이블만 Python batch 처리 경로로 분기했습니다. 복호화 경로는 임시 테이블에 먼저 적재한 뒤 성공 시점에만 target으로 swap하여 중간 실패가 기존 데이터를 깨뜨리지 않도록 설계했습니다.

---

### 2순위: Jenkinsfile + appConfigs.json

좋은 이유:

- 운영 자동화 역량이 보입니다.
- 컴포넌트 추가에 강한 구조입니다.
- Docker/ECR/K8s/GitOps가 연결됩니다.
- 변경 감지 + 병렬 배포가 구현되어 있습니다.

포트폴리오 설명:

> appConfigs.json을 단일 배포 명세로 사용하여 Jenkinsfile의 하드코딩을 줄이고, 변경 파일 기준으로 필요한 컴포넌트만 선택 빌드했습니다. 빌드 후에는 ECR 이미지 태그를 Helm values에 반영하고 manifest branch로 push하여 GitOps 배포 흐름을 완성했습니다.

---

### 3순위: Terraform modules

좋은 이유:

- 단순 EC2 생성이 아니라 플랫폼 인프라 전체를 코드화했습니다.
- 보안/네트워크/운영 접근 정책을 설명하기 좋습니다.

포트폴리오 설명:

> Private subnet 중심으로 운영 서버와 DB를 배치하고, SSM 접근과 VPC Endpoint를 활용해 외부 노출을 줄였습니다. 인프라는 Terraform 모듈로 분리하여 재사용성과 변경 안전성을 확보했습니다.

---

### 4순위: dbt 모델링

좋은 이유:

- 데이터 엔지니어링의 본질적인 모델링 역량이 보입니다.
- 여러 소스 시스템을 고객 단위로 통합하는 흐름이 있습니다.
- 클렌징 macro도 있습니다.

포트폴리오 설명:

> 여러 업무 시스템의 고객 접점 데이터를 LV1에서 표준화하고, LV2에서 고객 ID 기준으로 통합 마트를 생성했습니다. 이메일/전화번호/이름/주소 클렌징 로직을 dbt macro로 공통화하여 모델 간 중복을 줄였습니다.

---

## 4. 공개하면 위험한 내용

원본에서 확인된 민감 요소는 다음 범주입니다.

- 실제 AWS Account ID
- 실제 ECR Registry 주소
- 실제 S3 Bucket 이름
- 실제 RDS Endpoint
- 실제 DB 접속 사용자/패스워드성 값
- 실제 GitHub 조직/레포 URL
- 실제 사내 이메일
- 실제 Transit Gateway ID 등 AWS Resource ID
- 내부 업무 시스템명/테이블명/컬럼명
- 고객 데이터 관련 컬럼명 중 직접 식별 가능성이 있는 항목

따라서 GitHub 공개용으로는 원본이 아니라 **이 저장소의 예시처럼 구조만 재현한 sanitized version**을 올리는 것을 권장합니다.
