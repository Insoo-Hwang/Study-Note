# IoC와 DI, 빈의 생명주기

**IoC**(Inversion of Control, 제어의 역전)는 객체를 만들고 연결하는 일을 내 코드가 아니라 바깥의 컨테이너가 맡는 구조다. **DI**(Dependency Injection, 의존성 주입)는 이 구조를 실현하는 방법으로, 필요한 객체를 스스로 만들지 않고 밖에서 받는다.

주문 서비스를 직접 만든다고 하자.

```java
var repository =
    new OrderRepository(dataSource);
var service =
    new OrderService(repository, gateway);
```

객체가 두세 개면 이대로 충분하다. 100개가 넘으면 무엇을 먼저 만들지, 어떤 객체를 함께 쓸지, 종료할 때 무엇부터 닫을지를 모두 직접 맞춰야 한다. 저장소의 생성자에 매개변수가 하나 늘면 만드는 곳을 전부 찾아 고친다. Spring은 이 일을 컨테이너에 맡긴다.

## 컨테이너가 빈을 준비하는 순서

Spring의 컨테이너는 `ApplicationContext`다. 빈을 만들고 찾는 기본 기능을 정한 `BeanFactory`에 이벤트 발행이나 설정 읽기를 더한 인터페이스다.

컨테이너가 만들어 관리하는 객체를 **빈**이라고 한다. 빈을 만들고 사용하고 정리하기까지의 단계를 **빈의 생명주기**라고 한다.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 240, "padding": 8, "nodeSpacing": 24, "rankSpacing": 36}}}%%
flowchart TD
    A["만들 빈의 목록 작성"] --> B["생성자 호출과 의존성 주입"]
    B --> C["초기화 · @PostConstruct"]
    C --> D["필요하면 프록시로 교체"]
    D --> E["요청 처리"]
    E --> F["정리 · @PreDestroy"]
```

컨테이너는 바로 객체를 만들지 않는다. `@Component`나 `@Service`가 붙은 클래스와 `@Bean` 메서드를 먼저 읽어 목록을 작성한다. 목록의 한 항목에는 클래스, 필요한 의존성, 몇 개를 만들지가 들어 있고 이를 **빈 정의**라고 한다.

애너테이션은 표시일 뿐이고 스스로 하는 일은 없다. Spring이 클래스 파일에서 이 표시를 찾고, 실행 중에 클래스의 정보를 읽어 생성자를 부르는 **리플렉션**으로 객체를 만든다.

그다음 생성자의 매개변수를 보고 필요한 빈부터 만든다. 주문 서비스의 생성자가 저장소를 요구하면 저장소가 먼저다. 종료할 때는 순서가 반대다. 주문 서비스가 정리를 마칠 때까지 저장소를 쓸 수 있어야 하기 때문이다.

초기화가 끝나면 **빈 후처리기**가 완성된 객체를 한 번 더 살핀다. `@Transactional`이 붙은 클래스라면 원본을 감싼 [프록시](C25-프록시와-선언적-트랜잭션.md)로 바꿔 등록한다. 그래서 `@PostConstruct` 메서드에서는 트랜잭션이 시작되지 않는다. 그 시점에는 프록시가 아직 없다.

직접 `new`로 만든 객체도 이 과정을 거치지 않으므로 `@Transactional`이 동작하지 않는다.

직접 작성한 클래스는 `@Component`로 등록한다. 커넥션 풀처럼 외부 라이브러리의 클래스이거나 만들 때 설정이 필요하면 `@Bean` 메서드에서 객체를 만들어 반환한다.

`@Controller`, `@Service`, `@Repository`도 `@Component`의 한 종류라서 빈으로 등록되는 방식은 같다. 이름으로 역할을 구분하고, `@Repository`가 붙은 클래스에서는 데이터베이스 예외를 Spring의 예외로 바꿔 준다.

## 생성자 주입을 쓰는 이유

필요한 객체를 생성자로 받는 방식을 **생성자 주입**이라고 한다. 모두 있어야 객체를 만들 수 있으므로, 연결할 수 없는 관계는 애플리케이션을 시작할 때 바로 드러난다.

- **구현이 없을 때**: 넣어 줄 빈을 찾지 못해 시작하지 못한다.
- **같은 타입이 둘일 때**: 고를 기준이 없어 시작하지 못한다. `@Primary`로 기본 구현을 정하거나 `@Qualifier`로 이름을 지정한다.
- **서로를 요구할 때**: A에는 B가, B에는 A가 먼저 필요해 어느 쪽도 만들 수 없다. 이런 관계를 **순환 참조**라고 한다.

요청을 받은 뒤에 오류가 나는 것보다 배포할 때 실패하는 편이 낫다. 필드를 `final`로 선언할 수 있어 의존성이 나중에 바뀌지 않고, 테스트에서는 Spring 없이 `new`로 만들어 가짜 객체를 넣을 수 있다. `@Autowired`를 필드에 붙이는 방식에는 이런 장점이 없다.

## 싱글턴과 프로토타입

빈을 몇 개 만들고 언제까지 쓸지를 **스코프**라고 한다. 기본값은 **싱글턴**이다. 컨테이너가 객체를 하나만 만들어 두고 어디에 주입하든 같은 것을 준다. 주문 서비스처럼 상태가 없는 객체는 요청마다 새로 만들 이유가 없다.

`prototype` 스코프는 요청할 때마다 새 객체를 만든다. 대신 만들어 준 뒤에는 관리하지 않아 `@PreDestroy`도 실행되지 않는다.

싱글턴 빈에 프로토타입 빈을 주입하면 기대와 다르게 동작한다. 주입은 싱글턴을 만들 때 한 번만 일어나므로 계속 같은 객체를 쓴다. 쓸 때마다 새 객체가 필요하면 `ObjectProvider`를 주입받아 `getObject()`를 부른다.

## @Configuration이 객체를 하나로 유지하는 방법

```java
@Configuration
class AppConfig {
    @Bean
    DataSource dataSource() { ... }

