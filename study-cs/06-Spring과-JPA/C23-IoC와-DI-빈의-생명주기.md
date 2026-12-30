# IoC와 DI, 빈의 생명주기

**IoC**(Inversion of Control, 제어의 역전)는 객체를 만들고 연결하는 일을 내 코드가 아니라 바깥의 컨테이너가 맡는 구조다. **DI**(Dependency Injection, 의존성 주입)는 이 구조를 실현하는 방법으로, 필요한 객체를 스스로 만들지 않고 밖에서 받는다.

주문 서비스를 직접 만든다고 하자.

```java
var repository =
    new OrderRepository(dataSource);
var service =
    new OrderService(repository, gateway);
```

객체가 두세 개면 이대로 충분하다. 100개가 넘으면 무엇을 먼저 만들지, 어떤 객체를 함께 쓸지, 종료할 때 무엇부터 닫을지를 모두 손으로 맞춰야 한다. 저장소의 생성자에 매개변수가 하나 늘면 만드는 곳을 전부 찾아 고친다. Spring은 이 일을 컨테이너에 맡긴다.

## 컨테이너가 객체를 만들고 연결하는 순서

Spring의 컨테이너는 `ApplicationContext`이고, 컨테이너가 만들어 관리하는 객체를 **빈**이라고 한다.

컨테이너는 바로 객체를 만들지 않는다. `@Component`나 `@Service`가 붙은 클래스와 `@Bean` 메서드를 먼저 읽어 무엇을 만들지 목록을 작성한다. 그다음 생성자의 매개변수를 보고 필요한 것부터 만들어 넣어 준다.

```java
@Service
class OrderService {
    private final OrderRepository repository;

    OrderService(OrderRepository repository) {
        this.repository = repository;
    }
}
```

```mermaid
%%{init: {"themeVariables": {"signalColor": "#7a8290"}, "sequence": {"width": 88, "actorMargin": 30, "diagramMarginX": 8, "mirrorActors": false, "wrap": true}}}%%
sequenceDiagram
    participant R as 저장소
    participant C as 컨테이너
    participant S as 주문 서비스
    Note over C: 만들 빈의 목록 작성
    C->>R: 생성, 초기화
    C->>S: 저장소를 넣어 생성
    C->>S: 초기화
    Note over R,S: 요청 처리
    C->>S: 정리
    C->>R: 정리
```

주문 서비스의 생성자가 저장소를 요구하므로 저장소가 먼저 만들어진다. 종료할 때는 순서가 반대다. 주문 서비스가 정리를 마칠 때까지 저장소를 쓸 수 있어야 하기 때문이다.

생성이 끝난 뒤의 준비 작업은 `@PostConstruct` 메서드에, 종료하기 전의 정리는 `@PreDestroy` 메서드에 둔다. 이렇게 생성부터 정리까지 거치는 단계를 **빈의 생명주기**라고 한다.

## 생성자로 받으면 시작할 때 드러나는 문제

필요한 객체를 생성자로 받는 방식을 **생성자 주입**이라고 한다. 모두 갖춰야 객체를 만들 수 있으므로, 연결할 수 없는 관계는 애플리케이션을 시작할 때 바로 드러난다.

- **구현이 없을 때**: 넣어 줄 빈을 찾지 못해 시작하지 못한다.
- **같은 타입이 둘일 때**: 고를 기준이 없어 시작하지 못한다. `@Primary`로 기본 구현을 정하거나 `@Qualifier`로 이름을 지정한다.
- **서로를 요구할 때**: A에는 B가, B에는 A가 먼저 필요해 어느 쪽도 만들 수 없다. 이런 **순환 참조**는 둘이 함께 쓰는 일을 다른 클래스로 분리해 끊는다.

요청을 받은 뒤에 오류가 나는 것보다 배포할 때 실패하는 편이 낫다. 필드를 `final`로 둘 수 있어 만든 뒤에 의존성이 바뀌지도 않는다.

## 하나를 함께 쓰는 싱글턴과 매번 만드는 프로토타입

빈을 몇 개 만들고 언제까지 쓸지를 **스코프**라고 한다. 기본값은 **싱글턴**이다. 컨테이너가 객체를 하나만 만들어 두고 어디에 주입하든 같은 것을 준다. 주문 서비스처럼 상태가 없는 객체는 요청마다 새로 만들 이유가 없다.

`prototype` 스코프는 요구할 때마다 새 객체를 만든다. 대신 만들어 준 뒤에는 관리하지 않아 `@PreDestroy`도 실행되지 않는다.

싱글턴은 컨테이너마다 하나라는 뜻이다. 서버가 두 대면 컨테이너도 둘이고, 주문 서비스 객체도 두 개다.

## 동시에 들어온 요청이 왜 서로의 값을 덮어쓸까?

주문 서비스 객체는 하나인데 요청은 여러 스레드가 동시에 처리한다. 처리 중인 주문 번호를 필드에 저장하면 모든 스레드가 같은 칸을 쓴다.

```java
private long currentId; // 모든 요청이 공유

void order(long id) {
    currentId = id;
    validate();
    save(currentId);
}
```

```mermaid
%%{init: {"themeVariables": {"signalColor": "#7a8290"}, "sequence": {"width": 88, "actorMargin": 30, "diagramMarginX": 8, "mirrorActors": false, "wrap": true}}}%%
sequenceDiagram
    participant A as 요청 1
    participant F as 필드 currentId
    participant B as 요청 2
    A->>F: 1 저장
    B->>F: 2 저장
    F-->>A: 2를 읽음
    F-->>B: 2를 읽음
    Note over A,B: 2번 주문을 두 번 저장
```

두 요청을 동시에 실행했더니 둘 다 2를 읽었다. 1번 주문은 사라지고 2번 주문만 두 번 저장된다.

주문 번호를 `save(id)`처럼 매개변수로 넘기면 해결된다. 매개변수와 지역 변수는 스레드마다 따로 있는 [스택](../05-Java와-JVM/C20-JVM-메모리-구조와-GC.md)에 놓이기 때문이다.

`final`로 주입받은 저장소나 설정값처럼 바뀌지 않는 것은 필드에 두어도 된다. 로그인한 사용자, 임시 목록, 누적 횟수처럼 요청마다 달라지는 값은 두지 않는다.

오늘의 판매 수처럼 모두가 함께 세는 값도 필드에 두면 서버마다 따로 쌓인다. 이런 값은 서버들이 공유하는 데이터베이스에 둔다.

**핵심** · 컨테이너는 의존 관계를 보고 객체를 만드는 순서와 정리하는 순서를 정한다. 싱글턴 빈은 모든 요청이 함께 쓰므로 요청마다 다른 값은 필드에 두지 않는다.

**확인 질문** · 빈으로 등록한 클래스를 `new`로 직접 만들어 써도 `@Transactional`이 동작할까? 동작하지 않는다. 트랜잭션은 컨테이너가 객체를 감싸서 더해 주는 기능인데, 직접 만든 객체는 그 과정을 거치지 않는다. 감싸는 방법은 [프록시와 선언적 트랜잭션](C25-프록시와-선언적-트랜잭션.md)에서 다룬다.

근거: [Spring · Container Overview](https://docs.spring.io/spring-framework/reference/core/beans/basics.html), [Spring · Dependency Injection](https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-collaborators.html), [Spring · Bean Scopes](https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html), [Spring · Lifecycle Callbacks](https://docs.spring.io/spring-framework/reference/core/beans/factory-nature.html)
