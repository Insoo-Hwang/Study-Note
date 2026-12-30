# 요청이 끝났는데 왜 JVM 메모리가 줄지 않을까?

> 요청이 끝나도 다른 곳에서 객체를 참조하면 GC가 회수하지 못한다. 객체를 회수했더라도 JVM이 확보한 힙을 운영체제에 돌려주지 않고 유지할 수 있다. 프로세스 메모리만 보지 말고 GC 직후의 사용 힙을 확인한다.

## 어디서 문제가 생기나

GC는 실행 중인 스레드나 static 필드에서 참조를 따라가 닿을 수 없는 객체를 회수한다. 주문 요청이 끝난 뒤의 참조는 다음과 같다.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 120, "padding": 8, "nodeSpacing": 24, "rankSpacing": 36}}}%%
flowchart LR
    A["지역 변수가 참조하던 주문"] --> A1["참조가 사라져 회수할 수 있음"]
    B["static Map이 참조하는 주문"] --> B1["참조가 남아 회수할 수 없음"]
    C["ThreadLocal이 참조하는 사용자"] --> B1
```

`ThreadLocal`은 스레드 풀의 스레드가 종료되지 않아 남는다. `finally`에서 `remove()`를 호출하고, static 캐시에는 최대 개수와 만료 시간을 설정한다.

## 무엇을 바꾸면 달라지나

같은 부하에서 GC 직후의 사용 힙을 비교한다. 아래 수치는 가정한 값이다.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 120, "padding": 8, "nodeSpacing": 24, "rankSpacing": 36}}}%%
flowchart TD
    G["1번째 GC 직후 200MB"] --> S["50번째 GC 직후 205MB"]
    G --> L["50번째 GC 직후 440MB"]
    S --> S1["안정: 확보한 힙이 유지되는 상태"]
    L --> L1["증가: 메모리 누수 의심"]
    L1 --> L2["힙 덤프에서 참조 경로 확인"]
```

## 조건을 바꿔 보면

- **힙을 두 배로 늘리면 해결될까?** 누수라면 `OutOfMemoryError`가 발생하는 시점만 늦춰진다. GC 직후 사용량은 안정적인데 GC가 잦다면 효과가 있다.
- **컨테이너 메모리는 가득 찼는데 사용 힙은 작다면 무엇을 확인할까?** 메타스페이스, 스레드 스택, 다이렉트 버퍼처럼 힙 밖에서 사용하는 메모리를 확인한다.

근거: [Java 21 MemoryUsage](https://docs.oracle.com/en/java/javase/21/docs/api/java.management/java/lang/management/MemoryUsage.html), [Oracle 메모리 누수 진단](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html)
