Zadanie 2.4

Hipoteza: każdy proces ma własny słownik receipts w pamięci.
Alternatywa: restart procesu czyści słownik.
Podważa hipotezę: 404 z procesu, który przyjął zapis, albo 404 przy zmienionym boot.

Przewidywania (hipoteza / alternatywa):
proces, który przyjął zapis: 200 / 404 po restarcie
drugi proces: 404 / 200

Przed poprawką:
POST 201, pid 347451, boot 5b2b556c0060
GET 200, pid 347451, boot 5b2b556c0060
GET 404, pid 347452, boot 96c3f3e25f4e
instance: local. boot bez zmian, czyli bez restartu. Zapis jest tylko w pamięci procesu 347451.

Po poprawce (SQLite w /tmp):
POST 201, pid 347489, boot 745f7e7e6311
GET 200, pid 347489, boot 745f7e7e6311, reference zamowienie-17
GET 200, pid 347488, boot 7cff969f98b8, reference zamowienie-17

Koszt: zapis na dysk i blokada pliku przy każdym żądaniu.
Po odtworzeniu instancji: nowy kontener ma pusty /tmp, potwierdzenie przepada.
