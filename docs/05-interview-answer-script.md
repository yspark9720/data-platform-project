# 05. 면접 설명 스크립트

## 1. 30초 요약

이 프로젝트는 AWS Private 환경 위에 데이터 플랫폼을 구축하고 운영 자동화까지 구성한 프로젝트입니다. Terraform으로 VPC, Subnet, RDS, S3, ECR, IAM을 모듈화했고, EC2 위 k3s 클러스터에 Airflow, dbt Runner, Jenkins, ArgoCD, Prometheus/Grafana/Loki를 배포했습니다. 데이터 파이프라인은 Airflow와 dbt로 LV0, LV1, LV2 계층을 구성했고, Jenkins에서는 변경 감지 기반으로 필요한 이미지만 빌드한 뒤 ECR에 push하고 Helm values를 갱신하는 GitOps 흐름을 구현했습니다.

---

## 2. 1분 설명

제가 맡은 프로젝트는 데이터 파이프라인 코드뿐 아니라 데이터 플랫폼 운영 환경까지 포함했습니다. 인프라 쪽에서는 Terraform을 사용해 네트워크, 보안그룹, EC2, RDS, S3, ECR, IAM을 모듈로 분리했고, 운영 접근은 SSM 중심으로 구성했습니다. Kubernetes 쪽에서는 k3s 위에 Airflow, dbt, Jenkins, ArgoCD, 모니터링 스택을 Helm values로 관리했습니다.

CI/CD는 Jenkinsfile과 appConfigs.json을 이용해 컴포넌트별 Dockerfile, ECR repo, Helm values 경로를 매핑했습니다. 커밋에서 변경된 경로를 감지해서 필요한 컴포넌트만 병렬 빌드하고, 빌드한 이미지를 ECR에 push한 뒤 k8s manifest branch의 image tag를 자동으로 올리는 구조입니다.

데이터 파이프라인은 Airflow DAG와 dbt 모델로 구성했습니다. 특히 FDW 동기화 DAG에서는 원격 테이블 완료 상태를 확인한 뒤 일반 테이블은 CTAS로 빠르게 복제하고, 복호화가 필요한 테이블만 Python batch 경로로 분기했습니다. 복호화 경로는 임시 테이블에 먼저 적재하고 성공 시점에만 최종 테이블로 swap하도록 구성해 중간 실패 시 기존 데이터를 보호했습니다.

---

## 3. 기술적으로 깊게 물어볼 때

### Q. Jenkinsfile에서 어떤 점이 핵심인가요?

핵심은 Jenkinsfile에 컴포넌트를 전부 하드코딩하지 않고 `appConfigs.json`을 단일 배포 명세로 둔 점입니다. 이 파일에는 Dockerfile 경로, ECR repository, Helm values 파일, yq path가 들어 있습니다. Jenkins는 변경 파일 목록을 기준으로 어떤 컴포넌트를 빌드해야 하는지 계산하고, 대상이 여러 개면 parallel로 빌드합니다. 빌드 후에는 SemVer 태그를 증가시키고 ECR push 후 manifest branch의 Helm values tag를 갱신합니다.

---

### Q. FDW 동기화에서 왜 CTAS와 Python 경로를 나눴나요?

모든 테이블을 Python으로 row-by-row 처리하면 느립니다. 그래서 복호화가 필요 없는 테이블은 PostgreSQL의 `CREATE TABLE AS SELECT` 방식으로 DB 내부에서 빠르게 복제합니다. 반면 개인정보 복호화가 필요한 테이블은 Python에서 지정 컬럼만 복호화해야 하므로 server-side cursor로 batch fetch하고, `execute_values`로 page 단위 insert를 수행했습니다. 이렇게 해서 성능과 보안 요구사항을 분리했습니다.

---

### Q. 실패 시 데이터 정합성은 어떻게 지켰나요?

복호화 경로에서는 바로 target table을 덮어쓰지 않고 임시 테이블에 먼저 적재합니다. 모든 batch가 성공하면 마지막에 target table을 drop하고 임시 테이블을 rename하는 방식으로 swap합니다. 중간에 실패하면 임시 테이블만 정리하고 기존 target table은 유지되므로, 실패가 운영 데이터에 미치는 영향을 줄일 수 있습니다.

---

### Q. Kubernetes에서 운영 안정성을 위해 한 일은 무엇인가요?

Airflow, Jenkins, ArgoCD, Monitoring component를 Helm chart/values로 선언적으로 관리했습니다. private ECR 이미지를 사용하기 때문에 ECR token 만료 문제를 해결하기 위해 CronJob으로 ImagePullSecret을 주기적으로 갱신했습니다. 또한 Prometheus/Grafana/Loki/Promtail/Postgres Exporter를 구성해서 Airflow, Jenkins, ArgoCD, DB, 서버 리소스 지표를 확인할 수 있도록 했습니다.

---

### Q. 포트폴리오 코드가 회사 원본인가요?

아닙니다. 회사 원본 코드는 공개할 수 없기 때문에 구조와 문제 해결 방식만 유지하고, 회사명/계정/엔드포인트/테이블/컬럼/시크릿을 모두 제거한 비식별화 샘플로 재구현했습니다.
