# Instrukcja Wdrożenia (Deployment Guide) - warsaw.sigmaqualiti.pl

Poniższa instrukcja krok po kroku przeprowadzi Cię przez proces instalacji i konfiguracji aplikacji na serwerze VPS.

**Dane serwera:**
- **IP:** `62.72.20.95`
- **Domena:** `warsaw.sigmaqualiti.pl`
- **Użytkownik:** `root`
- **Katalog projektu:** `/opt/warsaw_app`

## 1. Przygotowanie lokalne (Twój komputer)

Upewnij się, że wszystkie pliki są zapisane i wysłane do repozytorium GitHub.

```bash
# W folderze projektu lokalnie
git add .
git commit -m "Przygotowanie do wdrożenia: v1.0"
git push origin main
```

## 2. Logowanie do VPS

Zaloguj się na serwer przez SSH:

```bash
ssh root@62.72.20.95
```

## 3. Instalacja zależności systemowych

Zaktualizuj system i zainstaluj wymagane pakiety (Python, Nginx, Git, Certbot):

```bash
apt update && apt upgrade -y
apt install -y python3-pip python3-venv nginx git certbot python3-certbot-nginx
```

## 4. Konfiguracja aplikacji

### Pobranie kodu
Sklonuj repozytorium do katalogu `/opt/warsaw_app`.
*(Jeśli repozytorium jest prywatne, będziesz musiał podać token lub użyć klucza SHH. Jeśli publiczne - po prostu clone)*.

```bash
# Jeśli katalog nie istnieje
mkdir -p /opt/warsaw_app
git clone <TWOJE_REPO_URL> /opt/warsaw_app
# LUB jeśli rsyncujesz pliki ręcznie (bez gita na serwerze):
# (Lokalnie) rsync -avz --exclude 'venv' --exclude '.git' ./ root@62.72.20.95:/opt/warsaw_app/
```

Dla uproszczenia zakładam, że pliki znajdują się już w `/opt/warsaw_app`.

### Konfiguracja środowiska wirtualnego

```bash
cd /opt/warsaw_app
python3 -m venv venv
source venv/bin/activate

# Instalacja zależności
pip install --upgrade pip
pip install -r requirements.txt
```

### Inicjalizacja bazy danych
Uruchom aplikację raz ręcznie, aby utworzyła bazę danych (jeśli kod to przewiduje w `run.py` lub `database.py`), lub wymuś inicjalizację:

```bash
# Krótkie uruchomienie, żeby sprawdzić czy nie ma błędów
python3 run.py
# (Powinno wyświetlić "Starting server...", przerwij działanie Ctrl+C)
```

## 5. Konfiguracja Systemd (Utrzymanie procesu)

Utwórz plik serwisu, aby aplikacja działała w tle i wstawała po restarcie.

```bash
cat <<EOF > /etc/systemd/system/warsaw_app.service
[Unit]
Description=Gunicorn instance to serve warsaw application
After=network.target

[Service]
User=root
Group=www-data
WorkingDirectory=/opt/warsaw_app
Environment="PATH=/opt/warsaw_app/venv/bin"
ExecStart=/opt/warsaw_app/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2

[Install]
WantedBy=multi-user.target
EOF
```

Uruchom serwis:

```bash
systemctl daemon-reload
systemctl start warsaw_app
systemctl enable warsaw_app
systemctl status warsaw_app
```
*(Powinieneś zobaczyć status `active (running)`)*.

## 6. Konfiguracja Nginx (Reverse Proxy)

Utwórz konfigurację dla domeny `warsaw.sigmaqualiti.pl`.

```bash
cat <<EOF > /etc/nginx/sites-available/warsaw_app
server {
    server_name warsaw.sigmaqualiti.pl;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    # Obsługa plików statycznych (opcjonalnie, jeśli uvicorn słabo sobie radzi)
    location /static {
        alias /opt/warsaw_app/app/static;
    }
}
EOF
```

Aktywuj konfigurację i sprawdź błędy:

```bash
ln -s /etc/nginx/sites-available/warsaw_app /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default  # Usuń domyślny config jeśli istnieje
nginx -t
```
*(Jeśli `nginx -t` zwróci "successful", przeładuj Nginx)*

```bash
systemctl restart nginx
```

W tym momencie aplikacja powinna być dostępna pod `http://warsaw.sigmaqualiti.pl`.

## 7. Konfiguracja SSL (HTTPS)

Użyj Certbota do automatycznego wygenerowania certyfikatu i przekierowania ruchu na HTTPS.

```bash
certbot --nginx -d warsaw.sigmaqualiti.pl
```
- Podaj email (opcjonalnie).
- Zaakceptuj warunki.
- Wybierz opcję przekierowania (Redirect HTTP to HTTPS) - zazwyczaj "2".

## 8. Weryfikacja

1. Wejdź na: `https://warsaw.sigmaqualiti.pl`
2. Sprawdź kłódkę SSL w przeglądarce.
3. Wypełnij formularz testowy i zapisz.
4. Sprawdź logi serwera jeśli coś nie działa:
   ```bash
   journalctl -u warsaw_app -f
   tail -f /var/log/nginx/error.log
   ```

## Restart aplikacji po zmianach w kodzie

Jeśli wprowadzisz zmiany w kodzie i je pobierzesz (`git pull`), musisz zrestartować serwis:

```bash
systemctl restart warsaw_app
```
