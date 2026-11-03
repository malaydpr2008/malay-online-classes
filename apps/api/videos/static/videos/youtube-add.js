/* "Add YouTube video" admin page (slice 004, research R13): reads the video's duration (and title)
 * through the YouTube IFrame API so editors don't type them; they still can when it fails.
 * Template: videos/admin/youtube.html. Staff-only page: loading YouTube here is fine. */
(function () {
  "use strict";
  var form = document.getElementById("youtube-form");
  if (!form) return;
  var url = form.querySelector('[name="url"]');
  var title = form.querySelector('[name="title"]');
  var duration = form.querySelector('[name="duration_seconds"]');
  var probe = document.getElementById("youtube-probe");
  var host = document.getElementById("youtube-probe-player");
  var player = null;
  var apiReady = null;

  function videoId(link) {
    try {
      var parsed = new URL(link.trim());
      var hostName = parsed.hostname.replace(/^(www\.|m\.)/, "");
      var candidate = "";
      if (hostName === "youtu.be") candidate = parsed.pathname.split("/")[1] || "";
      else if (hostName === "youtube.com" || hostName === "youtube-nocookie.com") {
        if (parsed.pathname === "/watch") candidate = parsed.searchParams.get("v") || "";
        else if (/^\/(embed|shorts|live)\//.test(parsed.pathname)) candidate = parsed.pathname.split("/")[2] || "";
      }
      return /^[A-Za-z0-9_-]{11}$/.test(candidate) ? candidate : null;
    } catch (e) {
      return null;
    }
  }

  function loadApi() {
    if (window.YT && window.YT.Player) return Promise.resolve(window.YT);
    if (apiReady) return apiReady;
    apiReady = new Promise(function (resolve, reject) {
      var previous = window.onYouTubeIframeAPIReady;
      window.onYouTubeIframeAPIReady = function () {
        if (previous) previous();
        resolve(window.YT);
      };
      var script = document.createElement("script");
      script.src = "https://www.youtube.com/iframe_api";
      script.onerror = function () {
        apiReady = null;
        reject(new Error("blocked"));
      };
      document.head.appendChild(script);
    });
    return apiReady;
  }

  function read() {
    var id = videoId(url.value);
    if (!id) return;
    probe.textContent = "Reading the video’s length…";
    loadApi()
      .then(function (YT) {
        if (player) player.destroy();
        var mount = document.createElement("div");
        host.innerHTML = "";
        host.appendChild(mount);
        player = new YT.Player(mount, {
          host: "https://www.youtube-nocookie.com",
          videoId: id,
          width: 320,
          height: 180,
          playerVars: { autoplay: 0, controls: 0 },
          events: {
            onReady: function () {
              var seconds = Math.round(player.getDuration());
              var data = player.getVideoData ? player.getVideoData() : {};
              if (seconds > 0 && !duration.value) duration.value = String(seconds);
              if (data && data.title && !title.value) title.value = data.title.slice(0, 200);
              probe.textContent = seconds > 0 ? "Length found: " + seconds + " seconds." : "Type the length in seconds.";
            },
            onError: function () {
              probe.textContent = "This video can’t be read (private or removed?). Check the link.";
            },
          },
        });
      })
      .catch(function () {
        probe.textContent = "YouTube could not be reached: type the length in seconds.";
      });
  }

  url.addEventListener("change", read);
  if (url.value) read();
})();
