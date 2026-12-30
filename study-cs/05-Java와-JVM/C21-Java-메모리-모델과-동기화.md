# Java 메모리 모델과 동기화

**Java 메모리 모델**은 한 스레드가 쓴 값을 다른 스레드가 언제 볼 수 있는지 정한 규칙이다. 동기화는 이 규칙을 이용해 스레드 사이의 순서를 만드는 일이다.

스레드가 하나라면 코드는 적은 순서대로 실행된 것처럼 보인다. 실제로는 컴파일러와 CPU가 결과가 같은 범위에서 순서를 바꾸고, 한 번 읽은 값을 다시 읽지 않기도 한다. 혼자 볼 때는 차이가 없지만 다른 스레드가 중간을 보면 적은 순서와 다르게 보일 수 있다.

## 멈추지 않는 반복문

작업 스레드는 `running`이 `true`인 동안 반복하고, 메인 스레드가 이 값을 `false`로 바꾼다.

```java
boolean running = true;  // volatile이 없다

while (running) { i++; }  // 작업 스레드
running = false;          // 메인 스레드
```

값을 바꾸고 3초를 기다려도 작업 스레드는 끝나지 않았다. `volatile`을 붙이면 바로 끝난다(로컬 실행, JDK 21). 컴파일러가 보기에 반복문 안에는 `running`을 바꾸는 코드가 없으므로, 처음 읽은 값을 계속 써도 된다고 판단한 것이다. 한 스레드의 변경이 다른 스레드에 보이는 성질을 **가시성**이라고 한다.

## 앞의 변경이 보인다는 약속

언제 보이는지는 **happens-before** 관계로 정한다. A와 B 사이에 이 관계가 있으면 B는 A까지의 변경을 모두 본다. 시계로 A가 먼저 실행됐다는 것만으로는 부족하다. 관계가 없으면 보인다는 보장도 없다.

한 스레드가 금액을 적은 뒤 `ready`를 켜고, 다른 스레드가 `ready`를 확인한 뒤 금액을 읽는다고 하자.

```mermaid
%%{init: {"themeVariables": {"signalColor": "#7a8290"}, "sequence": {"width": 88, "actorMargin": 30, "diagramMarginX": 8, "mirrorActors": false, "wrap": true}}}%%
sequenceDiagram
    participant A as 스레드 A
    participant V as volatile ready
    participant B as 스레드 B
    Note over A: 금액에 5만 원을 씀
    A->>V: true를 씀
    V-->>B: true를 읽음
    Note over B: 금액 5만 원이 보임
```

한 스레드 안에서는 적은 순서대로 이 관계가 이어진다. `volatile` 변수에 쓴 일과 그 값을 읽은 일도 이어진다. 둘을 연결하면 B에는 `ready`뿐 아니라 그 전에 쓴 금액까지 보인다. `ready`가 일반 변수라면 `true`를 읽고도 금액은 0으로 보일 수 있다.

락도 같은 관계를 만든다. 락을 푼 일은 다음에 그 락을 획득한 일로 이어진다.

## 보이는 것과 끼어들지 못하는 것

여러 단계가 중간에 끊기지 않고 하나처럼 실행되는 성질을 **원자성**이라고 한다. 가시성과는 다른 보장이다.

| 도구 | 가시성 | 원자성이 지켜지는 범위 |
|---|---|---|
| `volatile` | 있음 | 읽기 한 번, 쓰기 한 번 |
| `AtomicInteger` | 있음 | 변수 하나의 계산 |
| `synchronized` | 있음 | 락으로 감싼 구간 전체 |

종료 신호처럼 한쪽이 쓰고 다른 쪽이 읽기만 하면 `volatile`로 충분하다. 읽은 값으로 새 값을 계산하면 아래 두 가지가 필요하다.

## volatile을 붙여도 왜 카운트가 틀릴까?

`count++`는 읽고, 더하고, 쓰는 세 단계다. `volatile`은 읽을 때 최신 값을 보게 하지만, 두 스레드가 같은 5를 읽고 나란히 6을 쓰는 일은 막지 못한다. 스레드 8개가 10만 번씩 늘리면 800,000이 되어야 한다.

| 방법 | 결과 |
|---|---|
| `int` | 652,236 |
| `volatile int` | 467,058 |
| `synchronized` | 800,000 |
| `AtomicInteger` | 800,000 |

틀린 값은 실행할 때마다 달라진다(로컬 측정, JDK 21). `synchronized`는 다른 스레드를 기다리게 하고, `AtomicInteger`는 **CAS**(Compare-And-Set)로 다시 시도한다. ‘아직 5라면 6으로 바꾼다’를 한 번에 실행하고, 그 사이 값이 바뀌었으면 실패를 알려 준다.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 240, "padding": 8, "nodeSpacing": 24, "rankSpacing": 36}}}%%
flowchart TD
    R["현재 값 5를 읽음"] --> C["아직 5라면 6으로 바꾸기"]
    C -->|"성공"| D["증가 완료"]
    C -->|"실패 · 이미 6"| R2["6을 다시 읽음"]
    R2 --> C2["아직 6이라면 7로 바꾸기"]
```

기다리지 않는 대신 많이 부딪힐수록 헛수고가 늘어난다. 이 실험에서는 80만 번을 더하는 동안 15만 번에서 50만 번까지 다시 시도했다.

함께 맞아야 하는 값이 둘이면 Atomic 두 개로는 부족하다. 주문 수를 늘리고 합계를 더하기 전에 다른 스레드가 읽으면 둘이 어긋난다. 이때는 두 변경을 같은 락으로 묶는다.

`ConcurrentHashMap`에서도 `get()` 뒤에 `put()`을 따로 부르면 800,000이 221,201로 줄었다. 한 번에 처리하는 `merge()`를 쓰면 맞는다.

**핵심** · 최신 값이 보인다고 해서 계산까지 안전한 것은 아니다. 읽은 값으로 새 값을 만들 때는 원자적 연산이나 같은 락으로 묶는다.

**확인 질문** · 서버가 두 대여도 `AtomicInteger`로 재고를 지킬 수 있을까? 이 도구들은 JVM 하나 안에서만 통한다. 서버마다 값이 따로 있으므로 두 서버가 함께 쓰는 곳에서 지켜야 한다. 그 방법은 [데이터베이스 락과 동시 갱신](../04-데이터베이스/C18-데이터베이스-락과-동시-갱신.md)에서 다룬다.

근거: [Java 언어 명세 17.4 · Memory Model](https://docs.oracle.com/javase/specs/jls/se21/html/jls-17.html#jls-17.4), [Java 21 · java.util.concurrent.atomic](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/atomic/package-summary.html)
