# 03. 배포 흐름

Jenkins 쪽은 이미지 빌드와 manifest tag 변경을 같이 처리한다.

```mermaid
flowchart LR
    A[commit] --> B[changed files]
    B --> C[match appConfigs.json]
    C --> D[build target list]
    D --> E[docker build]
    E --> F[ecr push]
    F --> G[update values.yaml]
    G --> H[push manifest branch]
    H --> I[argocd sync]
```

## appConfigs.json

컴포넌트별 설정은 Jenkinsfile 안에 직접 박지 않고 `appConfigs.json`으로 뺐다.

```json
{
  "airflow": {
    "watchPaths": ["airflow/", "common/"],
    "dockerfile": "docker/airflow/Dockerfile",
    "imageRepository": "sample-airflow",
    "valuesFile": "charts/airflow/values.yaml",
    "imageTagPath": ".images.airflow.tag"
  }
}
```

새 이미지가 늘어나면 Jenkinsfile을 계속 수정하는 대신 설정 파일에 항목을 추가하는 방식이다.

## 변경 감지

모든 이미지를 매번 빌드하지 않는다. commit에서 변경된 파일을 보고 watch path에 걸리는 컴포넌트만 빌드 대상으로 잡는다.

```text
examples/airflow/**  -> airflow image
examples/dbt/**      -> dbt-runner image
examples/cicd/**     -> deploy pipeline only
```

빌드 대상이 여러 개면 병렬로 처리할 수 있다.

## image tag 반영

이미지 push 후에는 Kubernetes manifest 쪽 values 파일의 tag를 바꾼다.

```text
Docker build
  -> ECR push
  -> yq로 values.yaml image tag 수정
  -> manifest branch commit/push
  -> ArgoCD sync
```

이 흐름을 둔 이유는 cluster에 직접 `kubectl set image`를 치지 않기 위해서다. 클러스터 상태는 manifest branch를 기준으로 맞추고, 배포 이력도 Git에 남긴다.

## 공개 예시에서 뺀 값

- 실제 ECR registry
- 실제 Git URL
- 실제 credential id
- 실제 AWS account
- 실제 S3 path

예시 파일에서는 placeholder와 sample repository 이름만 사용한다.
