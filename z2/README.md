Z2 - własna platforma Dokku

Pliki
app/ - aplikacja stan z kursu (bez zmian), sprawdz_stan.py - sprawdzarka z kursu
zapis-z2.json - plik kontrolny (zapisany lokalnie, poza VM)
results/ - odpowiedzi GET /, wyniki sprawdzarki, objaw i log usterki, versions.txt

Środowisko
VM Hetzner, 1 vCPU, 2 GB, Helsinki, Ubuntu 24.04.1 (obraz Docker CE)
Dokku 0.38.34, Docker 27.5.1, nginx 1.24.0
Dostęp administracyjny: root przez SSH (klucz admina). Wdrażanie: użytkownik dokku, osobny klucz pzc_dokku.
HTTP tylko przez tunel SSH (ufw: otwarty tylko port 22).

Instalacja (na VM jako root)
wget -NP . https://dokku.com/install/v0.38.34/bootstrap.sh
DOKKU_TAG=v0.38.34 bash bootstrap.sh
dokku ssh-keys:add deploy < pzc_dokku.pub
rm /etc/nginx/conf.d/00-default-vhost.conf && systemctl reload nginx
ufw allow OpenSSH && ufw --force enable

Konfiguracja aplikacji
dokku apps:create pzc-stan
dokku builder:set pzc-stan selected dockerfile
mkdir -p /var/lib/dokku/data/storage/pzc-stan
chown 1000:1000 /var/lib/dokku/data/storage/pzc-stan
dokku storage:mount pzc-stan /var/lib/dokku/data/storage/pzc-stan:/data
dokku config:set --no-restart pzc-stan DATA_DIR=/data APP_LABEL=v1
dokku domains:disable pzc-stan
dokku ports:set pzc-stan http:80:8080

Wdrożenie (lokalnie)
cp -r app /tmp/pzc-stan && cd /tmp/pzc-stan && git init -b main && git add -A && git commit -m v1
git remote add dokku dokku@VM:pzc-stan
GIT_SSH_COMMAND='ssh -i ~/.ssh/pzc_dokku' git push dokku main
ssh -L 8080:127.0.0.1:80 root@VM
curl http://127.0.0.1:8080/

Drugie wdrożenie
ssh root@VM dokku config:set --no-restart pzc-stan APP_LABEL=v2
git commit --allow-empty -m v2 && GIT_SSH_COMMAND='ssh -i ~/.ssh/pzc_dokku' git push dokku main

Dane
host: /var/lib/dokku/data/storage/pzc-stan, właściciel 1000:1000 (na hoście użytkownik dokku), 755
kontener: /data (DATA_DIR), proces działa jako UID 1000
port: nginx :80 -> kontener :8080

Próby (zapis kontrolny przed próbami, boot fefac8015d42, v1)
operacja             label  boot          wcześniejsza wartość  nowy zapis
restart aplikacji    v1     7adbd1f6dd03  OK                    OK
wdrożenie v2         v2     967413196ea0  OK                    OK
restart VM           v2     28d83d820abb  OK                    OK

Usterka
zmiana: chown root:root na katalogu danych hosta (UID 1000 traci prawo zapisu)
objaw: POST /state/faulttest?mode=file -> HTTP 500
log: PermissionError: [Errno 13] Permission denied: '/data/faulttest.json'
naprawa: chown 1000:1000 /var/lib/dokku/data/storage/pzc-stan -> zapis HTTP 200, wcześniejsza wartość OK

Wnioski
Dane są w katalogu hosta zamontowanym do kontenera, więc przetrwały nowy kontener (restart, wdrożenie) i nowy start systemu. Zmienia się tylko boot.
Zapis wymaga, żeby właścicielem katalogu był UID procesu w kontenerze (1000).
Usterkę widać dopiero przy zapisie: GET / działał, a HTTP 500 i log wskazały plik i brak uprawnień.
