# 트랜잭션 격리 수준과 MVCC

**트랜잭션**은 여러 SQL을 하나의 작업으로 묶는 단위다. 계좌 이체를 생각해 보자. 출금과 입금은 함께 반영되거나 함께 취소되어야 한다. 출금만 반영된 채 서버가 멈추면 돈이 어느 계좌에도 남지 않는다.

실패하지 않아도 문제는 생긴다. 한 트랜잭션이 잔액을 두 번 읽는 사이에 다른 트랜잭션이 그 잔액을 바꿀 수 있다. 이때 두 번째 읽기가 무엇을 보여 줄지 정하는 규칙이 **격리 수준**이다.

많은 데이터베이스가 이 규칙을 **MVCC**(Multi-Version Concurrency Control, 다중 버전 동시성 제어)로 지킨다.

## ACID가 막는 네 가지 문제

트랜잭션이 지키는 네 가지 성질을 앞 글자만 따서 **ACID**라고 부른다.

- **원자성**(Atomicity): 출금만 반영되고 입금은 빠지는 일을 막는다. 실패하면 모두 되돌린다.
- **일관성**(Consistency): 잔액이 음수가 되는 것처럼 제약 조건을 어기는 변경을 막는다.
- **격리성**(Isolation): 다른 트랜잭션의 변경이 작업 중간에 영향을 주는 일을 막는다.
- **지속성**(Durability): 커밋한 변경이 장애로 사라지는 일을 막는다.

지속성은 **WAL**(Write-Ahead Log)로 지킨다. 변경 내용을 로그 파일에 먼저 쓰고 디스크에 저장된 것을 확인한 뒤 커밋을 완료한다. 테이블 파일은 나중에 한꺼번에 쓴다. 전원이 꺼져도 다시 시작할 때 로그를 읽어 복구할 수 있다.

커밋마다 디스크를 기다리므로 커밋이 잦으면 느려진다. 2,000건을 한 건마다 커밋하면 353ms, 한 트랜잭션으로 묶으면 148ms, 여러 건을 한 번에 보내는 배치로 바꾸면 21ms가 걸렸다(로컬 측정, PostgreSQL 19).

네 성질 가운데 단계를 고를 수 있는 것은 격리성뿐이며, 그 단계가 격리 수준이다. 낮춰도 롤백은 그대로 되고 커밋한 값도 남는다. 다른 트랜잭션이 한 일이 내 조회에 더 많이 보일 뿐이다.

## 두 SELECT 사이에 다른 트랜잭션이 커밋하면

잔액이 1,000원인 계좌를 트랜잭션 A가 두 번 읽는다. 그 사이에 트랜잭션 B가 잔액을 2,000원으로 바꾸고 커밋한다.

```mermaid
%%{init: {"themeVariables": {"signalColor": "#7a8290"}, "sequence": {"width": 88, "actorMargin": 30, "diagramMarginX": 8, "mirrorActors": false, "wrap": true}}}%%
sequenceDiagram
    participant A as 트랜잭션 A
    participant D as 계좌 DB
    participant B as 트랜잭션 B
    A->>D: 첫 SELECT
    D-->>A: 1,000원
    B->>D: 2,000원으로 변경
    B->>D: 커밋
    A->>D: 다시 SELECT
    Note over A,D: Read Committed 2,000원
    Note over A,D: Repeatable Read 1,000원
```

A에게 생길 수 있는 문제는 무엇을 읽느냐로 구분한다.

- **더티 리드**(dirty read): B가 커밋하기 전인데 2,000원이 보인다. B가 롤백하면 A는 존재한 적 없는 값으로 계산한 셈이 된다.
- **반복 불가능한 읽기**(non-repeatable read): B가 커밋한 뒤 같은 행이 2,000원으로 바뀌어 보인다.
- **팬텀 리드**(phantom read): B가 새 계좌를 추가해 같은 조건의 행이 3개에서 4개로 늘어 보인다.

SQL 표준은 어느 현상까지 허용하는지로 네 단계를 나눈다.

| 격리 수준 | 더티 리드 | 반복 불가능한 읽기 | 팬텀 리드 |
|---|---|---|---|
| Read Uncommitted | 허용 | 허용 | 허용 |
| Read Committed | 막음 | 허용 | 허용 |
| Repeatable Read | 막음 | 막음 | 허용 |
| Serializable | 막음 | 막음 | 막음 |

허용은 일어날 수 있다는 뜻이다. 제품이 더 강하게 막아도 되며, PostgreSQL의 Repeatable Read는 팬텀 리드도 막는다.

## 값을 덮어쓰지 않고 버전을 남기는 이유

