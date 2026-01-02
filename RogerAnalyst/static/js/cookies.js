// static/js/cookies.js

document.addEventListener("DOMContentLoaded", function () {
    const storageKey = "ra_cookie_consent"; // RogerAnalyst cookie key
    const consent = localStorage.getItem(storageKey);

    // If user already made a choice, don't show banner
    if (consent === "accepted") {
        loadAnalytics();
        return;
    }
    if (consent === "declined") {
        return;
    }

    // Otherwise show banner
    showCookieBanner();

    function showCookieBanner() {
        const container = document.getElementById("cookie-banner-container");

        container.innerHTML = `
            <div id="cookie-banner">
                <div class="cookie-text">
                    <strong>This site uses cookies</strong><br>
                    We use cookies to improve your experience, analyze traffic, and provide secure downloads.
                </div>

                <div class="cookie-actions">
                    <button id="cookie-accept" class="btn-neo cookie-btn">Accept All</button>
                    <button id="cookie-decline" class="btn-outline cookie-btn">Not Allow Cookies</button>
                    <a href="/legal/cookies-policy/" class="cookie-link">Learn more</a>
                </div>
            </div>
        `;

        document.getElementById("cookie-accept").addEventListener("click", function () {
            localStorage.setItem(storageKey, "accepted");
            removeBanner();
            loadAnalytics();
        });

        document.getElementById("cookie-decline").addEventListener("click", function () {
            localStorage.setItem(storageKey, "declined");
            removeBanner();
        });
    }

    function removeBanner() {
        const banner = document.getElementById("cookie-banner");
        if (banner) {
            banner.classList.add("hide");
            setTimeout(() => banner.remove(), 300);
        }
    }

    function loadAnalytics() {
        if (window.gaLoaded) return;

        const script = document.createElement("script");
        script.async = true;
        script.src = "https://www.googletagmanager.com/gtag/js?id=G-XXXXXXXXXX"; // Replace with your GA4 ID
        document.head.appendChild(script);

        script.onload = function () {
            window.dataLayer = window.dataLayer || [];
            function gtag(){ dataLayer.push(arguments); }
            window.gtag = gtag;

            gtag("js", new Date());
            gtag("config", "G-XXXXXXXXXX"); // Replace with your GA4 ID

            window.gaLoaded = true;
        };
    }
});

// COOKIE PREFERENCES MODAL
const modal = document.getElementById("cookie-preferences-modal");
const openModal = document.getElementById("open-cookie-preferences");
const closeModal = document.getElementById("close-cookie-modal");
const savePrefs = document.getElementById("save-cookie-preferences");

openModal.addEventListener("click", function (e) {
    e.preventDefault();
    modal.style.display = "flex";

    // Load saved preferences
    const analytics = localStorage.getItem("ra_analytics_cookies") === "true";
    const functional = localStorage.getItem("ra_functional_cookies") === "true";

    document.getElementById("analytics-cookies").checked = analytics;
    document.getElementById("functional-cookies").checked = functional;
});

closeModal.addEventListener("click", function () {
    modal.style.display = "none";
});

savePrefs.addEventListener("click", function () {
    const analytics = document.getElementById("analytics-cookies").checked;
    const functional = document.getElementById("functional-cookies").checked;

    localStorage.setItem("ra_analytics_cookies", analytics);
    localStorage.setItem("ra_functional_cookies", functional);

    // If analytics enabled, load GA
    if (analytics) {
        localStorage.setItem("ra_cookie_consent", "accepted");
        loadAnalytics();
    } else {
        localStorage.setItem("ra_cookie_consent", "declined");
    }

    modal.style.display = "none";
});
