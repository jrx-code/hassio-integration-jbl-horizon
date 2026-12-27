<img src="custom_components/jbl_horizon/brand/icon.png" width="92" alt="Czarny radiobudzik JBL Horizon 3">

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

Odczyt Bluetooth sprawdzono na JBL Horizon 3 z firmware 26.42.5. Do testów sterowania w HA użyto symulatora. Zmiany jasności na sprzęcie i jednoczesne odtwarzanie muzyki wymagają jeszcze potwierdzenia.

## Funkcje JBL One

| Funkcja | Ustawienia w aplikacji |
| --- | --- |
| Wyświetlacz | Wybór aktywnych przedziałów, wygląd zegara, synchronizacja czasu, tryb 12/24 h, format daty i język |
| Lampka | Włączanie, jasność i temperatura barwowa |
| Budziki | Godzina, dni tygodnia, dźwięk, głośność, drzemka i stopniowe rozjaśnianie przed pobudką |
| Zasypianie | Minutnik, dźwięki tła i światło |
| Radio | Wyszukiwanie stacji, wybór i zapisywanie ulubionych |

Zestawienie dotyczy JBL One 2.9.4 na Androidzie. Dostępność opcji zależy od wersji oprogramowania i wariantu zegara. Sterowanie odtwarzaniem w HA wymaga osobnego odtwarzacza.

### Lampka, jasność i temperatura barwowa

Włączaj lampkę oraz reguluj jasność w procentach i temperaturę barwową w miredach, od 119 (zimna, ok. 8400 K) do 420 (ciepła, ok. 2380 K). Zegar zapisuje poziom od 0 do 100, dlatego HA pokazuje najbliższy krok. Skalę dopasowano do kolorów suwaka w JBL One, bez pomiaru przyrządem. Ustawienia lampki są niezależne od jasności cyfr zegara.

Zmiana jasności lub barwy włącza lampkę. Po odczycie przełącznik pokazuje jej rzeczywisty stan. Aby zachować nowy poziom na później, wyłącz lampkę.

### Budziki, dni tygodnia, głośność i drzemka

Steruj dwoma zapisanymi budzikami według identyfikatora zegara. Ustaw godzinę, włączenie, głośność, jeden z pięciu sygnałów i powtarzanie. Drzemka jest wspólna. Dodawanie budzików, wybór radia i własnych dni pozostają w JBL One. Zmiana trybu powtarzania zastępuje własny zestaw dni.
Zegar zaokrąglił głośność 17 do 15. Suwak używa kroków co trzy punkty. Po każdej zmianie sprawdź odczyt z zegara.

### Symulacja wschodu słońca dla budzików

Dla każdego budzika ustaw osobno światło pobudki, symulację świtu i godzinę rozpoczęcia. Po przesunięciu pobudki sprawdź godzinę rozjaśniania.

### Zasypianie, dźwięki natury i oświetlenie

Ustaw czas zasypiania, jeden z pięciu odgłosów natury i światło. Zmiana trybu może wpłynąć na odtwarzanie. Stację radiową wybierzesz w JBL One.

### Radio i zapisane stacje

Włącz lub zatrzymaj radio. Wybierz stację FM lub DAB według numeru. Lista wymaga zapisania stacji w JBL One. Wyszukiwanie i zapisywanie pozostaje w aplikacji. Wybór stacji może zmienić źródło dźwięku.

### Motyw zegara, język i format daty

Wybierz motyw zegara, format godziny i język. JBL One pokazuje motywy tylko jako obrazki, więc nazwy w HA opisują ich wygląd. Format daty jest tylko do odczytu, ponieważ zegar ignorował próby zmiany. Lista języków pochodzi z zegara. Język interfejsu Home Assistant ustawiasz osobno.

### Języki integracji

Polski, angielski, czeski, niemiecki i hiszpański. HA wybiera język z profilu użytkownika.
