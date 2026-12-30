# Java 메모리 모델과 동기화

**Java 메모리 모델**은 한 스레드가 쓴 값을 다른 스레드가 언제 볼 수 있는지 정한 규칙이다. 동기화는 이 규칙을 이용해 여러 스레드가 같은 데이터를 안전하게 읽고 쓰게 하는 일이다. 여러 스레드가 동시에 실행해도 결과가 맞는 코드를 **스레드 안전**하다고 한다.

스레드가 하나라면 코드는 적은 순서대로 실행된 것처럼 보인다. 실제로는 컴파일러와 CPU가 결과가 같은 범위에서 순서를 바꾸고, 한 번 읽은 값을 다시 읽지 않기도 한다. 속도를 높이기 위해서다. 다른 스레드가 중간 상태를 보면 적은 순서와 다르게 보일 수 있다.

## 멈추지 않는 반복문

작업 스레드는 `running`이 `true`인 동안 반복하고, 메인 스레드가 이 값을 `false`로 바꾼다.

```java
boolean running = true;  // volatile이 없다

while (running) { i++; }  // 작업 스레드
running = false;          // 메인 스레드
```

값을 바꾸고 3초를 기다려도 작업 스레드는 끝나지 않았다. `volatile`을 붙이면 바로 끝난다(로컬 실행, JDK 21). 반복문 안에는 `running`을 바꾸는 코드가 없으므로, 컴파일러가 처음 읽은 값을 계속 써도 된다고 판단한 것이다. 한 스레드의 변경이 다른 스레드에 보이는 성질을 **가시성**이라고 한다.

## 앞의 변경이 보인다는 약속

언제 보이는지는 **happens-before** 관계로 정한다. A와 B 사이에 이 관계가 있으면 B는 A까지의 변경을 모두 본다. 관계가 없으면 A가 시간상 먼저 실행됐어도 보인다는 보장이 없다. 자주 쓰는 규칙은 다섯 가지다.

- 한 스레드 안에서는 앞에 적은 코드가 뒤에 적은 코드보다 앞선다.
- `volatile` 변수에 쓴 일은 그 뒤에 같은 변수를 읽는 일보다 앞선다.
- 락을 푼 일은 그 뒤에 같은 락을 얻는 일보다 앞선다.
- `start()`를 부르기 전의 코드는 새 스레드의 코드보다 앞선다.
- 스레드의 모든 코드는 그 스레드를 기다린 `join()`이 끝난 뒤의 코드보다 앞선다.

이 관계는 이어진다. A가 B보다 앞서고 B가 C보다 앞서면 A는 C보다 앞선다. 한 스레드가 금액을 쓴 뒤 `ready`를 켜고, 다른 스레드가 `ready`를 확인한 뒤 금액을 읽는다고 하자.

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

`volatile`은 `ready`에만 붙였지만 B는 그 전에 쓴 금액까지 본다. `ready`가 일반 변수라면 `true`를 읽고도 금액은 0으로 보일 수 있다.

## 가시성과 원자성의 차이

여러 단계가 중간에 다른 스레드의 영향을 받지 않고 하나처럼 실행되는 성질을 **원자성**이라고 한다. 가시성과는 다른 보장이다.

| 도구 | 가시성 | 원자성이 지켜지는 범위 |
|---|---|---|
| `volatile` | 있음 | 읽기 한 번, 쓰기 한 번 |
| `AtomicInteger` | 있음 | 변수 하나의 계산 |
| `synchronized` | 있음 | 락으로 감싼 구간 전체 |

종료 신호처럼 한 스레드가 쓰고 나머지가 읽기만 하면 `volatile`로 충분하다. 읽은 값으로 새 값을 계산하면 아래의 두 가지가 필요하다. `synchronized`의 동작과 대기 비용은 [동기화와 교착 상태](../02-운영체제와-동시성/C08-동기화와-교착-상태.md)에서 다룬다.

## volatile을 붙여도 왜 카운트가 틀릴까?

