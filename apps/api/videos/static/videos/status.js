/* Live status of a video asset in the admin (slice 004, research R4): polls every 3 s while the
 * video is uploaded/processing; Retry calls the API. Template: videos/admin/status_panel.html. */
(function () {
  "use strict";
  var panel = document.querySelector(".video-status[data-status-url]");
  if (!panel || !panel.dataset.statusUrl || panel.dataset.bound) return;
  panel.dataset.bound = "1";

  var field = function (name) {
    return panel.querySelector('[data-field="' + name + '"]');
  };
  var labels = { uploaded: "Uploaded", processing: "Processing", ready: "Ready", failed: "Failed" };
  var retry = panel.querySelector('[data-action="retry"]');
  var timer = null;

  function csrfToken() {
    var match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "";
  }

  function render(data) {
    var busy = data.status === "uploaded" || data.status === "processing";
    field("status").textContent = labels[data.status] || data.status;
    field("progress").hidden = data.status !== "processing";
    field("progress").textContent = " · " + data.progress + " %";
    field("bar").hidden = data.status !== "processing";
    field("bar").value = data.progress;
    field("error").hidden = !data.error;
    field("error").textContent = data.error || "";
    field("duplicate").hidden = !data.duplicate_of;
    if (retry) {
      retry.hidden = busy;
      retry.textContent = data.status === "failed" ? "Retry" : "Process again";
    }
    return busy;
  }

  function poll() {
    fetch(panel.dataset.statusUrl, { credentials: "same-origin" })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (data) {
        if (!data) return;
        var wasBusy = timer !== null;
        if (render(data)) {
          timer = window.setTimeout(poll, 3000);
        } else if (wasBusy) {
          timer = null;
          window.location.reload(); // show the new poster, duration and qualities
        }
      });
  }

  if (retry) {
    retry.addEventListener("click", function () {
      retry.disabled = true;
      fetch(panel.dataset.retryUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: { "X-CSRFToken": csrfToken() },
      })
        .then(function (response) {
          return response.json();
        })
        .then(function (data) {
          retry.disabled = false;
          if (data.status) {
            render(data);
            timer = window.setTimeout(poll, 1000);
          } else {
            field("error").hidden = false;
            field("error").textContent = data.detail || "Could not restart processing.";
          }
        });
    });
  }

  poll();
})();
