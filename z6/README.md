Z6 - kopia, z której wraca usługa

Pliki
app/ - aplikacja dokumentów z kursu (bez zmian), dokumenty.py - narzędzie kontroli z kursu
backup.sh, restore.sh - własne skrypty
cron.txt - wpis harmonogramu
manifest-k3.json - manifest stanu K3
backups/schedule/ - kopie z harmonogramu, backup.log, cron.out (2 udane wykonania, 1 celowo nieudane)
backups/k/ - sekwencja K1-K4: kopie K2, K3, K4 (K1 usunięta przez retencję), backup.log, ids.txt, times.txt, wyniki kontroli

Wymagania
Lokalnie: bash, ssh, tar, sha256sum, python3. Na VM: Docker, obraz pzc-dokumenty.
Przygotowanie VM (ręcznie):
scp -r app/* root@VM:z6/
ssh root@VM 'cd z6 && docker build -t pzc-dokumenty .'

backup.sh DATA_DIR BACKUP_DIR [SSH_HOST] [CONTAINER]
DATA_DIR - katalog danych usługi (na VM albo lokalnie), BACKUP_DIR - lokalny katalog kopii,
SSH_HOST - np. root@VM, bez niego działa lokalnie, CONTAINER - domyślnie pzc-dokumenty.
Zmienna SSH_KEY - klucz dla harmonogramu (cron nie ma agenta SSH).
Zatrzymuje kontener, pakuje files/ i metadata.json do tymczasowego pliku, uruchamia kontener i czeka na /health.
Kopia trafia do retencji dopiero po sprawdzeniu archiwum: backup-<czas UTC>-<losowe>.tar.gz + .sha256.
Retencja: 3 najnowsze kompletne kopie, usuwa tylko pliki backup-*.tar.gz(.sha256), obcych plików nie rusza.
Błąd: kod niezerowy, wpis FAIL w backup.log, plik tymczasowy usunięty, poprzednie kopie zostają.

restore.sh BACKUP_FILE TARGET_DIR [SSH_HOST] [CONTAINER]
Sprawdza sumę sha256, usuwa kontener, odtwarza kopię do pustego TARGET_DIR, ustawia właściciela 1000:1000,
uruchamia kontener z TARGET_DIR jako /data (jeśli jest obraz pzc-dokumenty).

Odtworzenie oddanej K3 lokalnie w pustym katalogu
docker build -t pzc-dokumenty app
./restore.sh backups/k/backup-20261221T155604Z-31914.tar.gz /tmp/k3-test
python3 dokumenty.py sprawdz http://127.0.0.1:8080 manifest-k3.json
curl -X PUT http://127.0.0.1:8080/documents/TEST01 -H 'Content-Type: application/json' -d '{"version":1,"content":"test"}'
docker rm -f pzc-dokumenty

Harmonogram
*/5 * * * * SSH_KEY=~/.ssh/pzc_backup backup.sh /root/z6/data backups/schedule root@VM
15:45 FAIL rc=255 - cron bez agenta SSH, naprawione osobnym kluczem bez hasła (pzc_backup)
15:50 OK, 15:55 OK
15:55:24 celowy błąd: katalog kopii bez prawa zapisu, rc=2, obie wcześniejsze kopie zostały
Harmonogram zatrzymany (crontab -r) przed sekwencją K1-K4.

Sekwencja (czasy UTC)
K1 15:55:56 - etap1
K2 15:56:00 - etap2
K3 15:56:04 - etap2 + OWN01, manifest-k3.json
utrata VM: VM usunięta ok. 16:36, nowa VM utworzona 16:37:49
odtworzenie K3 na nowej VM: skrypt 16:38:54, kontrola manifestu OK, zapis i odczyt NEW01 16:39:02
16:39:13 etap3 (błędny D02 v3), K4 - D02 w K4: "BLAD: wyzerowany budzet."
retencja po K4: zostały K2, K3, K4 i foreign-file.txt
16:39:17 zatrzymanie usługi, odtworzenie K3 do pustego /root/z6/data-k3
16:39:27 kontrola manifestu K3 OK, D02 = "Budzet: 1800 PLN.", NEW01 -> 404, zapis i odczyt NEW02 OK

Cele: RPO 5 min, RTO 30 min

próba             awaria/błąd   ostatni zapis w kopii  przywrócenie  czas odzyskania  utracone operacje
utrata VM         ~16:36        15:56:04 (K3)          16:39:02      ~3 min           0 (po K3 nie było zapisów)
cofnięcie błędu   16:39:13      15:56:04 (K3)          16:39:27      14 s             NEW01 (poprawny zapis 16:39:02)

Wnioski
Obie próby mieszczą się w RTO 30 min. Sam skrypt odtworzenia działa w kilka sekund, resztę czasu zajmuje założenie VM i zbudowanie obrazu.
Utrata VM: RPO spełnione, bo K3 była ostatnim stanem przed awarią.
Cofnięcie: wycofanie D02 v3 jest celowe. Utrata NEW01 to utrata poprawnej zmiany. K4 nie pomaga, bo zawiera już błąd.
RPO 5 min jest spełnione tylko wtedy, gdy harmonogram działa. W sekwencji K1-K4 był wyłączony, więc NEW01 nie trafił do żadnej kopii przed błędem.
Ograniczenie: kopia zatrzymuje kontener na ok. 3 s (usługa niedostępna w trakcie kopii).
