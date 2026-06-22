# 01. 프로젝트 개요와 정리 기준

원본 저장소는 브랜치별로 역할이 나뉘어 있었습니다. Terraform 브랜치에는 AWS 구성, k8s 브랜치에는 Kubernetes 리소스, main 브랜치에는 Dockerfile과 Jenkins 배포 코드, dags 브랜치에는 Airflow DAG와 dbt 코드가 들어 있었습니다.

처음에는 Airflow DAG 위주로만 정리할 수도 있었지만, 실제로는 DAG만 떼어놓고 설명하기가 어려웠습니다. DAG가 돌려면 RDS, ECR, k3s, Jenkins, ArgoCD, Secret, S3 경로가 같이 맞아야 했고, 장애가 났을 때도 DAG 코드만 보는 게 아니라 배포/인프라/DB 상태를 같이 봐야 했습니다.

그래서 이 저장소는 데이터 처리 코드만 따로 떼지 않고, 운영 흐름 기준으로 정리했습니다.

## 원본 브랜치 기준

| 브랜치 성격 | 다루던 내용 | 공개용으로 남긴 것 |
|---|---|---|
| Terraform | VPC, Subnet, RDS, S3, ECR, IAM, Security Group | 실제 값 제거 후 모듈 구조만 예시화 |
| Kubernetes | Airflow, Jenkins, ArgoCD, dbt Runner, Monitoring | Helm values와 Secret 참조 방식 예시 |
| Main | Dockerfile, Jenkinsfile, appConfigs.json | 변경 감지 기반 이미지 빌드/배포 흐름 |
| Dags | Airflow DAG, dbt models/macros, helper 코드 | FDW 동기화와 mart 변환 흐름 |

## 정리할 때 기준으로 둔 것

### 원본 이름은 최대한 제거

회사명, 고객사명, 내부 시스템명, 실제 테이블명은 남기지 않았습니다. 프로젝트를 설명하는 데 꼭 필요한 경우에도 `customer`, `orders`, `events`, `marketing_consent`처럼 일반적인 이름으로 바꿨습니다.

### 코드 전체보다 흐름을 남김

원본을 통째로 옮기면 공개하기도 어렵고, 보는 사람 입장에서도 핵심이 흐려질 수 있다고 봤습니다. 그래서 전체 파일을 다 넣기보다 아래 흐름이 보이게만 재구성했습니다.

```text
Terraform으로 AWS 기반 리소스 구성
  -> k3s 위에 Airflow/Jenkins/ArgoCD/Monitoring 배포
  -> Jenkins에서 변경된 컴포넌트만 이미지 빌드
  -> ECR push 후 Helm values tag 갱신
  -> ArgoCD가 클러스터에 반영
  -> Airflow/dbt가 FDW/S3 기반 데이터 처리
```

### 실제로 신경 썼던 부분을 남김

문서에는 단순 기술 스택보다 운영 중 신경 써야 했던 부분을 남겼습니다.

- Private Subnet 환경에서 접근 경로를 어떻게 둘지
- ECR imagePullSecret 만료를 어떻게 처리할지
- Airflow metadata DB를 Pod 생명주기와 어떻게 분리할지
- Jenkinsfile이 컴포넌트별 설정에 너무 묶이지 않게 할지
- FDW 동기화 실패 시 기존 target table을 어떻게 보호할지
- 복호화 대상 컬럼 처리 중 원문 값이 로그에 남지 않게 할지

## 이 저장소에 넣은 것

- Terraform module skeleton
- Kubernetes Helm values 예시
- ECR token refresher CronJob 예시
- Jenkinsfile과 appConfigs.json 예시
- Airflow FDW 동기화 DAG 예시
- dbt customer mart 예시
- 공개 전 제거 항목 체크 문서
- 면접/이력서용 메모

## 이 저장소에 넣지 않은 것

- 회사 GitHub 원본 코드
- 실제 계정 ID, endpoint, bucket 이름
- DB 계정/패스워드, token, webhook
- 실제 테이블명/컬럼명/고객 데이터
- 내부 Git URL, Jenkins credential ID
- 운영 로그 원문
- tfstate, tfvars, env, kubeconfig

## 정리하면서 느낀 점

이 프로젝트는 코드 하나만 잘 짜면 끝나는 구조가 아니었습니다. Airflow DAG 하나를 수정해도 이미지 빌드, ECR push, Helm values tag 변경, ArgoCD 반영, DB 연결, Secret 설정까지 같이 맞아야 했습니다.

그래서 공개용으로도 “DAG 예시”만 남기기보다, 데이터 파이프라인이 운영 환경에 올라가기까지 어떤 구성들이 연결되는지 보이게 정리했습니다.
