Przewidywania (zapisane przed pomiarami)

job.json: 2000 elementów, 200000 iteracji. Kalibracja: lokalnie 0,036 s/element, VM 0,058 s/element.

lokalny, porcja 20: ~75 s
lokalny, porcja 200: ~73 s
vm, porcja 20: ~145 s (115 s obliczeń + ~0,3 s SSH na porcję x 100)
vm, porcja 200: ~118 s
lokalny + vm, porcja 20: ~50 s, lokalnie ~1250 elementów, vm ~750
lokalny + vm, porcja 200: ~60 s, gorsze zrównoważenie na końcu (ostatnia porcja trwa 7-12 s)

Odrzucam, jeśli lokalny + vm nie jest szybszy od samego lokalnego.
