# Usługa dokumentów — Z6 i Z8

Każdy dokument ma tekst, numer wersji, rozmiar i sumę SHA-256. Tryb `file` zapisuje `files/ID.txt` i wspólny `metadata.json` w `DATA_DIR`; tryb `s3` używa tych samych nazw pod `S3_PREFIX` w istniejącym buckecie. Cały stan usługi obejmuje **pliki i metadane**.

W próbach działa jeden zapisujący klient. Zapis pliku i metadanych to dwie operacje magazynu. Kopię lub migrację wykonuj po wstrzymaniu zapisów; przy kopii katalogu możesz zatrzymać kontener. Zmienna `STORAGE` wybiera `file` albo `s3`. `/health` sprawdza działanie procesu; dopiero zapis i odczyt sprawdzają magazyn.

## Uruchomienie i API

Na VM z Dockerem, z katalogu `03_IaaS/zadania/dokumenty`:

```bash
mkdir -p dane-uslugi
sudo chown 1000:1000 dane-uslugi
docker build -t pzc-dokumenty .
docker run -d --name pzc-dokumenty --hostname dokumenty-a \
  -p 127.0.0.1:8080:8080 -e STORAGE=file -e DATA_DIR=/data \
  -v "$PWD/dane-uslugi:/data" pzc-dokumenty
curl http://127.0.0.1:8080/health
```

Katalog `dane-uslugi` zawiera stan uruchomionej usługi; katalog `dane/etap1` itd. zawiera dostarczone wejścia testowe.

Usługa pracuje jako UID/GID 1000, z jednym procesem Gunicorn. Aby używać lokalnej sprawdzarki wobec VM, w osobnym terminalu na komputerze lokalnym otwórz tunel:

```bash
ssh -L 8080:127.0.0.1:8080 root@ADRES_VM
```

Jeżeli Docker nie jest jeszcze zainstalowany na świeżym Ubuntu używanym w Z6: `sudo apt-get update`, `sudo apt-get install -y docker.io`, `sudo systemctl enable --now docker`. Kopiowanie katalogu aplikacji na VM wykonaj zwykłym `scp -r`. W Z8 wdrażanie obsługuje własna automatyzacja Z3.

Z komputera lokalnego:

```bash
curl -X PUT http://127.0.0.1:8080/documents/TEST01 \
  -H 'Content-Type: application/json' -d '{"version":1,"content":"Wlasny dokument"}'
curl http://127.0.0.1:8080/documents
curl -i http://127.0.0.1:8080/documents/TEST01
```

| Żądanie | Odpowiedź |
| --- | --- |
| `GET /documents` | `documents`: mapa ID → `{version, size, sha256}`, oraz `instance` |
| `GET /documents/ID` | Tekst dokumentu, nagłówek `X-Document-Version`; 404 dla nieznanego ID |
| `PUT /documents/ID` | Zapis `{"version":1,"content":"tekst"}`; odpowiedź z metadanymi |

ID zawiera 1–40 liter ASCII/cyfr. Wersję podaje klient jako dodatnią liczbę całkowitą; API pozwala przywrócić starszą wersję. Rozmiar żądania jest ograniczony do 64 KiB. Nieprawidłowe wejście daje 400, niedostępność magazynu 503. Zapis zastępuje wcześniejszy dokument o tym ID.

**Gotowe, gdy:** własny dokument można zapisać, odczytać i znaleźć w indeksie, a właścicielem plików jest UID 1000. Przed właściwymi próbami usuń testowy kontener i jego wyłącznie testowy katalog `dane-uslugi`, po czym odtwórz pusty katalog oraz kontener. Zestawy referencyjne zakładają początkowo pusty magazyn.

## Dane i sprawdzarka

Z katalogu `03_IaaS`:

```bash
python3 zadania/narzedzia/dokumenty.py wgraj http://127.0.0.1:8080 zadania/dokumenty/dane/etap1/manifest.json
python3 zadania/narzedzia/dokumenty.py sprawdz http://127.0.0.1:8080 zadania/dokumenty/dane/etap1/manifest.json
```

Kolejne etapy wgrywaj tak samo, zmieniając ścieżkę manifestu:

| Etap | Stan po wgraniu |
| --- | --- |
| `etap1` | D01, D02, D03 w wersji 1 |
| `etap2` | D02 w wersji 2, nowy D04, pozostałe bez zmian |
| `etap3` | D02 w wersji 3 zawierającej błędne wyzerowanie budżetu |

`wgraj` nie usuwa innych dokumentów. `sprawdz` wymaga dokładnie zbioru ID z manifestu i porównuje treść, wersję, rozmiar oraz sumę także z metadanymi serwera. Po dodaniu własnego dokumentu zapisz osobny manifest:

```bash
python3 zadania/narzedzia/dokumenty.py zapamietaj http://127.0.0.1:8080 przed-zmiana.json
# Po odtworzeniu lub migracji:
python3 zadania/narzedzia/dokumenty.py sprawdz http://127.0.0.1:8080 przed-zmiana.json
```

Manifest zachowuje identyfikatory, wersje i sumy kontrolne, **nie treści dokumentów**. Nie zastępuje kopii danych. Zapisuj go na komputerze lokalnym przed awarią. Po kontroli odzyskanego stanu zapisz i odczytaj nowy dokument poleceniem `curl` z przykładu.

## Tryb S3

Skopiuj `s3.env.example` do `s3.env`, nadaj plikowi uprawnienia `chmod 600 s3.env` i wstaw otrzymane parametry. Endpoint i region muszą odpowiadać lokalizacji bucketu. Prefiks: 1–40 małych liter, cyfr i myślników, początek literą lub cyfrą. Nie dołączaj pliku z kluczami do oddawanej pracy.

Przy zbudowanym obrazie, po usunięciu wcześniejszego kontenera o tej samej nazwie:

```bash
docker run -d --name pzc-dokumenty --hostname dokumenty-s3 \
  -p 127.0.0.1:8080:8080 --env-file s3.env pzc-dokumenty
```

Na obu VM ustaw ten sam **własny** prefiks, aby widziały te same dokumenty. Zmiana `STORAGE=file` na `s3` nie przenosi danych automatycznie. Program migracji w Z8 ma odczytać mapę `/documents`, pobrać każdy dokument i zapisać go przez `PUT` do usługi docelowej, zachowując wersję. Sprawdzarka porównuje wynik z manifestem źródła.

## Zakończenie

`docker rm -f pzc-dokumenty` usuwa kontener, pozostawiając dane. Po zachowaniu wyników usuń własne katalogi, wolumeny i VM. W trybie S3 usuń obiekty tylko pod swoim prefiksem, np. klientem S3 z filtrem `PREFIKS/`; nie usuwaj bucketu ani obiektów innych osób.
