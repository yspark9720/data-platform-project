# 01. 프로젝트 개요와 정리 기준

이 저장소는 내부 데이터 플랫폼 운영 경험을 공개 가능한 형태로 재구성한 문서와 예시 코드입니다. 원본 프로젝트는 하나의 기능만 담당하는 저장소가 아니라, 인프라 구성, Kubernetes 운영, 이미지 빌드/배포, Airflow/dbt 데이터 처리 코드가 브랜치별로 나뉘어 관리되는 구조였습니다.

공개용 저장소에서는 회사명, 계정 ID, 엔드포인트, 실제 테이블명, 시크릿을 제거하고 작업 구조와 처리 방식을 중심으로 정리했습니다.

## 원본 저장소 구성

| 구분 | 원본 브랜치 역할 | 공개용 저장소에 남긴 범위 |
|---|---|---|
| 인프라 | Terraform 기반 AWS 리소스 관리 | VPC, Private Subnet, RDS, S3, ECR, IAM, Security Group 모듈 구조 예시 |
| 플랫폼 | k3s/Kubernetes 구성요소 관리 | Airflow, Jenkins, ArgoCD, dbt Runner, Monitoring stack Helm values 예시 |
| 배포 | Dockerfile, Jenkinsfile, 배포 설정 관리 | 변경 파일 기준 이미지 빌드, ECR push, Helm values image tag 갱신 흐름 |
| 데이터 처리 | Airflow DAG와 dbt 모델 관리 | FDW 동기화, S3 파일 처리, LV0/LV1/LV2 데이터 계층 처리 예시 |

## 작업 범위를 함께 정리한 이유

Airflow DAG는 단독으로 존재하지 않았습니다. DAG가 정상적으로 실행되려면 아래 조건이 함께 맞아야 했습니다.

- 원격 DB와 RDS 사이의 네트워크 경로
- Airflow metadata DB와 적재 대상 PostgreSQL 구성
- DAG 코드와 dbt project가 올라가는 컨테이너 이미지
- 이미지를 저장하는 ECR repository
- Kubernetes에서 이미지를 pull하기 위한 Secret
- Jenkins에서 이미지 tag를 갱신하는 배포 흐름
- 실패 여부를 확인할 수 있는 로그와 지표

그래서 공개용 저장소도 단순 DAG 샘플만 남기지 않고, 데이터 파이프라인이 실제로 운영되기 위해 필요한 주변 구성까지 함께 정리했습니다.

```text
Terraform
  -> AWS 네트워크, RDS, S3, ECR, IAM 구성

k3s / Kubernetes
  -> Airflow, Jenkins, ArgoCD, dbt Runner, Monitoring stack 실행

Jenkins / ECR / ArgoCD
  -> 변경된 컴포넌트 이미지 빌드
  -> ECR push
  -> Helm values image tag 갱신
  -> ArgoCD 동기화

Airflow / dbt
  -> FDW/S3 기반 수집
  -> LV0/LV1/LV2 데이터 계층 처리
  -> 외부 시스템 refresh/export 실행
```

## 운영 중 고려한 부분

### Private 환경의 접근 경로

주요 서버와 DB는 Private Subnet 중심으로 두고, 운영 접근은 SSM과 제한된 포트포워딩을 사용하는 구조였습니다. 이 구조에서는 서버 생성뿐 아니라 보안그룹, VPC Endpoint, IAM 권한, 접근 경로를 함께 맞춰야 했습니다.

### Kubernetes 구성 관리

Airflow, Jenkins, ArgoCD, Grafana 계열 컴포넌트를 k3s 위에서 Helm values로 관리했습니다. 운영 중에는 외부 RDS 연결, ECR imagePullSecret 만료, NodePort 접근, 리소스 요청/제한, 로그와 메트릭 수집 설정을 함께 관리해야 했습니다.

### 변경 범위를 줄이는 배포 방식

Jenkins는 `appConfigs.json`을 기준으로 컴포넌트별 Dockerfile, ECR repository, Helm values 경로를 읽습니다. 커밋에서 변경된 파일을 기준으로 필요한 이미지만 빌드하고, 빌드된 image tag만 manifest branch에 반영하는 흐름으로 구성했습니다.

### FDW 동기화 실패 영향 최소화

원격 테이블 동기화는 실패했을 때 기존 운영 테이블을 깨뜨리지 않는 것이 중요했습니다. 복호화가 필요 없는 테이블은 CTAS로 복제하고, 복호화가 필요한 테이블은 Python batch 경로로 분리했습니다. 복호화 대상 테이블은 temp table에 먼저 적재한 뒤 전체 batch가 성공했을 때만 target table과 swap하도록 구성했습니다.

### 공개 가능한 내용과 제거해야 할 내용 분리

원본에는 AWS Account ID, ECR 주소, S3/RDS 엔드포인트, 내부 테이블명, 접속 정보성 값이 포함되어 있었습니다. 공개용 저장소에는 원본 코드를 그대로 옮기지 않고, 처리 구조를 설명할 수 있는 샘플 코드와 문서만 남겼습니다.

## 공개용 저장소에 포함한 것

- Terraform module skeleton
- Kubernetes/Helm values 예시
- Jenkins 변경 감지 기반 선택 빌드 예시
- Airflow FDW 동기화 DAG 예시
- dbt 고객 마트 모델 예시
- 비식별화 점검 기준
- 면접 및 이력서 작성 시 참고할 수 있는 설명 메모

## 설명 기준

회사 원본 코드는 공개하지 않았습니다. 이 저장소는 실제 운영 구조를 바탕으로 회사명, 계정, 엔드포인트, 테이블명, 컬럼명, 시크릿을 제거한 재구현 예시입니다. 설명할 때도 특정 회사나 내부 시스템명이 아니라, AWS Private 환경에서 데이터 플랫폼을 운영하기 위해 어떤 구성요소를 연결했고 어떤 문제를 처리했는지를 기준으로 설명합니다.
