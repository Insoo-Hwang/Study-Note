# 서블릿과 Spring MVC 요청 처리

**서블릿**은 HTTP 요청을 받아 응답을 만드는 Java 객체다. **서블릿 컨테이너**는 연결을 받고 HTTP 메시지를 해석해 알맞은 서블릿을 부르는 프로그램으로, 톰캣이 대표적이다.

컨테이너가 없다면 소켓을 열고, 받은 문자열에서 주소와 헤더를 찾고, 여러 요청을 동시에 처리할 스레드까지 직접 관리해야 한다. 이 일을 컨테이너가 맡으므로 개발자는 요청에 무엇으로 답할지만 작성한다.

## 톰캣이 요청을 스레드에 배정하는 방법

연결마다 스레드를 하나씩 배정하면 아무 요청도 보내지 않는 연결까지 스레드를 차지한다. 톰캣은 연결을 받는 일과 요청을 처리하는 일을 나눈다. 적은 수의 스레드가 모든 연결을 지켜보다가, 요청이 도착한 연결만 작업 스레드에 넘긴다.

| 설정 | 의미 | 기본값 |
|---|---|---|
| `maxThreads` | 동시에 처리하는 요청 수 | 200 |
| `maxConnections` | 유지하는 연결 수 | 8,192 |
| `acceptCount` | 그 밖에 대기하는 연결 수 | 100 |

작업 스레드는 응답을 마칠 때까지 요청 하나만 맡는다. 요청 200개를 동시에 처리하고 있으면 201번째 요청은 연결된 채로 스레드가 비기를 기다린다. 서블릿 객체는 하나뿐이고 여러 스레드가 함께 쓴다.

## 모든 요청을 먼저 받는 DispatcherServlet

주소마다 서블릿을 만들면 값을 변환하고 오류를 처리하는 코드가 서블릿마다 반복된다. Spring MVC에서는 **DispatcherServlet** 하나가 모든 요청을 받고, 실제 처리는 컨트롤러의 메서드에 맡긴다.

```java
@GetMapping("/orders/{id}")
OrderResponse find(@PathVariable long id) {
    return service.find(id);
}
```

`GET /orders/7`이 오면 DispatcherServlet은 다음 순서로 처리한다.

1. **HandlerMapping**이 주소와 HTTP 메서드에 맞는 컨트롤러 메서드를 찾는다. 애플리케이션을 시작할 때 `@GetMapping`을 읽어 만들어 둔 표를 쓴다. 찾은 메서드를 **핸들러**라고 한다.
2. **HandlerAdapter**가 핸들러의 매개변수를 준비한다. 주소의 문자열 `7`을 `long`으로 바꾸고, `@RequestBody`가 있으면 JSON 본문을 객체로 바꾼다. 매개변수의 종류마다 이 일을 맡는 **ArgumentResolver**가 있다. 직접 만들어 등록하면 로그인한 사용자도 매개변수로 받을 수 있다.
3. 메서드를 실행하고, 반환한 객체를 JSON으로 바꿔 응답에 쓴다.

객체를 JSON처럼 전송할 수 있는 형식으로 바꾸는 것을 **직렬화**, 반대를 **역직렬화**라고 한다. 이 일을 하는 부품이 **HttpMessageConverter**다. `@RestController`는 반환한 값을 본문에 쓰고, `@Controller`는 반환한 문자열을 화면 파일의 이름으로 본다.

DispatcherServlet은 핸들러를 직접 부르지 않고 HandlerAdapter에 맡긴다. 컨트롤러를 작성하는 방식이 여러 가지여도 같은 방법으로 처리하기 위해서다.

## 필터, 인터셉터, AOP의 위치

로그인 확인이나 로그처럼 컨트롤러마다 반복되는 일은 공통 위치에 둔다.

```mermaid
%%{init: {"themeVariables": {"signalColor": "#7a8290"}, "sequence": {"width": 88, "actorMargin": 30, "diagramMarginX": 8, "mirrorActors": false, "wrap": true}}}%%
sequenceDiagram
    participant T as 톰캣
    participant D as Spring MVC
    participant C as 컨트롤러
    Note over T: 필터의 앞부분
    T->>D: GET /orders/7
    Note over D: 핸들러 find 찾기
    Note over D: 인터셉터
    D->>C: find(7)
    C-->>D: 주문 객체
    Note over D: JSON으로 변환
    D-->>T: 200 응답
    Note over T: 필터의 뒷부분
```

