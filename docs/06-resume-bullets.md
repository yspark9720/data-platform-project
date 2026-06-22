# 06. 이력서/경력기술서 문장

회사명과 내부 시스템명은 빼고, 실제로 설명 가능한 작업 범위만 남겼습니다. 그대로 복사하기보다 지원하는 포지션에 맞춰 몇 줄만 골라 쓰는 용도입니다.

## 프로젝트명 후보

- Private AWS 기반 데이터 플랫폼 구축 및 운영
- AWS Private 환경 기반 Airflow/dbt 데이터 파이프라인 운영
- Terraform, k3s, Jenkins, ArgoCD 기반 데이터 플랫폼 운영 자동화

## 한 줄 설명

AWS Private 환경에서 Terraform, k3s, Jenkins, ArgoCD, Airflow, dbt, PostgreSQL, Prometheus/Grafana를 활용해 인프라, 배포, 데이터 파이프라인, 모니터링 흐름을 운영한 프로젝트입니다.

## Bullet

- Terraform module 기반으로 VPC, Private Subnet, RDS PostgreSQL, S3, ECR, IAM, Security Group 구성 관리
- EC2 위 k3s 클러스터에 Airflow, dbt Runner, Jenkins, ArgoCD, Prometheus/Grafana/Loki/Promtail/PostgreSQL Exporter를 Helm values 기반으로 배포
- Jenkins Pipeline에서 변경 파일을 기준으로 빌드 대상 컴포넌트를 계산하고 필요한 Docker image만 ECR에 push하도록 구성
- ECR push 이후 Kubernetes manifest branch의 Helm values image tag를 갱신해 ArgoCD 배포 흐름으로 연결
- Airflow Dataset과 dbt를 활용해 LV0 Raw, LV1 Standardized, LV2 Mart 데이터 계층 구성
- FDW 기반 원격 테이블 동기화 DAG에서 소스 완료 상태 확인, CTAS 복제, 복호화 대상 컬럼 batch 처리, temp table swap 구조 적용
- S3 기반 이벤트/세그먼트 파일 처리 DAG에서 gzip 해제, CSV 변환, payload normalization, 적재 상태 기록 자동화
- PostgreSQL 상태 테이블을 기준으로 재처리, 중복 실행 방지, 테이블별 sync 추적이 가능하도록 구성
- Airflow callback, Grafana dashboard, PostgreSQL Exporter를 통해 데이터 파이프라인과 플랫폼 운영 상태 확인

## 경력기술서 문단

AWS Private 환경 위에서 운영되는 데이터 플랫폼의 인프라, 배포, 데이터 파이프라인 구성을 다뤘습니다. Terraform으로 VPC, Subnet, RDS, S3, ECR, IAM, Security Group을 모듈화해 관리했고, EC2 위 k3s 클러스터에는 Airflow, dbt Runner, Jenkins, ArgoCD, Prometheus/Grafana/Loki 계열 컴포넌트를 Helm values 중심으로 배포했습니다.

CI/CD는 Jenkinsfile과 appConfigs.json을 기준으로 구성했습니다. 변경된 파일을 보고 필요한 컴포넌트만 선택 빌드하고, 빌드된 이미지를 ECR에 push한 뒤 Kubernetes manifest branch의 Helm values image tag를 갱신해 ArgoCD 배포 흐름으로 연결했습니다.

데이터 파이프라인은 Airflow와 dbt를 중심으로 구성했습니다. FDW 동기화 DAG에서는 원격 테이블 완료 상태 확인, CTAS 기반 복제, 복호화 대상 컬럼 batch 처리, temp table swap 방식을 적용해 실패 시 기존 운영 테이블에 미치는 영향을 줄였습니다.

## GitHub README에 짧게 넣을 문장

회사 원본 코드를 그대로 공개하지 않고, 실제 운영 구조를 바탕으로 비식별화해 다시 만든 데이터 플랫폼 예시입니다. AWS Private 환경에서 Terraform 인프라, k3s 기반 Kubernetes 운영, Jenkins/ECR/ArgoCD 배포 자동화, Airflow/dbt 데이터 파이프라인, Prometheus/Grafana 모니터링 흐름을 정리했습니다.

## 사용 기술

- Cloud/IaC: AWS, Terraform, VPC, Subnet, NAT Gateway, VPC Endpoint, Transit Gateway, RDS, S3, ECR, IAM, SSM
- Orchestration: Apache Airflow, Airflow Dataset, PythonOperator, PythonSensor, ShortCircuitOperator
- Transformation: dbt, dbt-core, Cosmos, PostgreSQL SQL, Jinja Macro
- Platform: Kubernetes, k3s, Helm, ArgoCD
- CI/CD: Jenkins Pipeline, Docker, ECR, GitOps, yq, SemVer
- Observability: Prometheus, Grafana, Loki, Promtail, PostgreSQL Exporter, node-exporter
- Data: PostgreSQL, FDW, S3, CRM/Data Cloud integration
