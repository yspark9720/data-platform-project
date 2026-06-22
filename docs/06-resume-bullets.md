# 06. 이력서/포트폴리오 문장

## 프로젝트 제목

**Private AWS 기반 데이터 플랫폼 구축 및 Airflow/dbt 파이프라인 운영 자동화**

## 한 줄 설명

Terraform, k3s, Jenkins, ArgoCD, Airflow, dbt, PostgreSQL, Prometheus/Grafana를 활용해 데이터 플랫폼 인프라·배포·파이프라인·모니터링을 구성한 프로젝트

## 이력서 Bullet 예시

- Terraform 모듈 기반으로 VPC, Private Subnet, RDS PostgreSQL, S3, ECR, IAM, Security Group을 구성하여 데이터 플랫폼 인프라를 코드화
- EC2 위 k3s 클러스터에 Airflow, dbt Runner, Jenkins, ArgoCD, Prometheus/Grafana/Loki/Promtail/PostgreSQL Exporter를 Helm 기반으로 배포 및 운영
- Jenkins Pipeline에서 변경 파일을 감지해 필요한 컴포넌트만 선택 빌드하고, Docker image를 ECR에 push한 뒤 Helm values image tag를 자동 갱신하는 GitOps 배포 흐름 구현
- Airflow Dataset과 dbt를 활용해 LV0 Raw → LV1 Standardized → LV2 Mart 데이터 계층 구성
- FDW 기반 원격 테이블 동기화 DAG 구현: 소스 완료 상태 확인, CTAS 고속 복제, 복호화 대상 컬럼 batch 처리, 임시 테이블 swap 방식으로 실패 영향 최소화
- S3 기반 이벤트/세그먼트 파일 처리 DAG 구현: gzip 해제, CSV 변환, payload normalization, 적재 상태 테이블 관리
- PostgreSQL 상태 테이블을 일자 파티션으로 관리하여 재처리/중복처리 방지 및 운영 추적성 확보
- Airflow 성공/실패 callback과 Grafana dashboard를 통해 데이터 파이프라인 및 플랫폼 운영 가시성 개선

## 기술 스택

- Cloud/IaC: AWS, Terraform, VPC, Subnet, NAT Gateway, VPC Endpoint, Transit Gateway, RDS, S3, ECR, IAM, SSM
- Orchestration: Apache Airflow, Airflow Dataset, PythonOperator, PythonSensor, ShortCircuitOperator
- Transformation: dbt, dbt-core, Cosmos, PostgreSQL SQL, Jinja Macro
- Platform: Kubernetes, k3s, Helm, ArgoCD
- CI/CD: Jenkins Pipeline, Docker, ECR, GitOps, yq, SemVer
- Observability: Prometheus, Grafana, Loki, Promtail, PostgreSQL Exporter, node-exporter
- Data: PostgreSQL, FDW, S3, CRM/Data Cloud integration

## 포트폴리오 README 첫 문단 예시

> 이 프로젝트는 Private AWS 환경에서 데이터 플랫폼을 구축하고 운영 자동화를 설계한 경험을 정리한 포트폴리오입니다. Terraform으로 인프라를 모듈화하고, k3s 위에 Airflow/dbt/Jenkins/ArgoCD/Monitoring stack을 구성했으며, Jenkins 기반 CI/CD와 Airflow/dbt 기반 데이터 파이프라인을 연결해 데이터 수집·변환·배포·모니터링 흐름을 자동화했습니다.
