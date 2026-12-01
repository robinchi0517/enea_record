// app.py 產生地圖時，會把 __MAP_NAME__ 換成 Folium 實際使用的變數名稱（m.get_name()）。
// 這個檔案本身不會被瀏覽器直接載入，內容會被內嵌進 docs/map.html。
(function () {
  "use strict";

  var mapName = "__MAP_NAME__";
  var map = window[mapName];

  window.addEventListener("message", function (event) {
    // 只接受同源頁面送來的指令
    if (event.origin !== window.location.origin) return;
    if (!event.data || event.data.type !== "flyTo") return;
    if (!map || typeof map.flyTo !== "function") return;

    map.flyTo([event.data.lat, event.data.lng], event.data.zoom);
  });

  if (!map || typeof map.on !== "function") return;

  // 點一下節點就開文章：彈窗只是短暫的視覺回饋
  map.on("popupopen", function (event) {
    var popup = event.popup;
    var element = popup.getElement();
    var card = element && element.querySelector("[data-id]");
    if (!card) return;

    var id = card.getAttribute("data-id");
    if (!id) return;

    // 單獨開啟 map.html 時沒有母頁面，不需要通知
    if (window.parent !== window) {
      window.parent.postMessage(
        { type: "openMemory", id: id },
        window.location.origin
      );
    }

    // 不讓彈窗一直擋在地圖上（手機上地圖只有 33% 高）
    window.setTimeout(function () {
      map.closePopup(popup);
    }, 900);
  });
})();