| 구분 | 필터 | 인터셉터 | AOP |
|---|---|---|---|
| 위치 | DispatcherServlet 바깥 | 컨트롤러 실행 전후 | 빈의 메서드 전후 |
| 알 수 있는 것 | 요청과 응답 | 실행할 메서드 | 인자와 반환값 |
| 알맞은 일 | 인증, 요청 번호 | 메서드별 권한 | 트랜잭션, 시간 측정 |

Spring Security도 필터로 동작한다. 톰캣에는 필터 하나만 등록하고, 그 안에서 인증과 권한을 확인하는 필터 여러 개를 차례로 실행한다. 그래서 인증되지 않은 요청은 컨트롤러에 도착하지 못한다.

## 예외를 응답으로 바꾸는 방법

컨트롤러마다 `try-catch`를 쓰지 않고, `@RestControllerAdvice` 클래스에 예외별 응답을 모은다. DispatcherServlet이 처리하는 동안 난 예외를 이 클래스가 받아 정해 둔 형식의 JSON으로 바꾼다.

- 요청 본문에 `@Valid`를 붙이면 빈 이름이나 음수 수량 같은 잘못된 입력을 컨트롤러가 실행되기 전에 막고 400으로 응답한다.
- 이미 배송된 주문의 취소처럼 현재 상태에서 할 수 없는 요청은 409로 응답한다.
- 예상하지 못한 예외만 500으로 응답하고 원인을 로그에 남긴다.

`Exception` 하나를 받는 메서드만 만들면 숫자 자리에 문자가 들어온 요청까지 500이 된다. 클라이언트의 잘못과 서버의 장애를 구분할 수 없어 알림도 믿을 수 없게 된다.

로그도 **로그 레벨**로 심각한 정도를 구분한다. 바로 확인해야 하는 장애는 `ERROR`, 지금은 처리했지만 늘어나면 문제가 되는 일은 `WARN`, 정상 처리의 기록은 `INFO`로 남긴다. 잘못된 입력까지 `ERROR`로 남기면 알림이 많아져 실제 장애를 놓친다.

필터에서 난 예외는 이 클래스가 받지 못한다. DispatcherServlet 바깥이기 때문이다. 정해 둔 JSON 대신 톰캣의 HTML 오류 페이지가 응답으로 나갔다. 필터의 오류 응답은 필터 안에서 직접 작성한다.

## 요청 한 건이 Spring 컨트롤러까지 어떻게 도착할까?

[도메인의 IP를 찾고](../03-네트워크와-웹/C10-IP와-포트-DNS와-라우팅.md) 연결을 맺은 요청이 톰캣에 도착하면 스레드가 배정된다. 그 스레드가 필터, DispatcherServlet, 인터셉터를 차례로 지나 컨트롤러를 실행한다.

