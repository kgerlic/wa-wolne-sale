# Wolne sale – Wydział Architektury Politechniki Śląskiej

Prototyp informacji o zajętości 23 sal w budynku BU/0019. Dane pochodzą z publicznych planów tygodniowych USOSweb. Wyświetlane są wyłącznie numery sal, pojemność i terminy; nie są publikowane nazwiska ani nazwy przedmiotów. Brak planu nie oznacza wolnej sali.

## Jak uruchomić na GitHub Pages (bez instalowania programów)

1. Rozpakuj ZIP. Wejdź na https://github.com/new i utwórz nowe **publiczne** repozytorium, np. `wa-wolne-sale`. Wybierz ustawienia zgodne z zasadami uczelni; publikacja w tym wariancie jest publiczna. Możesz zainicjalizować repozytorium README.
2. W repozytorium wybierz **Add file → Upload files**. Wgraj `index.html`, `plan_sal.json`, `pobierz_plany.py` i ten `README.md` bezpośrednio do katalogu głównego. Zatwierdź przez **Commit changes** na domyślnej gałęzi (zwykle `main`).
3. Bardzo ważny jest ukryty katalog `.github`. Aby mieć pewność, że workflow trafi we właściwe miejsce, wybierz **Add file → Create new file**, jako nazwę wpisz dokładnie:
   
   `.github/workflows/aktualizacja.yml`
   
   Otwórz plik o tej nazwie w rozpakowanym ZIP (np. Notatnikiem), skopiuj całą jego zawartość do edytora GitHub i wybierz **Commit changes**. Jeżeli wgrałeś już ten katalog z plikiem, pomiń krok 3.
4. Przejdź do **Settings → Pages**, w sekcji **Build and deployment → Source** wybierz **GitHub Actions**. Nie wybieraj „Deploy from a branch”.
5. Przejdź do zakładki **Actions** i wybierz workflow **Aktualizuj plany i publikuj stronę**. Kliknij **Run workflow**, wybierz domyślną gałąź i pozostaw opcję `publish_saved_copy` odznaczoną. Ponownie kliknij **Run workflow**.
6. Poczekaj na zakończenie etapów `build` oraz `deploy`. W **Settings → Pages** pojawi się rzeczywisty adres. Przykładowy format to `https://nazwa-uzytkownika.github.io/wa-wolne-sale/`.
7. Otwórz stronę i sprawdź komunikat „Pobrano z USOS”, liczbę sal i aktualną datę. W WordPressie umieść odnośnik do adresu GitHub Pages (nie do repozytorium kodu). Możesz również osadzić stronę, jeśli konfiguracja WordPressa pozwala.

Nie trzeba dodawać własnego tokena, hasła do USOS ani instalować Pythona na komputerze.

## Jak działa aktualizacja

- Automatycznie codziennie około 06:17, 12:17 i 17:17 czasu polskiego (również weekendy). GitHub może uruchomić zadania później. Harmonogram można zmienić w pliku YAML.
- Ręcznie: **Actions → Aktualizuj plany i publikuj stronę → Run workflow**.
- Skrypt wysyła zapytania kolejno, z jednosekundową przerwą. Aktualizuje tylko bieżący tydzień.
- Workflow publikuje wyłącznie stronę startową `index.html` i jej `plan_sal.json`. Nie aktualizuje plików w historii repozytorium – zaktualizowana wersja znajduje się w GitHub Pages.
- Strona pobiera opublikowany plik JSON przy wejściu/odświeżeniu. Nie pobiera bezpośrednio 23 planów przy każdym wejściu.
- W przypadku częściowego błędu pobierania sale, których nie udało się odczytać, pozostają szare. W przypadku całkowitego błędu nowa wersja nie jest publikowana, a poprzednia pozostaje dostępna.
- Dane starsze niż 8 godzin są oznaczane jako starsze. Po 24 godzinach oraz po rozpoczęciu kolejnego tygodnia dostępność jest oznaczana jako „Brak danych”.
- Do repozytorium dołączono rzeczywistą kopię z 17 grudnia 2026 r. Jej daty nie należy zmieniać na nowszą bez ponownego pobrania. Jeśli chcesz wyłącznie sprawdzić, czy Pages działa, w ręcznym uruchomieniu zaznacz `publish_saved_copy` – strona zostanie opublikowana z tą kopią, nie ze świeżymi danymi.

## Gdy coś nie działa

- Brak przycisku Run workflow: upewnij się, że plik znajduje się dokładnie pod `.github/workflows/aktualizacja.yml` na domyślnej gałęzi.
- Błąd Configure Pages: sprawdź, czy w Settings → Pages wybrano GitHub Actions i czy masz uprawnienia.
- Błąd pobierania planów: otwórz log etapu „Pobierz bieżące plany z USOS”. Dostęp z infrastruktury GitHub wymaga osobnego sprawdzenia; pomyślne wcześniejsze pobranie z innej sieci nie gwarantuje pomyślnego uruchomienia z GitHub.
- GitHub może wstrzymać harmonogram po 60 dniach nieaktywności repozytorium. Okresowo sprawdzaj Actions i w razie potrzeby ponownie włącz workflow.
- Tabela nie jest systemem rezerwacji i nie informuje, czy pomieszczenie jest fizycznie otwarte. Dni bez danych pozostają szare. Wdrożenie i częstotliwość automatycznych odczytów uzgodnij z Centrum Informatycznym uczelni.

## Dokumentacja GitHub

- [GitHub Pages – konfiguracja źródła publikacji](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
- [Harmonogram GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
