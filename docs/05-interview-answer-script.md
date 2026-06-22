# 05. 면접 설명 메모

이 문서는 면접에서 프로젝트 범위를 설명할 때 참고하기 위한 메모입니다. 회사 원본 코드는 공개하지 않았고, 실제로 다뤘던 구성요소와 처리 방식을 중심으로 정리했습니다.

## 처음 설명할 때

이 프로젝트는 내부 데이터 플랫폼 운영 작업이었습니다. AWS Private 환경에 인프라가 구성되어 있었고, 그 위에서 k3s 기반 Kubernetes, Airflow, dbt, Jenkins, ArgoCD, Grafana 계열 모니터링을 함께 사용했습니다.

제가 정리한 공개용 저장소는 회사 원본 코드가 아니라, 실제 구조를 바탕으로 회사명, 계정, 엔드포인트, 테이블명, 시크릿을 제거한 재구현 예시입니다.

작업 범위는 크게 네 가지였습니다.

1. Terraform으로 관리되는 AWS 인프라 구조 파악 및 정리
2. k3s 위에서 운영되는 Airflow/Jenkins/ArgoCD/Monitoring 구성 관리
3. Jenkins 변경 감지 기반 이미지 빌드와 Helm values tag 갱신 흐름 정리
4. Airflow/dbt 기반 FDW 동기화, S3 파일 처리, LV1/LV2 데이터 변환 구성

## 조금 더 길게 설명할 때

인프라 쪽은 Terraform으로 VPC, Subnet, Security Group, RDS, S3, ECR, IAM 등을 모듈화해서 관리하는 구조였습니다. 주요 서버와 DB는 Private 환경 중심으로 두고, 운영 접근은 SSM과 제한된 포트포워딩을 사용하는 방향이었습니다.

플랫폼 쪽은 EC2 위 k3s 클러스터에 Airflow, dbt Runner, Jenkins, ArgoCD, Prometheus/Grafana/Loki 계열 컴포넌트를 올려 운영했습니다. 모든 구성이 Helm values 중심으로 관리되었고, Private ECR 이미지를 사용했기 때문에 imagePullSecret 만료 대응도 필요했습니다.

배포 쪽은 Jenkinsfile과 appConfigs.json을 사용했습니다. appConfigs.json에는 컴포넌트별 Dockerfile, ECR repository, Helm values 경로, image tag 변경 위치가 들어 있고, Jenkins는 변경 파일 기준으로 필요한 컴포넌트만 빌드했습니다. 빌드 후 ECR에 push하고 manifest branch의 Helm values tag를 갱신하면 ArgoCD가 클러스터에 반영하는 흐름이었습니다.

데이터 처리 쪽은 Airflow DAG와 dbt 모델이 중심이었습니다. 특히 FDW 동기화는 원격 테이블 완료 상태를 먼저 확인하고, 복호화가 필요 없는 테이블은 CTAS로 빠르게 복제했습니다. 복호화가 필요한 테이블은 Python batch 경로로 분리했고, temp table에 먼저 적재한 뒤 성공 시에만 target table로 swap해 실패 영향을 줄였습니다.

## 질문별 답변 메모

### Q. 이 프로젝트에서 제일 설명하고 싶은 부분은 무엇인가요?

FDW 동기화와 Jenkins 배포 흐름입니다. FDW 동기화는 소스 완료 여부, 복호화 대상 컬럼, 대용량 batch 처리, 실패 시 기존 테이블 보호까지 같이 고려한 작업이었습니다. Jenkins 배포 흐름은 변경된 컴포넌트만 빌드하고 Helm values image tag를 갱신해 GitOps 배포로 연결한 구조입니다.

### Q. Jenkinsfile에서는 어떤 점이 중요했나요?

Jenkinsfile에 컴포넌트별 로직을 전부 하드코딩하지 않고 `appConfigs.json`을 별도로 둔 점입니다. 컴포넌트별 Dockerfile 경로, ECR repository, Helm values 파일, yq path를 설정 파일에서 읽고, 변경된 파일 목록을 기준으로 빌드 대상을 계산했습니다. 그래서 새 컴포넌트가 추가되어도 Jenkinsfile 자체를 크게 바꾸지 않고 설정을 확장할 수 있는 구조였습니다.

### Q. FDW 동기화에서 CTAS와 Python batch를 왜 나눴나요?

모든 테이블을 Python으로 row 단위 처리하면 불필요하게 느려집니다. 복호화가 필요 없는 테이블은 PostgreSQL 내부에서 `CREATE TABLE AS SELECT`로 복제하는 편이 단순하고 빠릅니다. 반면 개인정보 복호화가 필요한 테이블은 특정 컬럼을 Python에서 처리해야 하므로 server-side cursor로 batch fetch하고, `execute_values`로 page 단위 insert를 수행했습니다.

### Q. 실패 시 데이터 정합성은 어떻게 지켰나요?

복호화 대상 테이블은 target table을 바로 덮어쓰지 않았습니다. 먼저 temp table에 전체 데이터를 적재하고, 모든 batch가 성공한 뒤에만 target table과 swap했습니다. 중간에 실패하면 temp table만 정리하고 기존 target은 유지되기 때문에, 실패가 운영 테이블에 바로 영향을 주지 않습니다.

### Q. Kubernetes 운영에서 기억나는 이슈는 무엇인가요?

Private ECR 이미지를 사용하다 보니 imagePullSecret 만료를 신경 써야 했습니다. 그래서 ECR token refresher CronJob을 두고 Secret을 주기적으로 갱신하는 방식을 사용했습니다. 또한 Airflow는 내장 DB가 아니라 외부 RDS를 사용하도록 구성해 Pod 생명주기와 metadata DB를 분리했습니다.

### Q. 이 코드가 회사 원본인가요?

아닙니다. 회사 원본 코드는 공개하지 않았습니다. 공개 저장소는 실제 구조와 문제 해결 방식만 남기고, 회사명, 계정 ID, 엔드포인트, 테이블명, 컬럼명, 시크릿을 제거해 다시 만든 샘플입니다.

## 피해야 할 표현

- “회사 코드를 그대로 올렸습니다.”
- “제가 전체 시스템을 혼자 다 만들었습니다.”
- “보안상 문제 되는 건 없을 것 같습니다.”
- “테이블명은 실제와 거의 같습니다.”

대신 아래처럼 말합니다.

```text
회사 원본 코드는 공개하지 않았고, 실제 운영 구조를 바탕으로 비식별화된 샘플을 재구현했습니다.
제가 담당하거나 분석한 범위는 인프라, Kubernetes 운영 구성, CI/CD, Airflow/dbt 파이프라인 연결 구조입니다.
```
