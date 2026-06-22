# 05. 면접 설명 메모

외워서 말하는 스크립트라기보다, 프로젝트 질문이 들어왔을 때 빠뜨리지 않기 위해 정리한 메모입니다. 회사명과 내부 시스템명은 말하지 않고, 맡았던 구조와 처리 방식 중심으로 설명합니다.

## 짧게 설명할 때

AWS Private 환경에서 운영되는 데이터 플랫폼을 다뤘습니다. Terraform으로 인프라가 관리되고, EC2 위 k3s 클러스터에 Airflow, dbt Runner, Jenkins, ArgoCD, Grafana/Prometheus/Loki 계열 컴포넌트가 올라가 있는 구조였습니다.

데이터 처리는 Airflow와 dbt가 담당했고, 배포는 Jenkins에서 이미지를 빌드해 ECR에 push한 뒤 Helm values의 image tag를 바꾸고 ArgoCD가 반영하는 흐름이었습니다.

공개한 GitHub 코드는 회사 원본이 아니라, 회사명, 계정, endpoint, 테이블명, secret을 제거하고 같은 흐름을 설명할 수 있게 다시 만든 샘플입니다.

## 조금 길게 설명할 때

인프라는 Terraform으로 VPC, Subnet, Security Group, RDS, S3, ECR, IAM 등을 관리했습니다. 주요 서버와 DB는 Private 환경 중심이었고, 운영 접근은 SSM이나 제한된 포트포워딩을 사용하는 방식이었습니다.

플랫폼 쪽은 k3s 위에 Airflow, dbt Runner, Jenkins, ArgoCD, Monitoring stack이 같이 올라가 있었습니다. Private ECR 이미지를 사용했기 때문에 imagePullSecret 만료 대응이 필요했고, 이 부분은 CronJob으로 주기 갱신하는 구조를 사용했습니다.

배포는 Jenkinsfile과 appConfigs.json이 중심이었습니다. appConfigs.json에 컴포넌트별 Dockerfile, ECR repository, Helm values 경로, image tag 위치를 정의하고, Jenkins는 변경된 파일을 기준으로 필요한 이미지만 빌드했습니다. 빌드 후에는 ECR에 push하고 manifest branch의 Helm values tag를 갱신했습니다.

데이터 파이프라인은 Airflow DAG와 dbt 모델로 구성했습니다. FDW 동기화에서는 소스 완료 상태를 먼저 확인하고, 복호화가 필요 없는 테이블은 CTAS로 복제했습니다. 복호화가 필요한 테이블은 Python batch 경로로 분리하고, temp table에 먼저 적재한 뒤 성공했을 때만 target table과 swap했습니다.

## 질문별 메모

### Q. 제일 깊게 설명할 수 있는 부분은?

FDW 동기화와 Jenkins 배포 흐름입니다. FDW 동기화는 단순 복사가 아니라 소스 완료 확인, 테이블별 상태 기록, 복호화 대상 분기, batch insert, 실패 시 기존 테이블 보호까지 같이 봐야 했습니다. Jenkins 쪽은 변경된 컴포넌트만 빌드하고 Helm values tag를 갱신해서 ArgoCD 배포로 연결한 흐름을 설명할 수 있습니다.

### Q. Jenkinsfile에서 신경 쓴 부분은?

컴포넌트별 로직을 Jenkinsfile에 계속 하드코딩하지 않도록 `appConfigs.json`으로 뺐습니다. Dockerfile 경로, ECR repository, values 파일, yq path를 설정 파일에서 읽고, 변경 파일 목록을 기준으로 빌드 대상을 계산했습니다. 새 컴포넌트가 추가되어도 Jenkinsfile 자체를 크게 바꾸지 않는 구조로 가져갔습니다.

### Q. CTAS와 Python batch를 나눈 이유는?

복호화가 필요 없는 테이블까지 Python으로 row 단위 처리하면 느리고 복잡합니다. 그래서 일반 테이블은 PostgreSQL 내부에서 `CREATE TABLE AS SELECT`로 처리했습니다. 반대로 복호화가 필요한 테이블은 특정 컬럼을 Python에서 처리해야 해서 server-side cursor로 batch fetch하고 `execute_values`로 page 단위 insert를 했습니다.

### Q. 실패했을 때 데이터는 어떻게 보호했는지?

복호화 대상 테이블은 target table을 바로 덮지 않았습니다. temp table에 먼저 전체 데이터를 적재하고, 모든 batch가 성공한 뒤에만 swap했습니다. 중간에 실패하면 temp table만 정리하고 기존 target은 유지되기 때문에 실패가 운영 테이블에 바로 반영되지 않습니다.

### Q. Kubernetes 쪽에서 기억나는 부분은?

Private ECR 이미지를 쓰다 보니 imagePullSecret 만료 처리가 필요했습니다. 그래서 ECR token refresher CronJob을 두고 Secret을 주기적으로 갱신했습니다. Airflow는 내장 PostgreSQL보다 외부 RDS를 사용하도록 구성해서 Pod 생명주기와 metadata DB 생명주기를 분리했습니다.

### Q. GitHub에 올린 코드가 원본인지?

원본이 아닙니다. 회사 원본 코드는 공개하지 않았고, 같은 구조를 설명할 수 있게 비식별화해서 다시 만든 샘플입니다. 회사명, 계정 ID, endpoint, 테이블명, 컬럼명, secret은 제거했습니다.

## 말할 때 조심할 것

- “회사 코드를 그대로 올렸다”라고 말하지 않기
- “혼자 전체를 다 만들었다”처럼 과하게 말하지 않기
- 실제 회사명, 고객사명, 내부 시스템명 말하지 않기
- 실제 테이블명과 컬럼명을 예시로 들지 않기
- 보안 검토 없이 “문제 없다”라고 단정하지 않기

대신 아래 정도로 말하면 됩니다.

```text
회사 원본 코드는 공개하지 않았고, 실제 운영 구조를 바탕으로 비식별화된 샘플을 다시 만들었습니다.
제가 설명할 수 있는 범위는 AWS 인프라, k3s 운영 구성, Jenkins 배포 흐름, Airflow/dbt 데이터 파이프라인 연결 구조입니다.
```
