/* Resumable video upload (slice 004, research R2). Wagtail admin page: videos/admin/upload.html.
 * ticket (API) → tus upload to tusd in chunks (≤ 50 MB) → wait for the asset → open its edit page.
 * Retries for up to 24 h while the page is open; after a reload, the same file resumes. */
(function () {
  "use strict";
  var root = document.getElementById("video-upload");
  if (!root || !window.tus) return;

  var input = document.getElementById("video-file");
  var box = root.querySelector(".video-upload__progress");
  var bar = box.querySelector("progress");
  var statusLine = root.querySelector(".video-upload__status");
  var errorLine = root.querySelector('[data-testid="upload-error"]');
  var pauseButton = root.querySelector('[data-action="pause"]');
  var resumeButton = root.querySelector('[data-action="resume"]');
  var cancelButton = root.querySelector('[data-action="cancel"]');
  var upload = null;
  var offline = false;
  var samples = [];

  // 0 s, 1 s, 3 s, 5 s, 10 s, 20 s, 30 s, then every minute for 24 hours
  var RETRY_DELAYS = [0, 1000, 3000, 5000, 10000, 20000, 30000].concat(
    Array.from({ length: 24 * 60 }, function () {
      return 60000;
    }),
  );

  function csrfToken() {
    var match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "";
  }

  function size(bytes) {
    var units = ["B", "KB", "MB", "GB"];
    var value = bytes;
    var unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit += 1;
    }
    return value.toFixed(unit ? 1 : 0) + " " + units[unit];
  }

  function clock(seconds) {
    if (!isFinite(seconds) || seconds <= 0) return "";
    var h = Math.floor(seconds / 3600);
    var m = Math.floor((seconds % 3600) / 60);
    var s = Math.floor(seconds % 60);
    return h ? h + " h " + m + " min" : m ? m + " min " + s + " s" : s + " s";
  }

  function showError(message) {
    errorLine.textContent = message;
    errorLine.hidden = false;
  }

  function say(message) {
    statusLine.textContent = message;
  }

  function onProgress(sent, total) {
    var now = Date.now();
    samples.push([now, sent]);
    while (samples.length > 2 && now - samples[0][0] > 15000) samples.shift();
    var first = samples[0];
    var speed = now > first[0] ? ((sent - first[1]) * 1000) / (now - first[0]) : 0;
    var percent = total ? Math.floor((sent / total) * 100) : 0;
    bar.value = percent;
    if (offline) return;
    var eta = speed > 0 ? clock((total - sent) / speed) : "";
    say(
      percent + " % · " + size(sent) + " of " + size(total) +
        (speed > 0 ? " · " + size(speed) + "/s" : "") +
        (eta ? " · about " + eta + " left" : ""),
    );
  }

  function waitForAsset(uploadId) {
    say("Upload complete. Preparing the video…");
    var tries = 0;
    (function poll() {
      fetch(root.dataset.lookupUrl + encodeURIComponent(uploadId) + "/", { credentials: "same-origin" })
        .then(function (response) {
          if (response.ok) return response.json();
          throw new Error(String(response.status));
        })
        .then(function (video) {
          window.location.href = root.dataset.editUrl.replace("/0/", "/" + video.id + "/");
        })
        .catch(function () {
          tries += 1;
          if (tries > 60) return say("Upload complete. Find the video in the library list.");
          window.setTimeout(poll, 1000);
        });
    })();
  }

  function start(file, ticket) {
    box.hidden = false;
    errorLine.hidden = true;
    samples = [];
    upload = new window.tus.Upload(file, {
      endpoint: ticket.endpoint,
      chunkSize: ticket.chunk_size,
      retryDelays: RETRY_DELAYS,
      storeFingerprintForResuming: true,
      removeFingerprintOnSuccess: true,
      metadata: { filename: file.name, filetype: file.type || "", ticket: ticket.ticket },
      onProgress: onProgress,
      onShouldRetry: function (err) {
        var status = err && err.originalResponse ? err.originalResponse.getStatus() : 0;
        // the server refused the upload (ticket, size, type): retrying cannot help
        return !(status === 403 || status === 413 || status === 415);
      },
      onError: function (err) {
        var body = err && err.originalResponse ? err.originalResponse.getBody() : "";
        showError(body || "The upload failed. Choose the file again to resume.");
        say("");
      },
      onSuccess: function () {
        bar.value = 100;
        pauseButton.hidden = true;
        cancelButton.hidden = true;
        waitForAsset(upload.url.split("/").filter(Boolean).pop());
      },
    });
    upload.findPreviousUploads().then(function (previous) {
      if (previous.length) {
        upload.resumeFromPreviousUpload(previous[0]);
        say("Resuming the earlier upload of this file…");
      } else {
        say("Starting…");
      }
      upload.start();
    });
  }

  input.addEventListener("change", function () {
    var file = input.files && input.files[0];
    if (!file) return;
    if (file.size > Number(root.dataset.maxBytes)) {
      showError("This file is larger than the 5 GB upload limit.");
      return;
    }
    fetch(root.dataset.ticketUrl, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
      body: JSON.stringify({ filename: file.name, size: file.size, type: file.type || "" }),
    })
      .then(function (response) {
        return response.json().then(function (body) {
          if (!response.ok) throw new Error(body.detail || "The upload could not start.");
          return body;
        });
      })
      .then(function (ticket) {
        input.disabled = true;
        start(file, ticket);
      })
      .catch(function (err) {
        showError(err.message);
      });
  });

  pauseButton.addEventListener("click", function () {
    if (!upload) return;
    upload.abort();
    pauseButton.hidden = true;
    resumeButton.hidden = false;
    say("Paused at " + bar.value + " %.");
  });
  resumeButton.addEventListener("click", function () {
    if (!upload) return;
    upload.start();
    pauseButton.hidden = false;
    resumeButton.hidden = true;
  });
  cancelButton.addEventListener("click", function () {
    if (!upload) return;
    upload.abort(true);
    box.hidden = true;
    input.disabled = false;
    input.value = "";
  });

  window.addEventListener("offline", function () {
    offline = true;
    say("Connection lost — the upload will continue when it comes back…");
  });
  window.addEventListener("online", function () {
    offline = false;
    say("Connection back — resuming…");
  });
})();
