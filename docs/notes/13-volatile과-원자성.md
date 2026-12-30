# volatile을 붙여도 왜 카운트가 틀릴까?

> `volatile`은 한 스레드가 쓴 값을 다른 스레드가 볼 수 있게 하는 가시성을 보장한다. 하지만 읽고, 더하고, 쓰는 세 단계를 하나로 묶는 원자성은 보장하지 않는다. 두 스레드가 같은 값을 읽으면 증가 한 번이 사라진다.

## 어디서 문제가 생기나

`volatile int count`가 5일 때 두 스레드가 `count++`를 한 번씩 실행한다.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 120, "padding": 8, "nodeSpacing": 24, "rankSpacing": 36}}}%%
flowchart TD
    C["count = 5"] --> A["스레드 A: 5를 읽음"]
    C --> B["스레드 B: 5를 읽음"]
    A --> A1["6을 저장"]
    B --> B1["6을 저장"]
    A1 --> R["기대한 값 7, 실제 값 6"]
    B1 --> R
```

## 무엇을 바꾸면 달라지나

`AtomicInteger`는 읽은 값이 그대로일 때만 저장하고, 바뀌었으면 다시 시도한다. 함께 맞아야 하는 값이 둘 이상이면 같은 락으로 보호한다.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 120, "padding": 8, "nodeSpacing": 24, "rankSpacing": 36}}}%%
flowchart TD
    Q["보호할 값은 몇 개인가?"] -->|"1개: AtomicInteger"| A["스레드 A: 5를 6으로 변경"]
    Q -->|"2개: 같은 락"| L["스레드 A: 주문 수와 합계 변경"]
    A --> B["스레드 B: 5가 아니므로 실패"]
    B --> C["스레드 B: 6을 다시 읽고 7로 변경"]
    L --> M["스레드 B: 락을 획득할 때까지 대기"]
    M --> N["스레드 B: 락을 획득한 뒤 두 값 변경"]
```

스레드 8개가 10만 번씩 늘린 로컬 실험(JDK 21, 1회)에서 `volatile`은 460,229, `AtomicInteger`는 800,000이 나왔다. 락을 쓰면 다른 스레드가 기다리므로 임계 영역은 짧게 유지한다.

## 조건을 바꿔 보면

- **`volatile`만으로 충분한 경우는 언제일까?** 새 값이 이전 값에 의존하지 않을 때다. 한 스레드가 종료 여부를 쓰고 다른 스레드는 읽기만 하는 경우가 그렇다.
- **`ConcurrentHashMap`을 쓰면 `get` 후 `put`도 원자적일까?** 아니다. 두 호출 사이에 다른 스레드가 값을 바꿀 수 있다. 횟수를 더할 때는 `merge`를 한 번 호출한다.

근거: [Java 언어 명세 17.4.5](https://docs.oracle.com/javase/specs/jls/se21/html/jls-17.html#jls-17.4.5), [Java 21 atomic 패키지](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/atomic/package-summary.html)