A가 계속 같은 값을 보게 하는 단순한 방법은 A가 읽는 동안 B의 변경을 막는 것이다. 그러면 10초 걸리는 월간 보고서를 조회할 때 같은 행을 바꾸려는 주문이 모두 기다린다. MVCC는 B가 값을 바꿔도 이전 값을 남겨 두고, A에게는 A가 봐야 할 시점의 값을 보여 준다.

각 버전에는 그 값을 쓴 트랜잭션의 번호가 붙는다. **스냅샷**은 어느 트랜잭션까지 커밋됐는지 적어 둔 기준이다. 조회는 스냅샷을 만들 때 이미 커밋된 버전 가운데 가장 최근 것을 고른다.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 120, "padding": 8, "nodeSpacing": 24, "rankSpacing": 36}}}%%
flowchart TD
    S2["B가 커밋한 뒤 만든 스냅샷"] --> N["`최신 버전 2,000원
200번이 변경`"]
    N -->|"이전 버전"| O["`이전 버전 1,000원
100번이 변경`"]
    S1["B가 커밋하기 전 만든 스냅샷"] --> O
```

A의 스냅샷을 만들 때 200번 트랜잭션은 커밋되지 않았으므로 A는 1,000원을 읽는다. 읽는 쪽과 바꾸는 쪽이 다른 버전을 보기 때문에 서로 기다리지 않는다. 다만 두 트랜잭션이 같은 행을 함께 바꾸려 하면 한쪽이 기다린다.

이전 버전을 두는 곳은 제품마다 다르다. PostgreSQL은 테이블 안에 새 버전을 추가하고, 필요 없어진 버전은 **VACUUM**이 정리한다. MySQL의 InnoDB는 행을 그 자리에서 고치고 이전 값은 언두 로그라는 별도의 공간에 적어 둔다.

## 트랜잭션을 오래 열어 두면 생기는 일

이전 버전은 그것을 볼 수 있는 트랜잭션이 모두 끝나야 지울 수 있다. 2만 행을 30번 갱신하고 그때마다 VACUUM을 실행해 보았다. 테이블은 1.4MB에 머물렀다. 그런데 읽기 트랜잭션 하나를 열어 둔 채로 하니 이전 버전 60만 개가 지워지지 않고 남아 21MB가 됐다.

테이블이 커지면 같은 조회도 더 많은 페이지를 읽는다. 원인은 느린 쿼리가 아니라 닫지 않은 트랜잭션일 수 있다. 트랜잭션 안에서 외부 API를 기다리거나, 개발 도구에서 조회만 하고 커밋하지 않은 채 두는 경우가 대표적이다. PostgreSQL에서는 `pg_stat_activity`에서 오래된 트랜잭션을 찾을 수 있다.

## 한 트랜잭션에서 같은 SELECT 결과가 달라질 수 있을까?

달라질 수 있다. 결과를 정하는 것은 스냅샷을 만드는 시점이다.

- Read Committed는 SELECT를 실행할 때마다 스냅샷을 새로 만들므로 A의 두 번째 SELECT가 2,000원을 읽는다.
- Repeatable Read는 첫 조회에서 만든 스냅샷을 트랜잭션이 끝날 때까지 쓰므로 두 번 모두 1,000원이다.

PostgreSQL의 기본값은 Read Committed이고 MySQL(InnoDB)의 기본값은 Repeatable Read다. 합계와 건수를 따로 조회하는 정산 보고서처럼 여러 SELECT가 같은 시점을 봐야 하면 Repeatable Read를 고른다.

반대로 읽은 재고로 판매 여부를 정하고 수량을 바꾼다면 스냅샷에 의존하면 안 된다. 과거 값으로 판단하기 때문이다. InnoDB에서는 같은 트랜잭션 안에서도 행을 잠그는 `SELECT ... FOR UPDATE`가 최신 값인 2,000원을 돌려준다. 이런 갱신은 [데이터베이스 락과 동시 갱신](C18-데이터베이스-락과-동시-갱신.md)에서 다룬다.

## 스냅샷으로 막지 못하는 쓰기 왜곡

당직이 두 명이고 한 명은 꼭 남아야 하는 규칙이 있다. 지수와 유진이 동시에 당직을 빼려 한다.

```mermaid
%%{init: {"themeVariables": {"signalColor": "#7a8290"}, "sequence": {"width": 88, "actorMargin": 30, "diagramMarginX": 8, "mirrorActors": false, "wrap": true}}}%%
sequenceDiagram
    participant A as 지수
    participant D as 당직 DB
    participant B as 유진
    A->>D: 당직 수 조회
    D-->>A: 2명
    B->>D: 당직 수 조회
    D-->>B: 2명
    A->>D: 지수 제외, 커밋
    B->>D: 유진 제외, 커밋
    Note over A,B: 남은 당직 0명
```

서로 다른 행을 고쳤으므로 같은 행을 두고 부딪히지 않았다. 그런데 둘이 읽은 조건은 이미 거짓이 됐다. 이를 **쓰기 왜곡**(write skew)이라고 한다. PostgreSQL의 Repeatable Read에서 실행하니 둘 다 커밋에 성공해 당직이 0명이 됐다.

Serializable로 바꾸면 데이터베이스가 읽은 것과 쓴 것의 관계를 추적하다가 한쪽에 오류(`40001`)를 낸다. 이 오류는 버그가 아니라 다시 실행하라는 신호다. 트랜잭션을 처음부터 다시 실행하는 코드가 필요하다. 규칙이 하나뿐이라면 당직표를 대표하는 행을 먼저 잠그는 방법이 더 간단하다.

**핵심** · 격리 수준은 다른 트랜잭션의 커밋이 언제부터 내 조회에 보이는지를 정한다. MVCC는 이전 버전을 남겨 읽기와 쓰기가 서로 기다리지 않게 한다.

## 면접 꼬리 질문

**Repeatable Read를 쓰면 두 트랜잭션이 재고를 하나씩 줄여도 안전할까?**

고정되는 것은 읽는 값뿐이라 쓸 때의 충돌은 따로 다뤄야 한다. PostgreSQL은 이미 바뀐 행을 수정하려는 쪽에 오류를 내므로 그 트랜잭션을 처음부터 다시 실행한다. InnoDB는 오류 없이 최신 값 위에 쓰므로, 읽은 값으로 계산해 저장하면 앞의 변경이 사라질 수 있다.

**가장 안전한 Serializable을 기본으로 쓰지 않는 이유는 무엇일까?**

동시에 처리할 수 있는 양이 줄기 때문이다. InnoDB는 일반 조회에도 락을 걸어 기다림이 늘고, PostgreSQL은 충돌한 트랜잭션을 실패시켜 재시도가 늘어난다. 대부분의 기능은 Read Committed로 충분하고, 문제가 되는 곳만 락이나 조건부 갱신으로 지킨다.

**InnoDB의 Repeatable Read는 팬텀 리드를 어떻게 막을까?**

일반 SELECT는 스냅샷을 읽으므로 새 행이 보이지 않는다. `SELECT ... FOR UPDATE`처럼 잠그는 조회는 최신 값을 읽으므로 다른 방법이 필요하다. 찾은 행뿐 아니라 행과 행 사이의 간격까지 잠가 새 행이 들어오지 못하게 한다. 이를 갭 락이라고 한다.

**커밋했다는 응답을 받은 직후 전원이 꺼지면 데이터는 남아 있을까?**

남아 있다. 커밋은 로그가 디스크에 저장된 뒤에 완료되고, 다시 시작할 때 로그를 읽어 테이블에 반영한다. 속도를 위해 디스크를 기다리지 않게 설정했다면 마지막 몇 건을 잃을 수 있다. 디스크 자체가 고장 나는 경우까지 대비하려면 다른 서버로 복제해야 한다.

**모든 행을 지울 때 DELETE와 TRUNCATE는 무엇이 다를까?**

`DELETE`는 행마다 지웠다는 표시와 로그를 남긴다. 100만 행을 지우는 데 764ms가 걸렸고 테이블은 66MB 그대로였다. 이 공간은 VACUUM이 정리한 뒤에 다시 쓴다. `TRUNCATE`는 테이블의 파일을 통째로 비우므로 15ms에 끝나고 공간도 바로 반환한다.

대신 `TRUNCATE`는 조건을 줄 수 없고, 실행하는 동안 조회까지 막는다. MySQL에서는 자동으로 커밋되어 롤백할 수도 없다. `DROP TABLE`은 테이블 자체를 없앤다. 오래된 행만 지울 때는 `DELETE`를 1만 건씩 나눠 커밋해 락을 짧게 가진다.

**조회만 하는 작업에도 트랜잭션이 필요할까?**

SELECT 하나라면 필요 없다. 여러 SELECT가 같은 시점의 데이터를 봐야 하면 Repeatable Read 트랜잭션으로 묶는다. 읽기 전용으로 표시해 두면 실수로 변경하는 일을 막을 수 있다.

근거: [PostgreSQL · 트랜잭션 격리](https://www.postgresql.org/docs/current/transaction-iso.html), [PostgreSQL · WAL](https://www.postgresql.org/docs/current/wal-intro.html), [PostgreSQL · VACUUM](https://www.postgresql.org/docs/current/routine-vacuuming.html), [PostgreSQL · TRUNCATE](https://www.postgresql.org/docs/current/sql-truncate.html), [MySQL 8.4 · 격리 수준](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-transaction-isolation-levels.html), [MySQL 8.4 · 스냅샷 읽기](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-consistent-read.html), [MySQL 8.4 · 잠그는 읽기](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-locking-reads.html)
