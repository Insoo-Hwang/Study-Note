/*
 * 그림 모양
 *
 * 테마는 Mermaid를 필요할 때 내려받아 자기 CSS로 그린다. 그 CSS 뒤에 아래 규칙을 덧붙여
 * 모서리를 둥글게 하고 테두리 없이 옅은 색으로 채운다. 색은 note.css의 --md-mermaid-* 변수가 정한다.
 */
(function () {
  "use strict";

  var CSS =
    ".node rect,.node polygon{rx:10px;ry:10px}" +
    ".flowchart-link{stroke-width:1.4px}" +
    "rect.actor{rx:10px;ry:10px}" +
    "text.actor>tspan{font-weight:600}" +
    ".actor-line{stroke:var(--md-mermaid-sequence-actor-line-color);stroke-width:1.2px;stroke-dasharray:3 4}" +
    ".messageLine0,.messageLine1{stroke-width:1.4px}" +
    "rect.note{rx:8px;ry:8px;stroke-width:0}";
  var FONT = '16px "Pretendard Variable"';
  var mermaid;

  Object.defineProperty(window, "mermaid", {
    configurable: true,
    get: function () { return mermaid; },
    set: function (loaded) {
      var initialize = loaded.initialize, render = loaded.render;
      loaded.initialize = function (config) {
        return initialize(Object.assign({}, config, { themeCSS: (config.themeCSS || "") + CSS }));
      };
      // 글꼴이 늦게 도착하면 글자 너비를 잘못 재므로 그림에 쓰는 글자를 먼저 받는다
      loaded.render = function (id, text, el) {
        var font = document.fonts ? document.fonts.load(FONT, text) : Promise.resolve();
        var limit = new Promise(function (done) { setTimeout(done, 2000); });
        return Promise.race([font, limit]).catch(function () {}).then(function () {
          return render(id, text, el);
        });
      };
      mermaid = loaded;
    }
  });
})();
