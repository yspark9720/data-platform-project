# 01. 포트폴리오 방향 제안

## 결론

이 프로젝트는 **“데이터 엔지니어링 + 클라우드 인프라 + Kubernetes 운영 + CI/CD + 관측성”**을 한 번에 보여줄 수 있는 강한 포트폴리오입니다.  
따라서 프로젝트명을 단순히 “Airflow ETL”로 잡으면 손해입니다.

추천 제목은 아래 중 하나입니다.

1. **Private AWS 기반 데이터 플랫폼 구축 및 운영 자동화**
2. **Airflow·dbt·Kubernetes 기반 고객 데이터 파이프라인 플랫폼 구축**
3. **Terraform·GitOps·Airflow 기반 데이터 플랫폼 엔지니어링 프로젝트**

개인적으로는 1번이 가장 좋습니다. 인프라부터 데이터 파이프라인까지 범위가 넓다는 점이 잘 드러납니다.

---

## 포트폴리오의 중심 메시지

> AWS Private Network 위에 데이터 플랫폼을 구축하고, Kubernetes/GitOps/CI-CD/Airflow/dbt를 활용해 데이터 수집·변환·배포·모니터링을 자동화했습니다.

면접관 입장에서는 아래 역량을 한 번에 볼 수 있습니다.

- AWS 인프라를 Terraform으로 구성할 수 있는가?
- Kubernetes 위에서 Airflow/Jenkins/ArgoCD/Grafana 같은 운영 컴포넌트를 다룰 수 있는가?
- Jenkins 파이프라인으로 Docker 이미지 빌드, ECR Push, Helm values 변경, GitOps 배포까지 연결할 수 있는가?
- Airflow/dbt를 이용해 실제 업무 데이터 파이프라인을 계층적으로 설계할 수 있는가?
- 운영 중 민감정보, 복호화, 재처리, 상태 테이블, 모니터링까지 고려했는가?

---

## 프로젝트를 5개 하위 챕터로 쪼개기

### Chapter 1. AWS Infrastructure as Code

보여줄 내용:

- VPC, Public/Private Subnet 설계
- Private Subnet 중심 서버 배치
- NAT Gateway, VPC Endpoint, Transit Gateway 연동
- RDS PostgreSQL, S3, ECR, IAM 모듈화
- SSM 기반 서버 접근 구조

강조 문장:

> SSH/Bastion 중심 운영이 아니라 SSM 기반 접근 방식을 사용해 운영 접근면을 줄이고, 주요 워크로드를 Private Subnet에 배치했습니다.

---

### Chapter 2. Kubernetes 기반 데이터 플랫폼 운영

보여줄 내용:

- k3s 클러스터 위 Airflow, Jenkins, ArgoCD, dbt Runner 배포
- Prometheus, Grafana, Loki, Promtail, OTel Collector 구성
- ECR ImagePullSecret 자동 갱신 CronJob
- Helm values 기반 선언적 설정 관리

강조 문장:

> Kubernetes 매니페스트와 Helm values를 Git으로 관리하고, ArgoCD를 통해 클러스터 상태를 선언적으로 동기화했습니다.

---

### Chapter 3. Jenkins CI/CD + GitOps

보여줄 내용:

- `appConfigs.json` 중심 컴포넌트 매핑
- 변경 파일 기반 자동 빌드 대상 감지
- 수동 빌드 파라미터
- Semantic Versioning
- Docker Build → ECR Push → k8s Helm values 태그 갱신 → Git Push
- 병렬 배포

강조 문장:

> 모든 컴포넌트를 매번 재빌드하지 않고, 변경된 경로와 매핑 설정을 기준으로 필요한 이미지만 병렬 빌드하도록 설계했습니다.

---

### Chapter 4. Airflow/dbt 데이터 파이프라인

보여줄 내용:

- FDW 기반 원격 테이블 동기화
- `relay_batch_manage` 같은 완료 상태 테이블 확인 후 동기화
- 복호화 대상 컬럼만 Python 경로로 처리
- 일반 테이블은 CTAS로 빠르게 처리
- 임시 테이블 적재 후 성공 시 swap
- Airflow Dataset 기반 LV0 → LV1 → LV2 의존성 구성
- dbt 모델과 클렌징 매크로

강조 문장:

> 대용량 테이블은 CTAS로 빠르게 복제하고, 개인정보 복호화가 필요한 테이블만 배치 fetch/insert 경로로 분기해 성능과 보안 요구사항을 함께 고려했습니다.

---

### Chapter 5. 관측성 및 운영 안정화

보여줄 내용:

- Prometheus/Grafana 대시보드
- Airflow, Jenkins, ArgoCD, PostgreSQL, 서버 리소스 모니터링
- Loki/Promtail 로그 수집
- PostgreSQL Exporter
- 리소스 요청/제한, NodePort/SSM 포트포워딩 운영 방식

강조 문장:

> 배포 이후 운영 가능한 플랫폼을 목표로 Airflow, CI/CD, DB, 서버 리소스 지표를 대시보드화했습니다.

---

## GitHub에는 무엇을 올릴까?

올릴 것:

- 비식별화된 샘플 DAG
- 비식별화된 Terraform module skeleton
- 비식별화된 Jenkinsfile
- 비식별화된 Helm values
- 아키텍처 문서
- 장애/개선 회고
- 면접용 설명 문서

올리지 말 것:

- 원본 회사 코드 전체
- 실제 AWS 계정 ID
- 실제 ECR 주소
- 실제 S3/RDS 엔드포인트
- 실제 회사/고객사명
- 실제 테이블/컬럼명 중 민감한 것
- 실제 Slack Webhook, Salesforce auth URL, DB Password
- 실제 GitHub 조직/레포 URL
