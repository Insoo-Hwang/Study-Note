/*
 * 목차의 체크 표시를 저장한다.
 *
 * 책갈피와 같이 브라우저의 localStorage에 저장하므로,
 * 기기나 브라우저가 바뀌면 체크 표시가 이어지지 않는다.
 */
(function () {
  "use strict";

  var KEY = "study-note:checked";

  function load() {
    try {
      return JSON.parse(localStorage.getItem(KEY)) || {};
    } catch (e) {
      return {};
    }
  }

  function save(checked) {
    try {
      localStorage.setItem(KEY, JSON.stringify(checked));
    } catch (e) {
      /* 저장할 수 없으면 지금 화면에만 표시된다 */
    }
  }

  // 노트의 주소로 구분하므로 목차의 순서가 바뀌어도 같은 노트에 표시된다.
  function noteOf(box) {
    var link = box.closest("li").querySelector("a[href]");
    return link ? link.pathname : "";
  }

  function onDocument() {
    var checked = load();
    document.querySelectorAll(".task-list-item input[type=checkbox]").forEach(function (box) {
      var note = noteOf(box);
      if (!note) return;
      box.checked = checked[note] === true;
      box.addEventListener("change", function () {
        var latest = load();
        if (box.checked) latest[note] = true;
        else delete latest[note];
        save(latest);
      });
    });
  }

  // navigation.instant로 문서가 바뀔 때마다 다시 연결한다.
  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(onDocument);
  } else if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", onDocument);
  } else {
    onDocument();
  }
})();
