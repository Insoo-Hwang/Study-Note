# 서블릿과 Spring MVC 요청 처리

**서블릿**은 HTTP 요청을 받아 응답을 만드는 Java 객체다. **서블릿 컨테이너**는 연결을 받고 HTTP 메시지를 해석해 알맞은 서블릿을 부르는 프로그램으로, 톰캣이 대표적이다.

컨테이너가 없다면 소켓을 열고, 받은 글자에서 주소와 헤더를 찾고, 여러 요청을 동시에 처리할 스레드까지 직접 관리해야 한다. 이 일을 컨테이너가 맡으므로 개발자는 요청에 무엇으로 답할지만 작성한다.

톰캣은 요청마다 스레드 풀에서 스레드 하나를 배정한다. 최대 개수의 기본값은 200개다. 서블릿 객체는 하나뿐이고 여러 스레드가 함께 쓴다.

## 모든 요청을 먼저 받는 DispatcherServlet

주소마다 서블릿을 만들면 값을 변환하고 오류를 처리하는 코드가 서블릿마다 반복된다. Spring MVC에서는 **DispatcherServlet** 하나가 모든 요청을 받고, 실제 처리는 컨트롤러의 메서드에 맡긴다.

```java
@GetMapping("/orders/{id}")
OrderResponse find(@PathVariable long id) {
    return service.find(id);
}
```

`GET /orders/7`이 오면 DispatcherServlet은 이렇게 처리한다.

1. 주소와 HTTP 메서드에 맞는 컨트롤러 메서드를 찾는다. 찾아낸 메서드를 **핸들러**라고 한다.
2. 주소의 글자 `7`을 `long` 값으로 바꿔 매개변수에 넣는다. 요청 본문이 JSON이면 객체로 바꾼다.
3. 메서드를 실행하고, 돌려받은 객체를 JSON으로 바꿔 응답에 쓴다.

이 가운데 내가 작성한 코드는 세 번째 단계의 메서드뿐이다.

## 필터와 인터셉터가 끼어드는 자리

로그인 확인이나 로그처럼 컨트롤러마다 반복되는 일은 앞뒤에 끼워 넣는다. 넣을 수 있는 자리가 두 곳 있다.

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

**필터**는 서블릿 규격의 기능으로 DispatcherServlet 바깥에서 실행된다. **인터셉터**는 Spring MVC의 기능으로, 핸들러를 찾은 뒤 실행하기 직전에 끼어든다.

자리가 다르니 아는 것도 다르다. 필터는 어떤 컨트롤러가 처리할지 모르고, 인터셉터는 안다. 모든 요청에 적용할 로그인 확인은 필터에, 관리자용 메서드인지 보고 막는 일은 인터셉터에 둔다.

예외를 처리하는 범위도 갈린다. `@RestControllerAdvice`는 DispatcherServlet이 처리하는 동안 난 예외만 응답으로 바꾼다. 필터에서 예외를 던지면 정해 둔 JSON 오류 응답 대신 톰캣의 HTML 오류 페이지가 나갔다.

Spring Boot는 이런 오류를 `/error`로 다시 보내 기본 오류 응답을 만든다. 이때도 우리가 정한 형식은 아니므로, 필터의 오류 응답은 필터 안에서 직접 쓴다.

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

세 경우 모두 컨트롤러는 실행되지 않는다. 그러니 컨트롤러에 로그가 없다고 해서 요청이 오지 않은 것은 아니다. 응답 코드와 마지막으로 남은 로그를 보면 어느 단계에서 끝났는지 좁힐 수 있다.

응답은 왔던 길을 거꾸로 지난다. 인터셉터가 `false`를 돌려준 요청은 그 인터셉터의 `afterCompletion`을 지나지 않았지만, 필터로는 되돌아왔다. 요청마다 [`ThreadLocal`을 지우는 코드](../05-Java와-JVM/C20-JVM-메모리-구조와-GC.md)를 필터의 `finally`에 두는 이유다.

**핵심** · 서블릿 컨테이너가 연결과 스레드를 맡고, DispatcherServlet이 요청에 맞는 컨트롤러 메서드를 찾아 부른다. 필터는 그 바깥, 인터셉터는 안쪽에 있어 아는 것과 예외 처리 범위가 다르다.

**확인 질문** · 컨트롤러가 외부 API의 응답을 3초 동안 기다리면 스레드는 무엇을 할까? 응답을 마칠 때까지 그 요청에 묶여 기다린다. 스레드 200개가 모두 이렇게 되면 CPU가 한가해도 새 요청을 처리하지 못한다. [스레드 풀과 커넥션 풀](../07-대규모-처리와-시스템-설계/C28-스레드-풀과-커넥션-풀.md)에서 이어진다.

근거: [Spring MVC · Processing](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-servlet/sequence.html), [Spring MVC · Interception](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-servlet/handlermapping-interceptor.html), [Spring MVC · Exceptions](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-servlet/exceptionhandlers.html), [Spring Boot · Error Handling](https://docs.spring.io/spring-boot/reference/web/servlet.html), [Jakarta Servlet 6.1](https://jakarta.ee/specifications/servlet/6.1/jakarta-servlet-spec-6.1), [Tomcat 11 · HTTP Connector](https://tomcat.apache.org/tomcat-11.0-doc/config/http.html)