모든 요청이 끝까지 가지는 않는다. 조건을 하나씩 바꿔 보내면서 어디에서 끝나는지 확인했다.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 240, "padding": 8, "nodeSpacing": 24, "rankSpacing": 36}}}%%
flowchart TD
    F["`필터
토큰 확인`"] -->|"토큰 있음"| H["핸들러 찾기"]
    F -->|"토큰 없음"| X["401"]
    H -->|"찾음"| I["`인터셉터
권한 확인`"]
    H -->|"없는 주소"| Y["404"]
    I -->|"true"| C["`컨트롤러 실행
200`"]
    I -->|"false"| Z["403"]
```

세 경우 모두 컨트롤러는 실행되지 않는다. 컨트롤러에 로그가 없다고 해서 요청이 오지 않은 것은 아니다. 응답 코드와 마지막으로 남은 로그를 보면 어느 단계에서 끝났는지 찾을 수 있다.

응답은 반대 순서로 지난다. 인터셉터가 `false`를 반환한 요청도 필터로는 돌아온다. 요청마다 [ThreadLocal](../05-Java와-JVM/C20-JVM-메모리-구조와-GC.md)에 넣은 값을 지우는 코드를 필터의 `finally`에 두는 이유다.

## 스레드를 오래 차지하는 요청

컨트롤러가 외부 API의 응답을 3초 동안 기다리면 작업 스레드도 3초 동안 묶인다. 이런 요청이 200개 모이면 CPU가 한가해도 다른 요청을 처리하지 못한다. 대응은 세 단계로 생각한다.

1. 외부 호출의 타임아웃을 짧게 정해 기다리는 시간을 제한한다.
2. 컨트롤러가 `CompletableFuture`를 반환하게 한다. 톰캣의 스레드는 바로 반환되고, 결과가 준비되면 응답을 보낸다.
3. `spring.threads.virtual.enabled=true`로 요청마다 [가상 스레드](../02-운영체제와-동시성/C06-프로세스와-스레드.md)를 쓴다. 코드를 바꾸지 않고 동시에 기다리는 요청 수를 늘릴 수 있다.

스레드가 늘어도 데이터베이스 커넥션의 수는 그대로다. 막히는 곳이 스레드에서 [커넥션 풀](../07-대규모-처리와-시스템-설계/C28-스레드-풀과-커넥션-풀.md)로 옮겨 갈 수 있다.

**핵심** · 서블릿 컨테이너가 연결과 스레드를 맡고, DispatcherServlet이 요청에 맞는 컨트롤러 메서드를 찾아 실행한다. 필터는 그 바깥, 인터셉터는 안쪽에 있어 예외를 처리하는 범위가 다르다.

## 면접 꼬리 질문

**로그인 확인은 필터와 인터셉터 중 어디에 둘까?**

모든 요청에 적용할 인증은 필터가 알맞다. Spring의 처리가 시작되기 전에 막을 수 있고 Spring Security도 필터를 쓴다. 관리자만 부를 수 있는 메서드처럼 어떤 컨트롤러 메서드인지 알아야 하면 인터셉터나 `@PreAuthorize`를 쓴다.

**여러 요청의 로그가 섞여 있을 때 한 요청의 기록만 어떻게 찾을까?**

필터에서 요청마다 고유한 번호를 만들어 MDC에 넣는다. MDC는 로그 도구가 `ThreadLocal`에 값을 보관하는 기능이고, 로그 형식에 추가하면 모든 줄에 번호가 찍힌다. 다른 서버를 부를 때는 헤더로 전달한다. 응답을 보낸 뒤에는 `finally`에서 지운다.

**@RequestParam, @ModelAttribute, @RequestBody는 어떻게 다를까?**

앞의 둘은 `?page=2`처럼 이름과 값으로 이루어진 데이터를 읽는다. `@RequestParam`은 값 하나를, `@ModelAttribute`는 여러 값을 객체로 받는다. `@RequestBody`는 본문 전체를 HttpMessageConverter로 바꾼다. JSON을 `@ModelAttribute`로 받으면 필드가 비어 있다.

**큰 파일을 올릴 때 서버의 부담을 줄이려면 어떻게 할까?**

파일이 애플리케이션 서버를 거치면 다 올릴 때까지 작업 스레드와 네트워크를 차지한다. 그래서 서버는 권한만 확인하고 몇 분 동안만 유효한 업로드 주소를 만들어 준다. AWS S3에서는 이를 사전 서명 URL이라고 한다. 브라우저는 그 주소로 저장소에 직접 올리고, 서버는 올라온 파일의 종류와 크기를 확인한다.

**Spring MVC 대신 WebFlux를 쓰면 더 빠를까?**

한 요청이 더 빨리 끝나지는 않는다. WebFlux는 적은 스레드로 많은 연결을 동시에 유지하는 데 알맞다. 대신 모든 호출이 기다리지 않는 방식이어야 한다. JDBC처럼 응답까지 스레드를 멈추는 호출이 섞이면 다른 요청까지 늦어진다. 기존 MVC 코드라면 가상 스레드를 먼저 검토한다.

**입력 검증은 컨트롤러와 서비스 중 어디에서 할까?**

형식은 컨트롤러에서, 업무 규칙은 서비스에서 한다. 이름이 비었는지는 요청만 보고 알 수 있으므로 `@Valid`로 확인한다. 재고가 남았는지는 데이터를 조회해야 알 수 있다. 서비스는 배치나 메시지에서도 호출되므로 꼭 지켜야 할 규칙을 컨트롤러에만 두지 않는다.

근거: [Spring MVC · Processing](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-servlet/sequence.html), [Spring MVC · Special Beans](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-servlet/special-bean-types.html), [Spring MVC · Exceptions](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-servlet/exceptionhandlers.html), [Spring Security · Architecture](https://docs.spring.io/spring-security/reference/servlet/architecture.html), [Tomcat 11 · HTTP Connector](https://tomcat.apache.org/tomcat-11.0-doc/config/http.html), [AWS S3 · 사전 서명 URL](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
