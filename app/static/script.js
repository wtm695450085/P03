document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('participant-form');
    const inputs = form.querySelectorAll('input, select, textarea');
    const filledCountSpan = document.getElementById('filled-count');
    const btnSearch = document.getElementById('btn-search');
    const searchInput = document.getElementById('search-input');
    const searchResults = document.getElementById('search-results');

    // === LIVE PANEL elementy ===
    const dbCountEl = document.getElementById('db-count');
    const autoStatusEl = document.getElementById('auto-status');
    const autoStatusTextEl = document.getElementById('auto-status-text');
    const recentListEl = document.getElementById('recent-list');
    const progressBarContainer = document.getElementById('import-progress-bar-container');
    const progressBar = document.getElementById('import-progress-bar');
    const progressLabel = document.getElementById('import-progress-label');

    let lastCount = null;
    let lastRecentId = null;

    // --- 1. Licznik Wypełnionych Pól (istniejąca logika — bez zmian) ---
    function updateCounter() {
        let count = 0;
        inputs.forEach(input => {
            if (input.value.trim() !== '') {
                count++;
            }
        });
        filledCountSpan.textContent = count;
    }

    inputs.forEach(input => {
        input.addEventListener('input', updateCounter);
        input.addEventListener('change', updateCounter);
    });
    updateCounter();

    // --- 2. Zapis Danych (istniejąca logika — bez zmian) ---
    form.addEventListener('submit', async function (e) {
        e.preventDefault();

        const formData = new FormData(form);
        const data = {};

        formData.forEach((value, key) => {
            data[key] = value === '' ? null : value;
        });

        try {
            const response = await fetch('/api/participants', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });

            if (response.ok) {
                const result = await response.json();
                alert('Uczestnik został zapisany! ID: ' + result.id);
                updateCounter();
                // Odśwież licznik po zapisie
                refreshLivePanel();
            } else {
                const errorData = await response.json();
                alert('Błąd zapisu: ' + (errorData.detail || 'Nieznany błąd'));
            }
        } catch (error) {
            alert('Błąd komunikacji z serwerem: ' + error.message);
        }
    });

    // --- 3. Wyszukiwanie (istniejąca logika — bez zmian) ---
    btnSearch.addEventListener('click', async function () {
        const query = searchInput.value.trim();
        if (query.length < 2) {
            alert('Wpisz co najmniej 2 litery nazwiska.');
            return;
        }

        try {
            const response = await fetch(`/api/participants/search?query=${encodeURIComponent(query)}`);
            if (response.ok) {
                const results = await response.json();
                displaySearchResults(results);
            } else {
                alert('Błąd wyszukiwania.');
            }
        } catch (error) {
            console.error('Błąd:', error);
        }
    });

    function displaySearchResults(results) {
        searchResults.innerHTML = '';
        if (results.length === 0) {
            searchResults.classList.add('hidden');
            alert('Nie znaleziono uczestników.');
            return;
        }

        searchResults.classList.remove('hidden');
        results.forEach(p => {
            const li = document.createElement('li');
            li.textContent = `${p.first_name} ${p.last_name} (PESEL: ${p.pesel})`;
            li.addEventListener('click', () => {
                fillForm(p);
                searchResults.classList.add('hidden');
            });
            searchResults.appendChild(li);
        });
    }

    function fillForm(data) {
        for (const key in data) {
            const input = form.querySelector(`[name="${key}"]`);
            if (input) {
                input.value = data[key] || '';
            }
        }
        updateCounter();
        alert('Dane wczytane do formularza.');
    }

    // ===============================================================
    // NOWA LOGIKA: LIVE PANEL — licznik bazy + status automatu
    // ===============================================================

    /**
     * Pobiera liczbę uczestników z /api/count i aktualizuje licznik.
     * Jeśli liczba się zmieniła — animuje badge.
     */
    async function fetchDbCount() {
        try {
            const resp = await fetch('/api/count');
            if (!resp.ok) return;
            const data = await resp.json();
            const count = data.count;

            if (dbCountEl) {
                dbCountEl.textContent = count;

                // Animacja "bump" gdy liczba wzrosła
                if (lastCount !== null && count > lastCount) {
                    dbCountEl.classList.add('bump');
                    setTimeout(() => dbCountEl.classList.remove('bump'), 600);
                }
                lastCount = count;
            }
        } catch (e) {
            // Cicho — nie blokuj UI
        }
    }

    /**
     * Pobiera ostatnio dodanych uczestników z /api/recent i wyświetla live feed.
     */
    async function fetchRecentParticipants() {
        try {
            const resp = await fetch('/api/recent?limit=5');
            if (!resp.ok) return;
            const data = await resp.json();
            const recent = data.recent || [];

            if (!recentListEl) return;

            if (recent.length === 0) {
                recentListEl.innerHTML = '<li><span style="color:#555">Brak rekordów w bazie</span></li>';
                return;
            }

            // Sprawdź czy coś nowego się pojawiło
            const newestId = recent[0]?.id;
            const hasNew = lastRecentId !== null && newestId > lastRecentId;
            lastRecentId = newestId;

            recentListEl.innerHTML = '';
            recent.forEach((p, idx) => {
                const li = document.createElement('li');
                const timeStr = p.created_at ? p.created_at.substring(11, 19) : '';
                li.innerHTML = `
                    <span class="rec-id">#${p.id}</span>
                    <span class="rec-name">${p.first_name} ${p.last_name}</span>
                    <span class="rec-time">${timeStr}</span>
                `;
                if (hasNew && idx === 0) {
                    li.style.color = '#06d6a0';
                }
                recentListEl.appendChild(li);
            });
        } catch (e) {
            // Cicho
        }
    }

    /**
     * Sprawdza na porcie 8020 czy import jest aktywny.
     * Jeśli tak — pokazuje status i progress bar.
     * CORS może blokować — używamy try/catch gracefully.
     */
    async function checkImportStatus() {
        try {
            // Port 8020 jest na tym samym hoście — sprawdzamy przez same-origin trick:
            // Używamy window.location.hostname
            const host = window.location.hostname;
            const resp = await fetch(`http://${host}:8020/progress`, {
                signal: AbortSignal.timeout(3000)
            });
            if (!resp.ok) return;
            const state = await resp.json();

            if (!autoStatusEl || !autoStatusTextEl) return;

            if (state.running) {
                autoStatusEl.classList.add('active');
                autoStatusTextEl.textContent =
                    `🤖 Import w toku... ${state.done}/${state.total} (${state.percent}%)`;

                // Pokaż progress bar
                if (progressBarContainer) {
                    progressBarContainer.classList.add('visible');
                    progressBar.style.width = `${state.percent}%`;
                    progressLabel.textContent =
                        `✅ ${state.success} sukces  ❌ ${state.errors} błędów  ⏳ ${state.total - state.done} pozostało`;
                }
            } else if (state.total > 0 && !state.running) {
                autoStatusEl.classList.remove('active');
                autoStatusTextEl.textContent =
                    state.finished_at
                        ? `✅ Import zakończony: ${state.success}/${state.total} zapisanych`
                        : 'Gotowy';

                if (progressBarContainer && state.finished_at) {
                    progressBarContainer.classList.add('visible');
                    progressBar.style.width = `${state.percent}%`;
                    progressLabel.textContent = `Zakończono: ${state.success} sukces, ${state.errors} błędów`;
                }
            } else {
                autoStatusEl.classList.remove('active');
                autoStatusTextEl.textContent = 'Gotowy';
                if (progressBarContainer) {
                    progressBarContainer.classList.remove('visible');
                }
            }
        } catch (e) {
            // Port 8020 niedostępny lub CORS — nie pokazuj błędu
            if (autoStatusEl) autoStatusEl.classList.remove('active');
        }
    }

    /**
     * Główna funkcja odświeżania panelu live.
     * Wywoływana co 3 sekundy.
     */
    async function refreshLivePanel() {
        await Promise.allSettled([
            fetchDbCount(),
            fetchRecentParticipants(),
            checkImportStatus()
        ]);
    }

    // Pierwsze wywołanie od razu
    refreshLivePanel();

    // Polling co 3 sekundy
    setInterval(refreshLivePanel, 3000);
});
