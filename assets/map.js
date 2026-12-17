document.addEventListener("DOMContentLoaded", function () {
    // Mapbox access token (prefer config.js if present)
    try {
        if (window.APP_CONFIG && window.APP_CONFIG.mapboxToken) {
            mapboxgl.accessToken = String(window.APP_CONFIG.mapboxToken);
        }
    } catch (e) {}
    // Fallback to empty string if not set, which will surface an error in the console
    if (!mapboxgl.accessToken) {
        mapboxgl.accessToken = "";
        console.warn("Mapbox token is not set. Provide it in config.js as window.APP_CONFIG.mapboxToken.");
    }

    // Initialize map
    // Prefer previously computed county center if available
    let initialCenter = [-73.75, 41.8];
    try {
        const stored = localStorage.getItem('countyCenter');
        if (stored) {
            const parsed = JSON.parse(stored);
            if (Array.isArray(parsed) && parsed.length === 2 &&
                typeof parsed[0] === 'number' && typeof parsed[1] === 'number') {
                initialCenter = parsed;
            }
        }
    } catch (_) {}

    const map = new mapboxgl.Map({
        container: "map",
        style: "mapbox://styles/mapbox/streets-v11",
        center: initialCenter,
        zoom: 9,
        scrollZoom: true,
    });

    // Add controls
    map.addControl(new mapboxgl.NavigationControl(), "bottom-right");
    const geocoder = new MapboxGeocoder({
        accessToken: mapboxgl.accessToken,
        mapboxgl: mapboxgl,
    });
    map.addControl(geocoder, "top-left");

    const geolocateControl = new mapboxgl.GeolocateControl({
        positionOptions: { enableHighAccuracy: true },
        trackUserLocation: false,
        showUserLocation: true,
    });
    map.addControl(geolocateControl);

    // Helper: Parse schedule string into an object mapping days to start/end times
    function parseSchedule(hoursStr) {
        const schedule = {};
        if (!hoursStr) return schedule;
        hoursStr.split("\n").forEach(line => {
            const matches = line.match(/^\s*([A-Za-z]+):\s*(\d{1,2}(?::\d{2})?\s*(?:AM|PM))-(\d{1,2}(?::\d{2})?\s*(?:AM|PM))\s*$/i);
            if (matches) {
                const day = matches[1];
                schedule[day] = { start: matches[2], end: matches[3] };
            }
        });
        return schedule;
    }

    // Helper: Parse time string like '7:30AM' into hour, minute, period
    function parseTime(timeStr) {
        const m = timeStr.match(/(\d{1,2})(?::(\d{2}))?\s*(AM|PM)/i);
        if (!m) return null;
        return { hour: parseInt(m[1], 10), minute: m[2] ? parseInt(m[2], 10) : 0, period: m[3].toUpperCase() };
    }

    // Convert parsed time to 24-hour format
    function to24(timeObj) {
        let { hour, minute, period } = timeObj;
        if (period === 'PM' && hour < 12) hour += 12;
        if (period === 'AM' && hour === 12) hour = 0;
        return { hour, minute };
    }

    // Determine if feature is open right now based on its hours string
    function isFeatureOpen(hoursStr) {
        const schedule = parseSchedule(hoursStr);
        const today = new Date().toLocaleDateString('en-US', { weekday: 'long' });
        const todays = schedule[today];
        if (!todays) return true;
        const now = new Date();
        const startObj = parseTime(todays.start);
        const endObj = parseTime(todays.end);
        if (!startObj || !endObj) return true;
        const { hour: sh, minute: sm } = to24(startObj);
        const { hour: eh, minute: em } = to24(endObj);
        const start = new Date(now);
        start.setHours(sh, sm, 0, 0);
        const end = new Date(now);
        end.setHours(eh, em, 0, 0);
        return now >= start && now <= end;
    }

    // Marker arrays
    const naloxMarkers = [];
    const opppMarkers = [];
    const allLocations = [];
    let currentOpenPopup = null;

    // Haversine distance in miles
    function haversineDistanceMiles(lat1, lon1, lat2, lon2) {
        const toRad = (deg) => (deg * Math.PI) / 180;
        const R = 3958.7613; // Earth radius in miles
        const dLat = toRad(lat2 - lat1);
        const dLon = toRad(lon2 - lon1);
        const a =
            Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) *
            Math.sin(dLon / 2) * Math.sin(dLon / 2);
        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        return R * c;
    }

    function computeNearest(originLngLat, limit = 5) {
        const [originLng, originLat] = originLngLat;
        return allLocations
            .map((loc) => {
                const [lng, lat] = loc.coordinates;
                const distance = haversineDistanceMiles(originLat, originLng, lat, lng);
                return { ...loc, distance };
            })
            .sort((a, b) => a.distance - b.distance)
            .slice(0, limit);
    }

    function renderNearestList(originLngLat) {
        const nearest = computeNearest(originLngLat, 7);
        const listEl = document.getElementById('nearest-list');
        const originEl = document.getElementById('nearest-origin');
        if (!listEl || !originEl) return;
        originEl.textContent = `From: ${originLngLat[1].toFixed(5)}, ${originLngLat[0].toFixed(5)}`;
        listEl.innerHTML = '';

        nearest.forEach((loc) => {
            const li = document.createElement('li');
            li.className = 'nearest-item';
            const miles = loc.distance.toFixed(2);
            li.innerHTML = `
                <div class="nearest-item-main">
                    <div class="nearest-title">${loc.name} <span class="nearest-badge">${loc.type === 'OPPP' ? 'OOPP' : 'Naloxbox'}</span></div>
                    <div class="nearest-sub">${loc.address || ''}</div>
                </div>
                <div class="nearest-meta">
                    <div class="nearest-distance">${miles} mi</div>
                    <button class="nearest-go">View</button>
                </div>
            `;
            li.querySelector('.nearest-go').addEventListener('click', () => {
                map.flyTo({ center: loc.coordinates, zoom: 14 });
                const popup = loc.marker && loc.marker.getPopup ? loc.marker.getPopup() : null;
                if (popup) {
                    if (currentOpenPopup && currentOpenPopup !== popup) {
                        currentOpenPopup.remove();
                    }
                    // Anchor and open this popup
                    popup.setLngLat(loc.coordinates).addTo(map);
                    currentOpenPopup = popup;
                }
            });
            listEl.appendChild(li);
        });

        const modal = document.getElementById('nearest-modal');
        if (modal) {
            modal.style.display = 'block';
        }
    }

    // Popup content logic
    function createPopupHTML(feature) {
        const isOPPP = feature.properties.location_type === "OPPP";

        let html = `
        <div class="popup-card">
            <div class="popup-header">
                <div class="popup-title-group">
                    <h3 class="popup-title">${feature.properties.name}</h3>
                    <span class="popup-type">${isOPPP ? 'OOPP' : 'Naloxbox'}</span>
                </div>
            </div>
            <div class="popup-section">
                <div class="popup-label">Address</div>
                <div class="popup-address-container">
                    <div class="popup-value">${feature.properties.address}</div>
                </div>
            </div>
            <details class="popup-dropdown">
                <summary class="popup-summary">See Hours</summary>
                <div class="popup-hours-container">
                    <div class="popup-value">${feature.properties.hours}</div>
                </div>
            </details>
            <button class="directions-button modern-popup-btn" onclick="getDirections([${feature.geometry.coordinates}], ${JSON.stringify(feature.properties.address)})">Get Directions</button>
        `;

        if (!isOPPP) {
            html += `
            <div class="popup-section">
                <div class="popup-label">Narcan Location</div>
                <div class="popup-narcan-container">
                    <div class="popup-value">${feature.properties.narcanlocation}</div>
                </div>
            </div>
            <button
                class="out-of-stock-button modern-popup-btn"
                data-name="${feature.properties.name}"
                data-address="${feature.properties.address || ''}"
                data-kind="Naloxbox"
                data-coords="${feature.geometry.coordinates[0]},${feature.geometry.coordinates[1]}"
            >Notify to Restock</button>
            `;
        }

        html += `</div>`;
        return html;
    }

    // Marker creation with open/closed state
    function createLordiconMarker(isOPPP, isOpen = true) {
        const el = document.createElement("div");
        el.className = "marker";
        if (!isOpen) {
            el.style.filter = "grayscale(100%) opacity(0.5)";
        }
        el.innerHTML = isOPPP
            ? `<lord-icon src="https://cdn.lordicon.com/daeumrty.json" trigger="hover" state="hover-wave" colors="primary:#f9c9c0,secondary:#ebe6ef,tertiary:#000000,quaternary:#b26836" style="width:35px;height:35px"></lord-icon>`
            : `<lord-icon src="https://cdn.lordicon.com/bpmglzll.json" trigger="hover" colors="primary:#e83a30" style="width:25px;height:25px"></lord-icon>`;
        return el;
    }

    // Load Extended GeoJSON (Naloxboxes and possibly OOPP mixed)
    fetch("Extended_GeoJSON_Locations.geojson")
        .then((res) => res.json())
        .then((data) => {
            data.features.forEach((feature) => {
                const isOPPP = feature.properties.location_type === "OPPP";
                const popup = new mapboxgl.Popup({ offset: 25, closeButton: false, maxWidth: "600px" })
                    .setHTML(createPopupHTML(feature));
                popup.on('open', () => {
                    const content = popup.getElement().querySelector('.mapboxgl-popup-content');
                    if (content) content.scrollTop = 0;
                });
                const isOpen = isFeatureOpen(feature.properties.hours);
                const marker = new mapboxgl.Marker(createLordiconMarker(isOPPP, isOpen))
                    .setLngLat(feature.geometry.coordinates)
                    .setPopup(popup)
                    .addTo(map);

                if (isOPPP) opppMarkers.push(marker);
                else naloxMarkers.push(marker);

                allLocations.push({
                    type: isOPPP ? 'OPPP' : 'Naloxbox',
                    name: feature.properties.name,
                    address: feature.properties.address,
                    coordinates: feature.geometry.coordinates,
                    marker
                });
            });
            updateMarkers();
        });

    // Explicit load OOPP GeoJSON
    fetch("OOPP_Programs.geojson")
        .then((res) => res.json())
        .then((data) => {
            data.features.forEach((feature) => {
                feature.properties.location_type = "OPPP";
                const popup = new mapboxgl.Popup({ offset: 25, closeButton: false, maxWidth: "600px" })
                    .setHTML(createPopupHTML(feature));
                popup.on('open', () => {
                    const content = popup.getElement().querySelector('.mapboxgl-popup-content');
                    if (content) content.scrollTop = 0;
                });
                const isOpen = isFeatureOpen(feature.properties.hours);
                const marker = new mapboxgl.Marker(createLordiconMarker(true, isOpen))
                    .setLngLat(feature.geometry.coordinates)
                    .setPopup(popup)
                    .addTo(map);

                opppMarkers.push(marker);

                allLocations.push({
                    type: 'OPPP',
                    name: feature.properties.name,
                    address: feature.properties.address,
                    coordinates: feature.geometry.coordinates,
                    marker
                });
            });
            updateMarkers();
        });

    // Marker visibility toggle function
    function updateMarkers() {
        const showNalox = document.getElementById("naloxbox-checkbox").checked;
 
        naloxMarkers.forEach(marker => {
            marker.getElement().style.display = showNalox ? "block" : "none";
        });
        // No UI toggle for OOPP markers yet; always show them
        opppMarkers.forEach(marker => {
            marker.getElement().style.display = "block";
        });
    }

    document.getElementById("naloxbox-checkbox").onchange = updateMarkers;

    // County Boundary
    map.on("load", () => {
        map.addSource("county-border", {
            type: "geojson",
            data: "CountyBorder.geojson",
        });

        map.addLayer({
            id: "county-border-line",
            type: "line",
            source: "county-border",
            paint: {
                "line-color": "#808080",
                "line-width": 2,
            },
        });

        map.addLayer({
            id: "county-border-fill",
            type: "fill",
            source: "county-border",
            paint: {
                "fill-color": "#FF0000",
                "fill-opacity": 0.05,
            },
        });

        // Fit map view to the county border
        try {
            fetch("CountyBorder.geojson")
                .then((res) => res.json())
                .then((gj) => {
                    const coords = [];
                    function addCoords(geom) {
                        if (!geom) return;
                        const t = geom.type;
                        const c = geom.coordinates;
                        if (t === "Polygon") {
                            c.forEach(ring => ring.forEach(pt => coords.push(pt)));
                        } else if (t === "MultiPolygon") {
                            c.forEach(poly => poly.forEach(ring => ring.forEach(pt => coords.push(pt))));
                        } else if (t === "GeometryCollection") {
                            (geom.geometries || []).forEach(addCoords);
                        }
                    }
                    if (gj.type === "FeatureCollection") {
                        (gj.features || []).forEach(f => addCoords(f.geometry));
                    } else if (gj.type === "Feature") {
                        addCoords(gj.geometry);
                    } else {
                        addCoords(gj);
                    }
                    if (!coords.length) return;
                    const lons = coords.map(p => p[0]);
                    const lats = coords.map(p => p[1]);
                    const sw = [Math.min.apply(null, lons), Math.min.apply(null, lats)];
                    const ne = [Math.max.apply(null, lons), Math.max.apply(null, lats)];
                    // Instantly fit to county bounds so initial view matches the template without animation
                    map.fitBounds([sw, ne], { padding: 40, duration: 0 });

                    // Compute and persist a simple centroid (average of all vertices)
                    const avgLon = lons.reduce((a, b) => a + b, 0) / lons.length;
                    const avgLat = lats.reduce((a, b) => a + b, 0) / lats.length;
                    const countyCenter = [avgLon, avgLat];
                    try {
                        window.countyCenter = countyCenter;
                        localStorage.setItem('countyCenter', JSON.stringify(countyCenter));
                    } catch (_) {}
                });
        } catch (_) {}
    });

    // Track last searched location for directions
    let lastSearchedLocation = null;

    // Global functions for directions and restock
    window.getDirections = function (destination, address) {
        // Prefer precise destination using coordinates if provided
        let destParam = '';
        if (Array.isArray(destination) && destination.length === 2 &&
            typeof destination[0] === 'number' && typeof destination[1] === 'number') {
            const destLat = destination[1]; // [lng, lat] -> lat
            const destLng = destination[0]; // [lng, lat] -> lng
            destParam = `${destLat},${destLng}`;
        } else if (address) {
            destParam = address;
        }

        // Use last searched location if available; otherwise let Google use Current Location
        const originParam = lastSearchedLocation
            ? `${lastSearchedLocation.lat},${lastSearchedLocation.lng}`
            : 'Current Location';

        const url = `https://www.google.com/maps/dir/?api=1&origin=${encodeURIComponent(originParam)}&destination=${encodeURIComponent(destParam)}&travelmode=driving`;
        // Open synchronously in direct response to the click to avoid popup blockers
        window.open(url, "_blank");
    };

    // ---------- Restock reporting ----------
    const RESTOCK_WEBHOOK_URL = "https://formspree.io/f/mdkokbew"; // Formspree endpoint
    const FORMS_FALLBACK_URL = ""; // fallback disabled

    function shouldAllowSend(key, minutes = 5) {
        try {
            const last = Number(localStorage.getItem(key) || 0);
            const now = Date.now();
            if (now - last < minutes * 60 * 1000) return false;
            localStorage.setItem(key, String(now));
            return true;
        } catch {
            return true;
        }
    }

    window.reportOutOfStock = async function (locationName, address = "", kind = "Naloxbox", coordinates = []) {
        const dedupeKey = `restock:${locationName}`;
        if (!shouldAllowSend(dedupeKey)) {
            alert("Thanks — a restock notice was just sent recently for this location.");
            return;
        }

        // If webhook is not configured, go straight to form fallback
        if (!RESTOCK_WEBHOOK_URL || RESTOCK_WEBHOOK_URL.includes("PASTE_YOUR_FLOW_URL_HERE")) {
            if (FORMS_FALLBACK_URL) {
                const params = new URLSearchParams({
                    loc: locationName,
                    addr: address,
                    kind,
                    coords: (coordinates || []).join(","),
                    ts: new Date().toISOString()
                }).toString();
                window.open(`${FORMS_FALLBACK_URL}?${params}`, "_blank");
            }
            return;
        }

        const payload = {
            locationName,
            address,
            kind,
            coordinates,             // [lng, lat]
            reportedAt: new Date().toISOString(),
            reporterAgent: navigator.userAgent
        };

        const okMsg = `Thanks — the team has been notified to restock:\n${locationName}`;
        const failMsg = `We couldn’t send the restock notice right now. Please try again in a moment.`;

        try {
            // Prefer posting via hidden HTML form to ensure Formspree receives fields reliably
            const form = document.getElementById('restock-form');
            if (form) {
                form.querySelector('input[name="loc"]').value = locationName || '';
                form.querySelector('input[name="addr"]').value = address || '';
                form.querySelector('input[name="kind"]').value = kind || 'Naloxbox';
                form.querySelector('input[name="coords"]').value = (coordinates || []).join(',');
                form.querySelector('input[name="ts"]').value = new Date().toISOString();
                form.querySelector('input[name="agent"]').value = navigator.userAgent || '';
                form.submit();
                alert(okMsg);
                return;
            }

            // Fallback to fetch POST if form is not present
            const ctl = new AbortController();
            const t = setTimeout(() => ctl.abort(), 10000);
            const res = await fetch(RESTOCK_WEBHOOK_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json", "Accept": "application/json" },
                body: JSON.stringify(payload),
                signal: ctl.signal
            });
            clearTimeout(t);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            alert(okMsg);
        } catch (err) {
            console.error("Restock POST failed:", err);
            alert(failMsg);
        }
    };

    // Delegate click handler for restock buttons
    document.addEventListener('click', (e) => {
        const btn = e.target && e.target.closest && e.target.closest('.out-of-stock-button');
        if (!btn) return;
        const name = btn.getAttribute('data-name') || '';
        const address = btn.getAttribute('data-address') || '';
        const kind = btn.getAttribute('data-kind') || 'Naloxbox';
        const coordsStr = btn.getAttribute('data-coords') || '';
        const coords = coordsStr.split(',').map(Number).filter((n) => !Number.isNaN(n));
        const coordinates = coords.length === 2 ? [coords[0], coords[1]] : [];
        window.reportOutOfStock(name, address, kind, coordinates);
    });

    // Nearest modal wiring
    const nearestModal = document.getElementById('nearest-modal');
    const closeNearestButton = document.getElementById('close-nearest-button');
    if (closeNearestButton) {
        closeNearestButton.addEventListener('click', () => {
            if (nearestModal) nearestModal.style.display = 'none';
        });
    }

    // Hook geocoder and geolocate to show nearest
    geocoder.on('result', (e) => {
        if (!e || !e.result || !e.result.center) return;
        const center = e.result.center; // [lng, lat]
        
        // Store the searched location for directions
        lastSearchedLocation = { lat: center[1], lng: center[0] };
        
        renderNearestList(center);
    });

    geolocateControl.on('geolocate', (e) => {
        const center = [e.coords.longitude, e.coords.latitude];
        renderNearestList(center);
    });

    // Information modal functionality
    const toggleNotesButton = document.getElementById('toggle-notes-button');
    const notesBox = document.getElementById('notes-box');
    const closeNotesButton = document.getElementById('close-notes-button');

    function createOverlay() {
        const overlay = document.createElement('div');
        overlay.className = 'modal-overlay';
        return overlay;
    }

    function showModal(modal) {
        const overlay = createOverlay();
        document.body.appendChild(overlay);
        modal.style.display = 'block';

        // Add animation
        modal.style.opacity = '0';
        modal.style.transform = 'translate(-50%, -48%)';
        setTimeout(() => {
            modal.style.opacity = '1';
            modal.style.transform = 'translate(-50%, -50%)';
        }, 10);
    }

    function hideModal(modal) {
        const overlay = document.querySelector('.modal-overlay');
        if (overlay) {
            overlay.remove();
        }
        modal.style.display = 'none';
    }

    toggleNotesButton.addEventListener('click', () => {
        showModal(notesBox);
    });

    closeNotesButton.addEventListener('click', () => {
        hideModal(notesBox);
    });

    // Close modal when clicking outside
    document.addEventListener('click', (e) => {
        if (e.target.classList.contains('modal-overlay')) {
            hideModal(notesBox);
        }
    });

    // OOPP modal functionality (guarded in case elements are not present)
    const toggleOoppButton = document.getElementById('toggle-oopp-button');
    const ooppBox = document.getElementById('oopp-box');
    const closeOoppButton = document.getElementById('close-oopp-button');
    if (toggleOoppButton && ooppBox && closeOoppButton) {
        toggleOoppButton.addEventListener('click', () => showModal(ooppBox));
        closeOoppButton.addEventListener('click', () => hideModal(ooppBox));
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('modal-overlay')) {
                hideModal(ooppBox);
            }
        });
    }

    // Naloxone modal functionality
    const toggleAdditionalButton = document.getElementById('toggle-additional-notes-button');
    const additionalBox = document.getElementById('additional-notes-box');
    const closeAdditionalButton = document.getElementById('close-additional-notes-button');
    toggleAdditionalButton.addEventListener('click', () => showModal(additionalBox));
    closeAdditionalButton.addEventListener('click', () => hideModal(additionalBox));
    document.addEventListener('click', (e) => {
        if (e.target.classList.contains('modal-overlay')) {
            hideModal(additionalBox);
        }
    });
});