`count++`는 읽고, 더하고, 쓰는 세 단계다. `volatile`은 읽을 때 최신 값을 보게 하지만, 두 스레드가 같은 5를 읽고 둘 다 6을 쓰는 일은 막지 못한다. 스레드 8개가 10만 번씩 늘리면 800,000이 되어야 한다.

| 방법 | 결과 |
|---|---|
| `int` | 652,236 |
| `volatile int` | 467,058 |
| `synchronized` | 800,000 |
| `AtomicInteger` | 800,000 |

틀린 값은 실행할 때마다 달라진다(로컬 측정, JDK 21). `synchronized`는 다른 스레드를 기다리게 한다. `AtomicInteger`는 기다리게 하지 않고 **CAS**(Compare-And-Set)를 쓴다. ‘아직 5라면 6으로 바꾼다’를 CPU 명령 하나로 실행하고, 그 사이 값이 바뀌었으면 실패를 알려 준다.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 240, "padding": 8, "nodeSpacing": 24, "rankSpacing": 36}}}%%
flowchart TD
    R["현재 값 5를 읽음"] --> C["아직 5라면 6으로 바꾸기"]
    C -->|"성공"| D["증가 완료"]
    C -->|"실패 · 이미 6"| R2["6을 다시 읽음"]
    R2 --> C2["아직 6이라면 7로 바꾸기"]
```

여러 스레드가 같은 변수에 몰리면 실패하고 다시 시도하는 횟수가 늘어난다. 이때 `LongAdder`를 쓴다. 값을 여러 칸에 나누어 더하고 합계를 물을 때 모두 합한다. 스레드 6개로 3,000만 번을 더하니 `AtomicLong`은 562ms, `LongAdder`는 63ms가 걸렸다. 합하는 동안에도 다른 스레드가 더할 수 있으므로 방문 수 같은 통계에 쓴다.

## 함께 맞아야 하는 값이 둘일 때

주문 수와 합계 금액을 `AtomicInteger`와 `AtomicLong`으로 각각 관리한다고 하자. 변수 하나하나는 정확하지만, 주문 수를 늘리고 합계를 더하기 전에 다른 스레드가 읽으면 둘이 맞지 않는다. 한 스레드가 계속 늘리는 동안 500만 번 읽었더니 65만 번은 두 값이 맞지 않았다.

이때는 두 변경과 읽기를 같은 락으로 묶는다. 또는 두 값을 불변 객체 하나에 담고 `AtomicReference`로 객체를 통째로 바꾼다. 읽는 쪽은 바뀌기 전이나 바뀐 뒤의 객체만 보게 된다.

## ConcurrentHashMap이 안전한 범위

`HashMap`을 여러 스레드가 함께 바꾸면 항목이 사라질 수 있다. `ConcurrentHashMap`은 전체가 아니라 버킷마다 따로 보호한다. 빈 버킷에는 CAS로 넣고, 이미 항목이 있는 버킷은 그 버킷만 잠근다. 다른 버킷에 쓰는 스레드는 기다리지 않는다. 읽기는 락을 얻지 않는다.

안전한 것은 메서드 하나까지다. `get()`으로 확인하고 `put()`으로 넣으면 두 호출 사이에 다른 스레드가 바꿀 수 있다. 상품별 조회 수를 이 방식으로 세었더니 800,000이 221,201로 줄었다. 확인과 변경을 한 번에 하는 메서드를 쓴다.

```java
// 있으면 1을 더하고 없으면 1을 넣는다
counts.merge(productId, 1, Integer::sum);

// 없을 때만 만들고, 한 번만 만든다
cache.computeIfAbsent(id, this::load);
```

## 객체를 한 번만 만드는 방법

처음 쓸 때 설정 객체를 만드는 코드가 있다고 하자. `null`인지 확인하고 만들기만 하면 스레드 8개가 동시에 들어왔을 때 객체가 8개 만들어졌다. 메서드 전체를 `synchronized`로 묶으면 한 번 만든 뒤에도 매번 락을 얻는다. 락을 얻기 전과 얻은 뒤에 두 번 확인하면 처음에만 락을 얻는다.

```java
private static volatile Config config;

