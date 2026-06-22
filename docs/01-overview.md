# 01. 작업 범위

원본은 하나의 저장소에서 브랜치를 나눠 관리하던 구조였다.

- Terraform branch: AWS 리소스
- Kubernetes branch: k3s 위에 올라가는 chart/values
- Main branch: Dockerfile, Jenkinsfile, image build/deploy
- Dags branch: Airflow DAG, dbt model, helper code

처음에는 DAG만 따로 정리할 수도 있었지만, 실제로는 DAG 코드만 보면 흐름이 끊긴다. Airflow가 올라가는 k3s, image를 만드는 Jenkins, image tag를 바꾸는 manifest branch, metadata DB로 쓰는 RDS, 파일을 주고받는 S3까지 같이 봐야 배치가 어떻게 운영되는지 설명된다.

그래서 이 저장소는 아래 순서로 나눴다.

```text
AWS resource
  -> k3s runtime
  -> Jenkins image build
  -> Helm values update
  -> ArgoCD sync
  -> Airflow/dbt pipeline
```

## 정리하면서 남긴 것

- Terraform module 구조
- Airflow, dbt Runner, Jenkins, ArgoCD, monitoring values 예시
- Jenkinsfile과 appConfigs.json 기반 배포 흐름
- FDW sync DAG의 처리 방식
- dbt mart model과 cleansing macro 예시
- ECR imagePullSecret 갱신 CronJob

## 정리하면서 뺀 것

- 회사명, 고객사명, 내부 시스템명
- 실제 AWS account, resource id, endpoint
- 실제 S3 bucket, ECR registry, RDS host
- DB 계정, password, token, webhook
- 실제 테이블명, 컬럼명, 고객 데이터
- 운영 로그 원문
- tfstate, tfvars, env, kubeconfig

## 문서 기준

공개된 예시는 실제 배포 파일이 아니라 구조 설명용이다. 다만 단순 pseudo code로만 만들지는 않았다. 원본에서 사용하던 흐름은 유지하고, 공개하기 어려운 이름과 값만 샘플 값으로 바꿨다.

예를 들어 FDW 동기화는 단순히 `select -> insert` 형태로 줄이지 않고, 소스 완료 확인, sync status 기록, CTAS 처리, Python batch 처리, temp table swap 흐름을 남겼다. Jenkins 쪽도 `docker build` 한 줄로 줄이지 않고, 변경 파일 기준으로 빌드 대상을 찾고 Helm values tag를 바꾸는 흐름을 남겼다.