    @Bean
    OrderRepository orders() {
        return new OrderRepository(
            dataSource());
    }

    @Bean
    MemberRepository members() {
        return new MemberRepository(
            dataSource());
    }
}
```

Java 코드로만 보면 `dataSource()`가 세 번 실행되어 커넥션 풀도 세 개가 생겨야 한다. 실행하면 하나만 생긴다. Spring이 설정 클래스를 상속한 클래스를 만들어, 이미 만든 빈이 있으면 메서드를 실행하지 않고 그 빈을 반환하기 때문이다.

`@Configuration` 대신 `@Component`를 붙이면 이 동작이 없어 객체가 세 개 만들어진다. 다른 빈이 필요하면 메서드를 직접 부르지 말고 `orders(DataSource ds)`처럼 매개변수로 받으면 어느 쪽에서도 안전하다.

## Spring Boot의 자동 구성

Spring Boot는 라이브러리를 추가하기만 해도 커넥션 풀이나 내장 톰캣을 빈으로 등록한다. 이 기능을 **자동 구성**이라고 한다. Boot의 라이브러리에는 미리 작성한 설정 클래스의 목록이 있고, 각 설정 클래스에는 적용 조건이 붙어 있다.

- `@ConditionalOnClass`: 특정 클래스가 있을 때만 적용한다. JDBC 라이브러리가 없으면 커넥션 풀도 만들지 않는다.
- `@ConditionalOnMissingBean`: 개발자가 등록한 빈이 없을 때만 적용한다. 내가 `DataSource`를 등록하면 기본 빈은 만들지 않는다.

기대한 빈이 생기지 않으면 애플리케이션을 `--debug` 옵션으로 시작한다. 어떤 설정이 어떤 조건 때문에 적용되거나 제외됐는지 보고서로 출력한다.

## 동시에 들어온 요청이 왜 서로의 값을 덮어쓸까?

주문 서비스 객체는 하나인데 요청은 여러 스레드가 동시에 처리한다. 처리 중인 주문 번호를 필드에 저장하면 모든 스레드가 같은 변수를 쓴다.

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

두 요청을 동시에 실행했더니 둘 다 2를 읽었다. 1번 주문은 저장되지 않고 2번 주문만 두 번 저장된다.

주문 번호를 `save(id)`처럼 매개변수로 전달하면 해결된다. 매개변수와 지역 변수는 스레드마다 따로 있는 [스택](../05-Java와-JVM/C20-JVM-메모리-구조와-GC.md)에 저장되기 때문이다.

주입받은 저장소나 설정값처럼 바뀌지 않는 것은 필드에 두어도 된다. 로그인한 사용자, 임시 목록, 누적 횟수처럼 요청마다 달라지는 값은 두지 않는다. 오늘의 판매 수처럼 모두가 함께 세는 값도 서버마다 따로 쌓이므로 데이터베이스에 저장한다.

**핵심** · 컨테이너는 의존 관계를 보고 객체를 만드는 순서와 정리하는 순서를 정한다. 싱글턴 빈은 모든 요청이 함께 쓰므로 요청마다 다른 값은 필드에 두지 않는다.

## 면접 꼬리 질문

**단위 테스트와 통합 테스트는 어떻게 나눌까?**

단위 테스트는 Spring 없이 `new`로 객체를 만들고, 의존성은 Mockito 같은 도구로 만든 [대역](../05-Java와-JVM/C22-객체지향-설계와-인터페이스.md)으로 바꾼다. 빨라서 업무 규칙을 경우별로 확인하기 좋다. 대신 SQL이나 설정의 오류는 찾지 못한다.

통합 테스트는 `@SpringBootTest`로 컨테이너를 실행해 데이터베이스까지 함께 확인한다. Testcontainers는 테스트하는 동안 운영과 같은 데이터베이스를 Docker로 실행해 주는 라이브러리다. 느리므로 주문이나 결제처럼 중요한 흐름에 쓴다.

두 테스트는 코드를 합칠 때마다 자동으로 실행한다. 이를 **CI**(Continuous Integration, 지속적 통합)라고 한다. 통과한 코드를 언제든 운영에 배포할 수 있게 자동으로 준비하는 것까지 이어지면 **CD**(Continuous Delivery, 지속적 제공)라고 한다.

**개발 환경과 운영 환경의 설정은 어떻게 나눌까?**

공통 값은 `application.yml`에, 운영에서만 다른 값은 `application-prod.yml`에 적는다. 실행할 때 `spring.profiles.active=prod`로 고른다. 같은 값이 여러 곳에 있으면 환경 변수가 설정 파일보다 우선한다. 비밀번호는 코드 저장소에 올리지 않고 환경 변수로 전달한다.

**순환 참조가 생기면 @Lazy로 해결해도 될까?**

시작은 할 수 있다. `@Lazy`를 붙이면 실제 빈 대신 프록시를 먼저 넣고, 처음 쓸 때 빈을 찾는다. 하지만 두 클래스가 서로를 알아야 하는 설계는 그대로다. 둘이 함께 쓰는 기능을 세 번째 클래스로 분리해 의존 방향을 한쪽으로 만드는 것이 먼저다.

**Spring의 싱글턴 빈과 싱글턴 패턴은 어떻게 다를까?**

싱글턴 패턴은 클래스가 스스로 생성자를 숨기고 `static`으로 객체 하나를 제공한다. 다른 구현으로 바꾸거나 테스트하기 어렵다. 싱글턴 빈은 평범한 클래스를 컨테이너가 하나만 만들어 관리하는 것이다. 컨테이너마다 하나이므로 서버가 두 대면 객체도 두 개다.

**배포하려고 서버를 종료하면 처리 중이던 요청은 어떻게 될까?**

바로 종료하면 실패한다. Spring Boot는 종료 신호를 받으면 새 요청을 받지 않고, 처리 중인 요청을 정해진 시간까지 기다린 뒤 빈을 정리한다. 이를 우아한 종료(graceful shutdown)라고 한다. 기다리는 시간은 기본 30초이고, 가장 오래 걸리는 요청보다 길어야 한다.

**Spring과 Spring Boot는 무엇이 다를까?**

Spring은 컨테이너, 트랜잭션, MVC 같은 기능을 제공하는 프레임워크다. Spring Boot는 그 위에서 설정을 줄여 준다. 자동 구성, 함께 쓸 라이브러리의 버전을 맞춘 스타터, 내장 톰캣이 대표적이다. 내장 톰캣 덕분에 서버를 따로 설치하지 않고 실행 파일 하나로 배포한다.

근거: [Spring · Container Overview](https://docs.spring.io/spring-framework/reference/core/beans/basics.html), [Spring · Bean Scopes](https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html), [Spring · Classpath Scanning](https://docs.spring.io/spring-framework/reference/core/beans/classpath-scanning.html), [Spring · @Configuration](https://docs.spring.io/spring-framework/reference/core/beans/java/configuration-annotation.html), [Spring Boot · Auto-configuration](https://docs.spring.io/spring-boot/reference/using/auto-configuration.html), [Spring Boot · 외부 설정](https://docs.spring.io/spring-boot/reference/features/external-config.html), [Spring Boot · Testcontainers](https://docs.spring.io/spring-boot/reference/testing/testcontainers.html), [Spring Boot · Graceful Shutdown](https://docs.spring.io/spring-boot/reference/web/graceful-shutdown.html)
