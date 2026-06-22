# 04. 데이터 파이프라인

Airflow는 스케줄과 작업 순서를 잡고, dbt는 SQL transform을 담당한다. PostgreSQL은 raw/stage/mart 테이블과 Airflow metadata를 같이 다룬다.

## DAG 분류

| group | 내용 |
|---|---|
| FDW sync | 외부 PostgreSQL/운영 DB 테이블 동기화 |
| S3 ingest | S3 파일 압축 해제, CSV 정규화, 적재 |
| dbt transform | LV1, LV2 model 실행 |
| external refresh | 외부 시스템 refresh, segment 전달 |

## FDW sync

FDW sync는 매번 무작정 복사하지 않는다. 먼저 소스 쪽 batch 완료 상태를 확인하고, 이미 처리한 테이블인지 sync status를 본다.

```text
source done check
  -> target date/status check
  -> table sync start
  -> CTAS or Python batch
  -> status update
```

### CTAS 경로

복호화가 필요 없는 테이블은 PostgreSQL에서 바로 처리한다.

```sql
CREATE TABLE target_table_tmp AS
SELECT *
FROM foreign_table;
```

Python으로 row를 하나씩 가져오지 않아도 되기 때문에 이쪽이 빠르다.

### Python batch 경로

복호화 대상 컬럼이 있으면 Python으로 따로 처리한다.

```text
server-side cursor
  -> batch fetch
  -> decrypt selected columns
  -> execute_values insert
  -> temp table swap
```

중간에 실패했을 때 target table이 깨지지 않도록 temp table에 먼저 넣는다. 전체 batch가 끝난 뒤에만 기존 table과 swap한다.

## dbt layer

dbt는 대략 아래처럼 나눴다.

```text
LV0 raw
  -> LV1 standard
  -> LV2 mart
```

LV1에서는 소스마다 다른 형식을 맞추고, LV2에서는 고객 단위 mart로 모은다. 연락처 정규화처럼 여러 model에서 반복되는 처리는 macro로 뺐다.

## 상태 관리

Airflow task 로그만으로는 테이블별 처리 상태를 보기 어렵다. 그래서 sync status 테이블을 따로 두고 날짜, 테이블명, 처리 상태, row count, error message를 남긴다.

이 상태 테이블이 있어야 같은 날짜 재실행, 일부 테이블 재처리, 실패 지점 확인이 가능하다.
