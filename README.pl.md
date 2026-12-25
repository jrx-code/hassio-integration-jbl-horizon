# JBL Horizon 3 w Home Assistant

Zmieniaj jasność cyfr zegara z HA. Po konfiguracji wystarczy lokalny Bluetooth. Telefon może mieć wyłączony Bluetooth, a muzykę nadal obsługuje dotychczasowy odtwarzacz.

## Instalacja

1. Przygotuj Home Assistant od wersji 2026.3 z Bluetooth oraz adapterem lub aktywnym proxy w zasięgu zegara. Samo wykrywanie sygnału nie gwarantuje połączenia.
2. W HACS lub Marketplace dodaj repozytorium niestandardowe `https://github.com/jrx-code/hassio-integration-jbl-horizon` w kategorii integracji. Pobierz JBL Horizon 3 i uruchom HA ponownie.
3. W **Ustawienia → Urządzenia i usługi** potwierdź znaleziony zegar lub wybierz **Dodaj integrację → JBL Horizon 3**. Pierwsze połączenie odczytuje nastawy bez ich zmieniania.

## Sterowanie

- **Jasność wyświetlacza** reguluje poziom ręczny od 1 do 100%.
- **Jasność nocna** przyjmuje od 0 do 100%. Zero może całkowicie wygasić cyfry.
- **Harmonogram nocny** włącza lub wyłącza wszystkie aktywne przedziały zegara.
- **Początek i koniec pierwszego przedziału** ustawisz z dokładnością do minuty. Aktywne przedziały wybiera się w JBL One.

Jeżeli nocne 1% świeci zbyt mocno, wyłącz harmonogram w zegarze i użyj [przykładowej automatyzacji](README.md#when-the-scheduled-minimum-is-too-bright). O 21.00 ustawia ona ręczne 1%, a o 8.00 przykładowe 35%. Dopasuj identyfikator encji i poziom dzienny. Ta metoda wymaga działającego HA o wybranych godzinach.

Odczyt odbywa się co pięć minut i po zmianie. Jeśli zabraknie potwierdzenia, odśwież stan przed kolejną próbą. Zamknij JBL One lub przesuń adapter bliżej. Po usunięciu integracji zegar zachowa nastawy.

Odczyt Bluetooth sprawdzono na JBL Horizon 3 z firmware 26.42.5. Do testów sterowania w HA użyto symulatora. Zmiany jasności na sprzęcie i jednoczesne odtwarzanie muzyki wymagają jeszcze potwierdzenia. Integracja nie steruje lampką, budzikami ani dźwiękiem.
