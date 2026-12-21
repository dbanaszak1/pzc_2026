Z7 - obliczenia odporne na utratę workera

Pliki
oblicz.py, sprawdz.py, male.json, partia.json - pakiet z kursu, bez zmian
coordinator.py - własny kod: podział na porcje, przydział, trwały stan, ponowienia, wykrywanie duplikatów, wynik
job.json - partia po kalibracji (2000 elementów, 200000 iteracji)
workers_local.json, workers_vm.json, workers_both.json - konfiguracja wykonawców (worker na VM = ssh + oblicz.py)
measure.sh - sześć pomiarów czasu
predictions.md - przewidywania zapisane przed pomiarami
results/<układ>_<porcja>/ - state.json, log.jsonl, wynik.json, check.txt dla każdego przebiegu

Środowisko
VM: Hetzner, 1 vCPU, 2 GB, Helsinki, Ubuntu 24.04, Python 3.12
Lokalnie: 12 CPU, Python 3.12
scp oblicz.py root@VM:z7/
Adres VM ustawić w workers_vm.json i workers_both.json.

Polecenia
start i wznowienie (to samo polecenie, wznawia ze stanu w katalogu):
python3 coordinator.py run --job job.json --chunk-size 200 --workers workers_both.json --state results/run --result results/run/wynik.json
przerwanie workera na VM:
ssh root@VM pkill -f oblicz.py
ponowne przekazanie wyniku porcji:
ssh root@VM 'python3 z7/oblicz.py 0 200 --seed pzc-partia --iterations 200000' > dup.json
python3 coordinator.py accept --state results/run --file dup.json
przerwanie koordynatora: kill -9 <pid>, potem ponownie polecenie start
kontrola:
python3 sprawdz.py job.json results/run/wynik.json

Stan
state.json zawiera każdą porcję: id, [start, stop), seed, iterations, stan (pending/assigned/done), wynik, worker.
id = sha256(seed|iterations|start|stop), więc wynik z innym seed lub liczbą iteracji jest odrzucany.
Zapis atomowy (plik tymczasowy + rename) po każdej zmianie. Po restarcie porcje assigned wracają do pending.
Wynik dla porcji done jest zapisywany w dzienniku jako duplicate i ignorowany.

Pomiary (2000 elementów, wszystkie wyniki OK w sprawdz.py)
układ         porcja  czas [s]  lokalnie  vm
lokalny       20      75,3      2000      -
lokalny       200     73,2      2000      -
vm            20      176,9     -         2000
vm            200     123,3     -         2000
lokalny + vm  20      53,1      1400      600
lokalny + vm  200     47,5      1200      800

Próby odporności (lokalny + vm, porcja 200, wszystkie wyniki OK)
przerwanie workera na VM w trakcie porcji: 1 błąd i 1 ponowienie, porcja 0-200 liczona ponownie (do 200 elementów powtórzone), wynik poprawny
duplikat wyniku: w dzienniku "duplicate ... ignored", state.json bez zmian
kill -9 koordynatora po 5 z 10 porcji: po restarcie 2 porcje w trakcie ponowione (400 elementów powtórzone), 5 przyjętych wyników zachowanych

Wnioski
Dwa hosty są szybsze: 47,5 s zamiast 73,2 s na samym komputerze lokalnym (1,54x).
Lepsza porcja 200. Każda porcja na VM kosztuje ok. 0,6 s połączenia SSH (vm: 176,9 s przy 100 porcjach, 123,3 s przy 10).
Przy porcji 200 podział 1200/800 odpowiada szybkości hostów (lokalnie 0,036 s, VM 0,058 s na element), więc żaden host nie czeka na koniec.
Przewidywanie dla porcji 20 zaniżyło koszt SSH (założone 0,3 s, zmierzone 0,6 s). Porcja 200 na dwóch hostach była szybsza niż przewidywane 60 s.
Koszt ponowienia = praca utraconej porcji. Mniejsze porcje tracą mniej pracy, ale płacą więcej za SSH.