static Config get() {
    Config c = config;
    if (c == null) {
        synchronized (Config.class) {
            c = config;
            if (c == null) {
                config = c = new Config();
            }
        }
    }
    return c;
}
```

여기서 `volatile`을 빼면 안 된다. 락 밖에서 읽는 스레드는 락을 푼 스레드와 happens-before 관계가 없다. 그래서 `null`이 아닌 것을 보고도 생성자가 채운 필드는 기본값으로 볼 수 있다.

더 간단한 방법은 `static final` 필드로 두는 것이다. JVM이 클래스를 한 번만 초기화한다고 보장한다. Spring을 쓰면 컨테이너가 객체를 하나만 만들어 주므로 직접 작성할 일은 드물다.

**핵심** · 최신 값이 보인다고 해서 계산까지 안전한 것은 아니다. 읽은 값으로 새 값을 만들 때는 원자적 연산이나 같은 락으로 묶는다.

## 면접 꼬리 질문

**volatile List에 원소를 추가하면 다른 스레드에 보일까?**

보장되지 않는다. `volatile`은 변수가 어떤 목록을 가리키는지에만 적용되고, 목록 안의 변경에는 적용되지 않는다. 새 목록을 만들어 변수에 통째로 넣으면 보인다. 읽기가 많고 변경이 드문 설정 값에 이 방법을 쓴다. 자주 추가하면 `CopyOnWriteArrayList`보다 큐나 `ConcurrentHashMap`이 낫다.

**CAS의 ABA 문제는 무엇일까?**

값이 A에서 B로 바뀌었다가 다시 A가 되면, CAS는 바뀐 적이 없다고 판단하고 성공한다. 숫자를 늘리는 작업에서는 문제가 없다. 연결 리스트처럼 노드를 재사용하는 구조에서는 이미 빠진 노드에 연결될 수 있다. 바뀔 때마다 커지는 번호를 함께 비교하는 `AtomicStampedReference`로 막는다.

**불변 객체는 왜 동기화 없이 공유할 수 있을까?**

만든 뒤에 바뀌지 않으므로 중간 상태가 없다. 또 메모리 모델은 `final` 필드를 따로 보장한다. 생성자가 끝난 객체를 얻은 스레드는 `final` 필드에 저장된 값을 제대로 본다. 단, 생성자 안에서 `this`를 다른 스레드에 넘기면 이 보장이 깨진다.

**서버가 두 대여도 AtomicInteger로 재고를 관리할 수 있을까?**

할 수 없다. 여기서 다룬 도구는 모두 JVM 하나 안에서만 동작한다. 서버마다 값이 따로 있으므로 두 서버가 함께 쓰는 저장소에서 지켜야 한다. 방법은 [데이터베이스 락과 동시 갱신](../04-데이터베이스/C18-데이터베이스-락과-동시-갱신.md)에서 다룬다.

**외부 API 세 곳을 동시에 호출하려면 무엇을 쓸까?**

`CompletableFuture`를 쓴다. 100ms 걸리는 호출 세 개를 차례로 부르면 322ms, 동시에 부르고 결과를 합치면 109ms였다. 이때 실행할 스레드 풀을 직접 지정한다. 지정하지 않으면 JVM 전체가 함께 쓰는 공용 풀에서 실행되어, 느린 호출이 다른 작업까지 늦춘다. 호출마다 타임아웃도 정한다.

근거: [Java 언어 명세 17.4 · Memory Model](https://docs.oracle.com/javase/specs/jls/se21/html/jls-17.html#jls-17.4), [Java 21 · java.util.concurrent.atomic](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/atomic/package-summary.html), [Java 21 · ConcurrentHashMap](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ConcurrentHashMap.html)
