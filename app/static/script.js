document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('participant-form');
    const inputs = form.querySelectorAll('input, select, textarea');
    const filledCountSpan = document.getElementById('filled-count');
    const btnSearch = document.getElementById('btn-search');
    const searchInput = document.getElementById('search-input');
    const searchResults = document.getElementById('search-results');

    // --- 1. Licznik Wypełnionych Pól ---
    function updateCounter() {
        let count = 0;
        inputs.forEach(input => {
            // Sprawdzamy czy pole ma wartość i czy nie są to same spacje
            if (input.value.trim() !== '') {
                count++;
            }
        });
        filledCountSpan.textContent = count;
    }

    // Nasłuchiwanie zmian w każdym polu
    inputs.forEach(input => {
        input.addEventListener('input', updateCounter);
        input.addEventListener('change', updateCounter);
    });

    // Inicjalizacja licznika na starcie
    updateCounter();

    // --- 2. Zapis Danych ---
    form.addEventListener('submit', async function (e) {
        e.preventDefault();

        // Zbieranie danych
        const formData = new FormData(form);
        const data = {};

        // Konwersja FormData na obiekt JSON, puste stringi jako null tam gdzie potrzeba?
        // API Pydantic oczekuje stringów lub nulli. Puste inputy to zazwyczaj puste stringi.
        formData.forEach((value, key) => {
            data[key] = value === '' ? null : value;
        });

        // Walidacja podstawowa (HTML5 to robi, ale dla pewności)

        try {
            const response = await fetch('/api/participants', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });

            if (response.ok) {
                const result = await response.json();
                alert('Uczestnik został zapisany! ID: ' + result.id);
                // Opcjonalnie: wyczyść formularz
                // form.reset();
                updateCounter();
            } else {
                const errorData = await response.json();
                alert('Błąd zapisu: ' + (errorData.detail || 'Nieznany błąd'));
            }
        } catch (error) {
            alert('Błąd komunikacji z serwerem: ' + error.message);
        }
    });

    // --- 3. Wyszukiwanie ---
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
        // Wypełnianie pól formularza danymi z obiektu data
        for (const key in data) {
            const input = form.querySelector(`[name="${key}"]`);
            if (input) {
                input.value = data[key] || '';
            }
        }
        updateCounter();
        alert('Dane wczytane do formularza.');
    }
});
