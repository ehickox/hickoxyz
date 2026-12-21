/**
 * /consulting: analytics events and the email-based engagement inquiry.
 * Events carry only the event name, offering id and page location; never
 * form contents or personal details. Preview mode, and pages rendered with
 * data-consulting-analytics="off", send no events.
 */
(function () {
  var root = document.querySelector("[data-consulting-mode]");
  if (!root) return;
  var mode = root.getAttribute("data-consulting-mode");
  var analyticsOn = root.getAttribute("data-consulting-analytics") === "on";
  var utm = utmParams();
  var inquiryStarted = false;

  function track(name, params) {
    if (!analyticsOn || mode === "preview" || typeof window.gtag !== "function") {
      return;
    }
    window.gtag("event", name, params || {});
  }

  function utmParams() {
    var found = [];
    new URLSearchParams(window.location.search).forEach(function (value, key) {
      if (/^utm_(source|medium|campaign|term|content)$/.test(key)) {
        found.push([key, value.slice(0, 100)]);
      }
    });
    return found;
  }

  function startInquiry(params) {
    if (inquiryStarted) return;
    inquiryStarted = true;
    track("engagement_inquiry_started", params);
  }

  track("consulting_page_view", { consulting_mode: mode });

  root.querySelectorAll("[data-booking-link]").forEach(function (link) {
    if (!utm.length) return;
    var url = new URL(link.href);
    utm.forEach(function (pair) {
      if (!url.searchParams.has(pair[0])) url.searchParams.set(pair[0], pair[1]);
    });
    link.href = url.toString();
  });

  root.querySelectorAll("[data-analytics]").forEach(function (link) {
    link.addEventListener("click", function () {
      var params = {
        offering: link.getAttribute("data-offering") || "",
        location: link.getAttribute("data-location") || "",
      };
      var name = link.getAttribute("data-analytics");
      if (name === "engagement_inquiry_started") {
        startInquiry(params);
      } else {
        track(name, params);
      }
      var engagement = link.getAttribute("data-engagement");
      var select = document.getElementById("inq-type");
      if (engagement && select && link.getAttribute("href") === "#inquiry") {
        select.value = engagement;
      }
    });
  });

  var form = document.getElementById("inquiry-form");
  if (!form) return;
  form.noValidate = true;
  var error = document.getElementById("inquiry-error");
  var status = document.getElementById("inquiry-status");

  form.addEventListener("focusin", function () {
    startInquiry({ location: "form" });
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    status.textContent = "";
    var invalid = Array.prototype.filter.call(form.elements, function (field) {
      return field.willValidate && !field.checkValidity();
    });
    Array.prototype.forEach.call(form.elements, function (field) {
      if (field.willValidate) {
        field.setAttribute("aria-invalid", field.checkValidity() ? "false" : "true");
      }
    });
    if (invalid.length) {
      var names = invalid.map(function (field) {
        return form.querySelector('label[for="' + field.id + '"]').textContent;
      });
      error.textContent = "Please check: " + names.join("; ") + ".";
      invalid[0].focus();
      track("engagement_inquiry_failed", { reason: "validation" });
      return;
    }
    error.textContent = "";
    var value = function (name) {
      return (form.elements[name].value || "").trim();
    };
    var lines = [
      "Name: " + value("name"),
      "Email: " + value("email"),
      "Company: " + value("company"),
      "Engagement type: " + value("engagement_type"),
      "Company website: " + value("website"),
      "Estimated budget: " + value("budget"),
      "Desired start date: " + value("start"),
      "Expected duration: " + value("duration"),
      "",
      "Challenge:",
      value("challenge"),
      "",
      "Additional information:",
      value("more"),
    ];
    if (utm.length) {
      lines.push("", "Referral: " + utm.map(function (p) { return p.join("="); }).join(", "));
    }
    var subject = "Engagement inquiry: " + value("engagement_type") + " (" + value("company") + ")";
    var href =
      "mailto:" + form.getAttribute("data-email") +
      "?subject=" + encodeURIComponent(subject) +
      "&body=" + encodeURIComponent(lines.join("\n"));
    track("engagement_inquiry_draft_opened", { delivery: "email_draft" });
    window.location.href = href;
    status.textContent =
      "Your email app should now open with the inquiry drafted. Send it from there. " +
      "If nothing opened, email " + form.getAttribute("data-email") +
      " directly; your answers are still in the form.";
  });
})();
