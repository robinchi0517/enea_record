// app.py 產生地圖時，會把 __MAP_NAME__ 換成 Folium 實際使用的變數名稱（m.get_name()）。
// 這個檔案本身不會被瀏覽器直接載入，內容會被內嵌進 docs/map.html。
(function () {
  "use strict";

  var mapName = "__MAP_NAME__";

  window.addEventListener("message", function (event) {
    // 只接受同源頁面送來的指令
    if (event.origin !== window.location.origin) return;
    if (!event.data || event.data.type !== "flyTo") return;

    // 直接指定名稱，不再掃描 window 猜哪個物件是地圖
    var map = window[mapName];
    if (!map || typeof map.flyTo !== "function") return;

    map.flyTo([event.data.lat, event.data.lng], event.data.zoom);
  });
})();
